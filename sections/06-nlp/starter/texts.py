"""Section 6 in the live app: the Text lab, and a topic for every ticket."""
import time
from functools import lru_cache

import numpy as np
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from attention import Transformer
from compare_readers import ReaderTeam, ask_big_model
from database import ask_database, change_database
from meaning import FEELING_WORDS, most_words, understand
from text_steps import all_steps
from ticket_sorter import why
from word_vectors import GLOVE_FILE, SHOP_FILE, load_vectors

router = APIRouter()
MOST_TOKENS = 32  # the attention picture gets too full with more


class Text(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class Sum(BaseModel):
    plus: list[str] = Field(min_length=1, max_length=4)
    minus: list[str] = Field(max_length=4)


# ---------- Loaded once, then kept in memory ----------

@lru_cache
def team():
    return ReaderTeam()


@lru_cache
def transformer():
    return Transformer()


@lru_cache
def vectors(name):
    return load_vectors({"shop": SHOP_FILE, "english": GLOVE_FILE}[name])


# ---------- A topic for every ticket ----------

def read_ticket(message):
    """Topic, chance, who decided, and the feeling. In this order, they go into the database."""
    return [*team().read(message), most_words(message.lower(), FEELING_WORDS, "calm")]


def prepare_topics():
    """The table of the tickets gets four new columns, once. Old tickets are read again."""
    columns = [column["name"] for column in ask_database("PRAGMA table_info(tickets)")]
    for name, kind in (("topic", "TEXT"), ("topic_chance", "REAL"), ("decided", "TEXT"), ("feeling", "TEXT")):
        if name not in columns:
            change_database(f"ALTER TABLE tickets ADD COLUMN {name} {kind}")
    for ticket in ask_database("SELECT number, message FROM tickets WHERE topic IS NULL"):
        save_topic(ticket["number"], ticket["message"])


def save_topic(number, message):
    change_database("UPDATE tickets SET topic = ?, topic_chance = ?, decided = ?, feeling = ? WHERE number = ?",
                    [*read_ticket(message), number])


# ---------- The Text lab ----------

@router.post("/api/text/steps")
def steps(new: Text):
    return all_steps(new.text)


@router.post("/api/text/bag")
def bag(new: Text):
    """The chance of every topic, and the words that speak for the winner."""
    sorter = team().sorter
    chances = sorter.predict_proba([new.text])[0]
    topic = str(sorter.classes_[chances.argmax()])
    return {"topic": topic, "chances": dict(zip(sorter.classes_.tolist(), chances.round(3).tolist())),
            "words": why(sorter, new.text, topic, 8)}


@router.get("/api/words/map")
def words_map():
    data = np.load(SHOP_FILE)
    return [{"word": str(word), "x": round(float(x), 4), "y": round(float(y), 4)}
            for word, (x, y) in zip(data["map_words"], data["places"])]


@router.get("/api/words/{name}/{word}")
def similar_words(name: str, word: str):
    if name not in ("shop", "english") or word.lower() not in vectors(name).place:
        raise HTTPException(404, f"The word {word[:30]} is not in this list")
    return vectors(name).similar(word.lower(), 6)


@router.post("/api/words/sum")
def word_sum(sum_: Sum):
    plus, minus = [word.lower() for word in sum_.plus], [word.lower() for word in sum_.minus]
    for word in [*plus, *minus]:
        if word not in vectors("english").place:
            raise HTTPException(404, f"The word {word[:30]} is not in this list")
    return vectors("english").calculate(plus, minus, 4)


@router.post("/api/text/attention")
def attention_map(new: Text):
    tokens, _, maps = transformer().read(new.text)
    if len(tokens) > MOST_TOKENS:
        raise HTTPException(400, "Please take a shorter sentence, with at most 25 words")
    return {"tokens": tokens, "maps": maps.round(3).tolist()}


@router.post("/api/text/readers")
def readers(new: Text):
    """The small readers, one after the other, with a stopwatch."""
    results = []
    for name, read in (("Rules", lambda: (understand(new.text).topic, None)),
                       ("TF-IDF", lambda: team().fast(new.text)),
                       ("Transformer", lambda: team().reader.read([new.text])[0])):
        start = time.perf_counter()
        topic, chance = read()
        results.append({"name": name, "topic": topic, "chance": chance, "ms": (time.perf_counter() - start) * 1000})
    topic, chance, decided = team().read(new.text)
    return {"readers": results, "team": {"topic": topic, "chance": chance, "decided": decided}}


@router.post("/api/text/big")
def big_reader(new: Text):
    start = time.perf_counter()
    try:
        topic = ask_big_model(new.text)
    except Exception as error:
        print("AI model error:", error)
        raise HTTPException(503, "The AI model did not answer. Is Ollama running?")
    return {"name": "Big language model", "topic": topic, "chance": None, "ms": (time.perf_counter() - start) * 1000}
