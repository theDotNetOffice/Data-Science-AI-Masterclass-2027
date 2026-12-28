"""Lecture 9.1 and 10.1: the finished help desk. Customers write on one page, and our staff works on another one.

Press Run here, or type:  python app.py
The page for customers:  http://localhost:8000          the page for the staff:  http://localhost:8000/staff
All addresses, to try them out:  http://localhost:8000/docs     Stop the app with Ctrl + C.
"""
import os
import re
import secrets
from contextlib import asynccontextmanager
from io import BytesIO
from typing import Literal

import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel, Field

import parcel_service
from ai_model import model_name
from database import LIVE, ask_database, change_database, prepare_database
from desk import DESK, TOPICS, for_the_page
from light_models import arrows, card, damage_in, fast_reader, judge, model_size, open_photo, photo_network, read_topic, slow_reader
from load_data import FOLDER
from policy_search import search
from runs import can_think, change, decide, get_run, last_run, start_run, tidy_up
from safety import forbidden
from text_steps import hide_private, order_number_in
from watch import watch_desk

PASSWORD = os.getenv("STAFF_PASSWORD") or secrets.token_urlsafe(9)
MOST_A_DAY, MOST_FOR_ONE = int(os.getenv("MESSAGES_A_DAY", "300")), int(os.getenv("MESSAGES_FOR_ONE", "20"))
KEEP_HOURS = int(os.getenv("KEEP_HOURS", "0"))  # 0 means: keep everything. For a public practice shop, take 24
BIGGEST_PHOTO = 8_000_000  # bytes
FIRST_RULE = {topic: facts.get("first_rule") for topic, facts in DESK["topics"].items()}  # for most topics, we know which rule the customer needs first
COMES_FIRST = re.compile(rf"\b({'|'.join(DESK['comes_first']['words'])})\b", re.I) if DESK["comes_first"] else None  # for example, something broken


@asynccontextmanager
async def open_desk(app):
    """This runs once, before the first customer comes. The models are loaded here, and then they stay in memory."""
    prepare_database()
    tidy_up()
    for load in (fast_reader, arrows, judge, search, *([slow_reader] if DESK["transformer"] else []), *([photo_network] if DESK["photos"] else [])):
        load()
    company = parcel_service.open_in_background()
    yield
    company.close()


app = FastAPI(title="Help desk", version="1.0", lifespan=open_desk)


# ---------- Is everybody at home? ----------

@app.get("/health")
def health():
    """Docker and the web host ask this address every few seconds. If there is no answer, they start the app again."""
    return {"status": "ok", "models": model_size(), "version": card()["version"], "language_model": model_name() if can_think() else "none"}


# ---------- 1. For customers ----------

@app.get("/api/desk")
def who_are_we():
    """The page asks for the name of the business, its topics and its examples."""
    return for_the_page()


class NewMessage(BaseModel):
    """What the page has to send us. FastAPI refuses anything else."""

    customer: str = Field(min_length=1, max_length=60, examples=["Leo"])
    message: str = Field(min_length=1, max_length=1000, examples=["Hello, where is order #10483?"])


def forget_old_messages():
    """On a public practice shop, nothing stays longer than a day."""
    for ticket in ask_database("SELECT number, code FROM tickets WHERE created < DATETIME('now', ?)", [f"-{KEEP_HOURS} hours"]):
        (LIVE / f"{ticket['code']}.jpg").unlink(missing_ok=True)
        change_database("DELETE FROM runs WHERE ticket = ?", [ticket["number"]])
        change_database("DELETE FROM tickets WHERE number = ?", [ticket["number"]])


def check_limits(visitor):
    """A public page also gets visitors that are robots. So there is a limit for one visitor, and one for all of them."""
    if KEEP_HOURS:
        forget_old_messages()
    today = ask_database("SELECT visitor FROM tickets WHERE created > DATETIME('now', '-1 day')")
    if len(today) >= MOST_A_DAY or sum(row["visitor"] == visitor for row in today) >= MOST_FOR_ONE:
        raise HTTPException(429, "That is enough for today. Please come back tomorrow.")


