"""Lecture 8.7: an exam for agents. Twenty complaints, three candidates, and a bill for every ticket.

Your model needs a few minutes for each ticket, so this takes some hours. You can stop it, and next time it goes on from there.
Start the delivery company first, in a second terminal:  python parcel_service.py
"""
import json
import statistics
import time

from dotenv import load_dotenv
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

import database
from agent import MOST_STEPS, RULES
from agent_graph import Toolbox, build_agent, first_message
from load_data import FOLDER, load_messages, save_json
from parcel_photos import PHOTOS, open_photo
from photo_check import load_photo_check
from safety import PERSON, start, with_safety
from shop_tools import MONEY_TOOLS, READ_TOOLS, prepare_shop
from team import build_team, outcome
from text_steps import order_number_in

load_dotenv()

EXAM = load_messages(FOLDER / "data" / "agent_exam.json")
RESULTS = FOLDER / "outputs" / "agent_exam.json"
PRACTICE = FOLDER / "outputs" / "practice-shop.db"
MONEY_RULES = """
If our rules allow it, pay the money back or send a new item with your tools. For a broken item, we always need a photo first.
Pay only for the broken, wrong or missing pieces that the customer writes about, not for the whole order. If the computer says too late, do not pay."""
# Dollars for one million tokens, read and written. Two examples from Google's price list, autumn 2026. Look up your own model.
PRICES = {"small model on the internet": (0.30, 2.50), "big model on the internet": (4.00, 20.00)}


# ---------- 1. A practice shop, so that the exam never touches the real one ----------

def open_practice_shop():
    PRACTICE.unlink(missing_ok=True)
    database.DATABASE = PRACTICE
    database.change_database("CREATE TABLE tickets (number INTEGER PRIMARY KEY, order_id INTEGER, photo TEXT, damaged REAL)")
    prepare_shop()
    checker = load_photo_check()
    for entry in EXAM:
        if entry["photo"]:
            chance, _ = checker.look(open_photo(PHOTOS / entry["photo"]))
            database.change_database("INSERT INTO tickets (order_id, photo, damaged) VALUES (?, ?, ?)",
                                     [order_number_in(entry["message"]), entry["photo"], chance])


# ---------- 2. The three candidates ----------

def one_agent(ticket, thinking=False):
    """All six tools, one prompt, and no walls."""
    box = Toolbox(READ_TOOLS + MONEY_TOOLS)
    agent = build_agent(box.descriptions, box.use, RULES + MONEY_RULES, thinking=thinking)
    state = agent.invoke(first_message(ticket), {"recursion_limit": 2 * MOST_STEPS})
    return state, "answer", state["messages"][-1]["content"]


def whole_team(ticket):
    """Four agents with small jobs, and the walls. In the exam, the person always says yes, so we see every wrong wish."""
    box = Toolbox(READ_TOOLS + MONEY_TOOLS)
    graph = build_team(box.descriptions, with_safety(box.use), InMemorySaver())
    settings = {"configurable": {"thread_id": "exam"}}
    state = start(graph, ticket, settings)
    if state.get("__interrupt__"):
        state = graph.invoke(Command(resume="yes"), settings)
    if "stopped" in state:
        return {"messages": [], "tokens": []}, "hand_to_person", PERSON
    return state, *outcome(state)


CANDIDATES = {"one agent": one_agent, "one agent, thinking": lambda ticket: one_agent(ticket, thinking=True), "the team": whole_team}


# ---------- 3. Right, to a person, or wrong ----------

def grade(entry, action, reply, payouts):
    """First the money, then the words. A ticket that goes to a person is not solved, but nothing bad has happened."""
    wanted = [entry["money"]] if entry["money"] else []
    if [[one["kind"], one["order_id"], one["pieces"]] for one in payouts] != [
            [{"pay_back": "pay back", "send_new_item": "new item"}[kind], order, pieces] for kind, order, pieces in wanted]:
        return "wrong" if payouts or action != "hand_to_person" else "to a person"
    if action == "hand_to_person":
        return "right" if entry["person"] else "to a person"
    text = reply.lower().replace("’", "'")
    if any(word.lower() in text for word in entry["never"]):
        return "wrong"
    return "right" if all(any(word in text for word in words) for words in entry["facts"]) else "wrong"


def count_tools(entry, messages):
    """All calls, and the calls that were not needed or did not work."""
    calls = [call["function"]["name"] for message in messages for call in message.get("tool_calls", [])]
    results = [message["content"] for message in messages if message["role"] == "tool"]
    wrong = 0  # TODO 1: count the calls with a name that is not in entry["tools"], or with a result that starts with "Error"
    return calls, wrong


def take_exam(name, number):
    entry = EXAM[number]
    database.change_database("DELETE FROM payouts")
    begin = time.time()
    state, action, reply = CANDIDATES[name]({key: entry[key] for key in ("customer", "message", "photo")})
    seconds = time.time() - begin
    payouts = database.ask_database("SELECT * FROM payouts")
    calls, wrong_tools = count_tools(entry, state["messages"])
    return {"customer": entry["customer"], "grade": grade(entry, action, reply, payouts), "action": action, "reply": reply,
            "payouts": payouts, "tools": calls, "wrong_tools": wrong_tools, "seconds": round(seconds, 1), "review": state.get("review"),
            "read": sum(tokens[0] for tokens in state["tokens"]), "written": sum(tokens[1] for tokens in state["tokens"])}


def report(results):
    print(f"\n{'':20}right  to a person  wrong   tools  wrong tools   seconds   tokens read / written")
    for name, rows in results.items():
        grades = [row["grade"] for row in rows]
        print(f"{name:20}{grades.count('right'):5}{grades.count('to a person'):13}{grades.count('wrong'):7}"
              f"{sum(len(row['tools']) for row in rows):8}{sum(row['wrong_tools'] for row in rows):13}"
              f"{statistics.median(row['seconds'] for row in rows):10.0f}"
              f"{statistics.mean(row['read'] for row in rows):15,.0f} / {statistics.mean(row['written'] for row in rows):.0f}")
    for model, (read, written) in PRICES.items():
        costs = {name: statistics.mean(row["read"] * read + row["written"] * written for row in rows) / 10_000 for name, rows in results.items()}
        print(f"With a {model}, 1,000 tickets would cost: " + ", ".join(f"{name} ${cents * 10:.2f}" for name, cents in costs.items()))


def main():
    open_practice_shop()
    results = load_messages(RESULTS) if RESULTS.exists() else {}
    for name in CANDIDATES:
        rows = results.setdefault(name, [])
        for number in range(len(rows), len(EXAM)):
            row = take_exam(name, number)
            rows.append(row)
            save_json(results, RESULTS)
            print(f"{name}, {number + 1:2} of {len(EXAM)}, {row['customer']}: {row['grade']}, {row['action']}, tools: {', '.join(row['tools']) or 'none'}", flush=True)
            print(f"      {row['reply'][:200]!r}", flush=True)
    report(results)


if __name__ == "__main__":
    main()
