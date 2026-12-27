"""Section 7 in the live app, part 2: the policy chat, the search lab, the exam, and drafts that know our rules."""
import json
from functools import lru_cache
from typing import Literal

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from ai_model import ask_in_pieces
from better_search import WAYS, BetterSearch
from database import ask_database, change_database
from meaning import understand
from policy_search import make_prompt
from reply_writer import with_a_form
from score_answers import EXAM, PROMPTS, invented_numbers, search_exam
from text_steps import hide_private

router = APIRouter()


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=400)
    prompt: Literal["no policies", "first prompt", "careful prompt"] = "careful prompt"


@lru_cache
def search():
    return BetterSearch("headings")


@lru_cache
def simple_search():
    return BetterSearch("simple")


def source(piece):
    """What the page needs to show where an answer comes from."""
    facts = piece.metadata
    return {"number": facts["number"], "file": facts["file"], "page": facts["page"], "heading": facts["heading"],
            "text": piece.page_content.split("\n", 1)[1].strip()}


# ---------- The policy chat ----------

def answer_lines(question, prompt):
    """One line of JSON for each step: first the sources, then the answer piece by piece, then our check."""
    pieces = search().find(question) if prompt != "no policies" else []
    yield {"sources": [source(piece) for piece in pieces]}
    text_for_model = make_prompt(question, pieces) if pieces else question
    answer = ""
    try:
        for text in ask_in_pieces(text_for_model, system=PROMPTS[prompt], temperature=0):
            answer += text
            yield {"text": text}
    except Exception as error:
        print("AI model error:", error)
        yield {"problem": "The AI model did not answer. Is Ollama running, and is your .env file right?"}
        return
    pieces = pieces or search().find(question)
    yield {"invented": invented_numbers(answer, question, pieces)}


@router.post("/api/policies/ask")
def ask_policies(new: Question):
    lines = answer_lines(hide_private(new.question), new.prompt)
    return StreamingResponse((json.dumps(line) + "\n" for line in lines), media_type="application/x-ndjson")


# ---------- The search lab and the exam ----------

@router.post("/api/policies/search")
def compare_searches(new: Question):
    """The best five pieces of every way to search."""
    lists = {way: search().ranking(new.question, way)[:5] for way in WAYS}
    shown = {number: source(search().pieces[number]) for numbers in lists.values() for number in numbers}
    return {"lists": lists, "pieces": shown}


@router.get("/api/policies/exam")
@lru_cache
def exam():
    """The search exam for both kinds of pieces and all four ways."""
    rows = []
    for name, one in (("Simple pieces", simple_search()), ("Cut at the headings", search())):
        for way in WAYS:
            first, top_three, places = search_exam(one, way)
            rows.append({"pieces": name, "way": way, "first": first, "top_three": top_three, "places": places})
    return {"questions": [entry["question"] for entry in EXAM if entry["proof"]], "rows": rows}


# ---------- Drafts that know our rules ----------

NEEDS_ORDER = ("change", "damaged", "delivery")  # for these topics, we need the order before we can help
MAIN_RULES = {  # these rules always belong to the topic, whatever the search finds
    "refund": ["Send it back within 45 days"],
    "damaged": ["Tell us within 7 days", "You decide what happens next"],
    "delivery": ["Your parcel does not arrive"],
    "change": ["Change or cancel an order"],
    "payment": ["When we take the money"],
}


def prepare_drafts():
    """The table of the tickets gets two new columns, once."""
    columns = [column["name"] for column in ask_database("PRAGMA table_info(tickets)")]
    for name in ("sources", "warning"):
        if name not in columns:
            change_database(f"ALTER TABLE tickets ADD COLUMN {name} TEXT")


def write_policy_draft(ticket):
    """The model sees the message, the order and our rules. The feeling in its form replaces the one from the word lists."""
    # "Where is order 10483?" says very little, so the search needs help. The topic brings its main rules along.
    # Something broken always comes first, even if the customer also asks for the money.
    topic = "damaged" if understand(ticket["message"]).topic == "damaged" else ticket["topic"]
    fixed = [piece for heading in MAIN_RULES.get(topic, []) for piece in search().pieces if piece.metadata["heading"] == heading]
    pieces = list({piece.metadata["number"]: piece for piece in fixed + search().find(ticket["message"], 2)}.values())
    order = ticket["order"]["summary"] if ticket["order"] else "not known"
    if not ticket["order"] and topic in NEEDS_ORDER:
        order += ". Ask the customer for the order number"
    more = f"\n\nThe order: {order}\n\n{make_prompt(ticket['message'], pieces)}\n\nExplain what our policies say about this."
    reply = with_a_form(ticket["customer"], ticket["message"], more)
    known = f"{ticket['message']} {order} {ticket['order_id']}"
    change_database("UPDATE tickets SET draft = ?, feeling = ?, sources = ?, warning = ? WHERE number = ?", [
        reply.reply, reply.feeling, json.dumps([source(piece) for piece in pieces]),
        ", ".join(invented_numbers(reply.reply, known, pieces)), ticket["number"]])