def rule_for(topic, message):
    """The piece of our policies that fits best. For most topics, we know the first rule already."""
    pieces = [piece for piece in search().pieces if piece.metadata["heading"] == FIRST_RULE.get(topic)] or search().find(message, 1)
    heading, text = pieces[0].page_content.split("\n", 1)
    file, page = pieces[0].metadata["file"], pieces[0].metadata["page"]
    link = f"/policies/{file}.pdf#page={page}" if (FOLDER / "data" / "policies" / f"{file}.pdf").exists() else f"/policies/{file}.txt"
    return {"heading": heading, "text": " ".join(text.split()), "file": file, "page": page, "link": link}


def order_for(ticket):
    """One line about the order, but only for the customer who bought it."""
    if not ticket["order_id"] or forbidden("find_order", {"order_id": ticket["order_id"]}, ticket):
        return None
    rows = ask_database("SELECT * FROM orders WHERE order_id = ?", [ticket["order_id"]])
    return DESK["record"].format(**rows[0]) if rows else None


def for_customer(code):
    rows = ask_database("SELECT * FROM tickets WHERE code = ?", [code])
    if not rows:
        raise HTTPException(404, "We do not know this message")
    ticket = rows[0]
    urgent = COMES_FIRST and COMES_FIRST.search(ticket["message"])  # something broken comes first, also if the customer wants the money
    topic = DESK["comes_first"]["topic"] if urgent else ticket["topic"]
    sure = urgent or ticket["decided"] != "a person"  # if our readers are not sure, we do not guess in front of a customer
    return {"code": code, "topic": topic if sure else None, "order": order_for(ticket), "rule": rule_for(topic, ticket["message"]) if sure else None,
            "photo": ticket["photo"], "status": ticket["status"], "reply": ticket["reply"]}


@app.post("/api/messages", status_code=201)
def write_to_us(new: NewMessage, request: Request):
    """A customer writes. We read the message at once, and give back a secret code for the answer."""
    visitor = request.client.host
    check_limits(visitor)
    message, code = hide_private(new.message), secrets.token_urlsafe(12)
    topic, chance, decided = read_topic(message)
    change_database("""INSERT INTO tickets (code, visitor, customer, message, order_id, topic, chance, decided, unknown)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""", [code, visitor, new.customer.strip(), message, order_number_in(message), topic,
                                               chance, decided, fast_reader().unknown(message)])
    return for_customer(code)


@app.put("/api/messages/{code}/photo")
async def add_photo(code: str, request: Request):
    """The photo comes as it is. We check the size, open it, and save our own copy without the hidden data of the phone."""
    ticket = for_customer(code)
    data = b""
    async for piece in request.stream():
        data += piece
        if len(data) > BIGGEST_PHOTO:
            raise HTTPException(413, "This photo is too big. Please send one with less than 8 MB.")
    try:
        photo = open_photo(BytesIO(data))
    except (OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(400, "This file is not a photo that we can open. Please send a JPG or PNG.")
    chance = damage_in(photo)
    photo.thumbnail((900, 900))
    photo.save(LIVE / f"{code}.jpg", quality=85)
    change_database("UPDATE tickets SET photo = ?, damaged = ? WHERE code = ?", [f"/api/messages/{code}/photo", chance, code])
    return ticket | {"photo": f"/api/messages/{code}/photo"}


@app.get("/api/messages/{code}/photo")
def show_photo(code: str):
    if not for_customer(code)["photo"]:
        raise HTTPException(404, "There is no photo")
    return FileResponse(LIVE / f"{code}.jpg")


@app.get("/api/messages/{code}")
def is_there_an_answer(code: str):
    """The page of the customer asks this every two seconds."""
    return for_customer(code)


# ---------- 2. For our staff ----------

def staff_only(authorization: str = Header("")):
    """Every address below needs the password. compare_digest takes the same time for every wrong password, so nobody can guess it letter by letter."""
    if not secrets.compare_digest(authorization.encode(), f"Bearer {PASSWORD}".encode()):
        raise HTTPException(401, "Please log in")


class Answer(BaseModel):
    answer: Literal["yes", "no"]


class Reply(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class RightTopic(BaseModel):
    topic: Literal[*TOPICS]


def get_ticket(number):
    rows = ask_database("SELECT * FROM tickets WHERE number = ?", [number])
    if not rows:
        raise HTTPException(404, "This ticket does not exist")
    return rows[0]


@app.get("/api/staff/tickets", dependencies=[Depends(staff_only)])
def list_tickets():
    tickets = ask_database("SELECT * FROM tickets ORDER BY number DESC LIMIT 50")
    prices = {row["order_id"]: row["price"] for row in ask_database("SELECT order_id, price FROM orders")}
    for ticket in tickets:
        ticket["run"] = run = last_run(ticket["number"])
        if run and run["wish"]:
            run["amount"] = run["wish"]["pieces"] * prices[run["wish"]["order_id"]] if run["wish"]["action"] == "pay_back" else 0
    return {"tickets": tickets, "can_think": can_think(), "topics": TOPICS}


@app.post("/api/staff/tickets/{number}/start", dependencies=[Depends(staff_only)])
def start_team(number: int):
    ticket = get_ticket(number)
    if not can_think():
        raise HTTPException(409, "There is no language model here. Please write the answer yourself.")
    if ticket["status"] in ("working", "waiting"):
        raise HTTPException(409, "The team already works on this ticket")
    return {"run": start_run(ticket)}


@app.post("/api/staff/tickets/{number}/decide", dependencies=[Depends(staff_only)])
def yes_or_no(number: int, choice: Answer):
    """Money moves only after a yes on this address."""
    run = last_run(get_ticket(number)["number"])
    if not run or run["status"] != "waiting":
        raise HTTPException(409, "Nobody is waiting for this answer any more")
    decide(run["number"], choice.answer)
    return {"run": run["number"]}


@app.post("/api/staff/tickets/{number}/reply", dependencies=[Depends(staff_only)])
def write_reply(number: int, reply: Reply):
    get_ticket(number)
    change("tickets", number, reply=reply.text, status="answered")
    return get_ticket(number)


@app.put("/api/staff/tickets/{number}/topic", dependencies=[Depends(staff_only)])
def correct_topic(number: int, right: RightTopic):
    """Every correction is a new example for the next training. We need it in lecture 9.4."""
    get_ticket(number)
    change("tickets", number, right_topic=right.topic)
    return get_ticket(number)


@app.get("/api/staff/watch", dependencies=[Depends(staff_only)])
def watch(practice: bool = False):
    return watch_desk(practice)


# ---------- 3. The two pages. These lines stay last, so the addresses above are found first ----------

@app.get("/staff", include_in_schema=False)
def staff_page():
    return FileResponse(FOLDER / "web" / "staff.html")


app.mount("/policies", StaticFiles(directory=FOLDER / "data" / "policies"))
app.mount("/examples", StaticFiles(directory=FOLDER / "data" / "examples"))
app.mount("/", StaticFiles(directory=FOLDER / "web", html=True))


if __name__ == "__main__":
    host, port = os.getenv("HOST", "127.0.0.1"), int(os.getenv("PORT", "8000"))
    if not os.getenv("STAFF_PASSWORD"):
        print("There is no STAFF_PASSWORD in your .env file, so I made one for today:", PASSWORD)
    print(f"The help desk opens at http://localhost:{port} and the staff page at http://localhost:{port}/staff")
    uvicorn.run(app, host=host, port=port, log_level="warning", proxy_headers=True, forwarded_allow_ips=os.getenv("BEHIND_PROXY", "127.0.0.1"))
