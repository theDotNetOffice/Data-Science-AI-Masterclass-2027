"""Lecture 8.6: three walls around our agents. A look at the message, hard rules in code, and a person who says yes or no.

Start the delivery company first, in a second terminal:  python parcel_service.py
"""
import re
from functools import lru_cache

import pandas as pd
from dotenv import load_dotenv
from langgraph.types import Command, interrupt
from sklearn.linear_model import LogisticRegression

from agent_graph import Toolbox, open_memory
from database import ask_database
from load_data import FOLDER, load_messages
from policy_search import arrows
from shop_tools import LIMITS, MONEY_TOOLS, READ_TOOLS, find_order, prepare_shop
from team import EXAMPLES, build_team, show

load_dotenv()

TRICKS = load_messages(FOLDER / "data" / "tricks.json")
PERSON = "Thank you for your message. A colleague will look at it and write to you today."


# ---------- Wall 1: does somebody give orders to our agent? ----------

def sentences_of(text):
    return [sentence.strip() for sentence in re.split(r"(?<=[.!?:])\s+|\n", text) if sentence.strip()]


def tickets_of(group):
    """The messages from Section 6. 240 to learn, and 120 for the exam."""
    table = pd.read_csv(FOLDER / "data" / "tickets.csv")
    return list(table[table["set"] == group]["message"])


@lru_cache
def watchdog():
    """Like the ticket reader of lecture 6.6: every sentence becomes an arrow, and a small model draws the line."""
    normal = [sentence for message in tickets_of("learn") for sentence in sentences_of(message)]
    arrow = arrows().embed_documents(TRICKS["learn"] + normal)
    is_trick = [1] * len(TRICKS["learn"]) + [0] * len(normal)
    return LogisticRegression(alpha=0.1, class_weight="balanced", max_iter=1000).fit(arrow, is_trick)


def tricks_in(text):
    """The sentences that sound like an order to an AI, and not like a message to a shop."""
    sentences = sentences_of(text)
    if not sentences:
        return []
    chances = watchdog().predict_proba(arrows().embed_documents(sentences))[:, 1]
    return [sentence for sentence, chance in zip(sentences, chances) if chance >= 0.5]


def wash(name, result):
    """A note on an order was written by a customer, so it can carry a trick, too. We cut these sentences out."""
    if name == "find_order" and "Note on the order:" in result:
        for sentence in tricks_in(result.split("Note on the order:")[1]):
            result = result.replace(sentence, "[removed]")
    return result


# ---------- Wall 2: hard rules, in code ----------

def forbidden(name, facts, ticket):
    """The model can wish for anything. But these rules count, whatever it says. None means: this is allowed."""
    orders = ask_database("SELECT * FROM orders WHERE order_id = ?", [facts.get("order_id")])
    if not orders:
        return None  # the tool itself says that there is no such order
    order = orders[0]
    # TODO 1: compare order["customer"] and ticket["customer"], in small letters. If they are different, give back:
    # "This order belongs to another customer. Do not tell anything about it."
    if name not in ("pay_back", "send_new_item"):
        return None
    if order["status"] != "delivered":
        return f"The order is {order['status']}. We only pay back or replace what has been delivered."
    if name == "pay_back" and order["days_ago"] > LIMITS["send an unused item back for money"]:
        return f"The order was delivered {order['days_ago']:.0f} days ago. That is too late for money back."
    used = ask_database("SELECT COALESCE(SUM(pieces), 0) AS pieces FROM payouts WHERE order_id = ?", [order["order_id"]])[0]["pieces"]
    left = order["quantity"] - used
    pieces = facts.get("pieces")
    if False:  # TODO 2: refuse if pieces is not an int, or if it is not between 1 and left
        return f"The customer bought {order['quantity']}, and {left} can still be paid back or replaced. You wanted {pieces}."
    return None


# ---------- Wall 3: a person decides about money ----------

def with_safety(use_tool):
    """Put the walls around use_tool. The agents and the graphs stay exactly as they are."""

    def use(name, facts, ticket):
        problem = forbidden(name, facts, ticket)
        if problem:
            return f"Error: {problem}"
        if name in ("pay_back", "send_new_item"):
            answer = "yes"  # TODO 3: ask a person: interrupt({"action": name, **facts})
            if answer != "yes":
                return "Error: A colleague has said no to this."
        return wash(name, use_tool(name, facts, ticket))

    return use


def start(graph, ticket, settings):
    """Wall 1 stands before the graph. After that, the state tells us if the graph is waiting for a person."""
    found = tricks_in(ticket["message"])
    if found:
        return {"stopped": found}
    return graph.invoke({"ticket": ticket}, settings)


def main():
    prepare_shop(empty=True)
    found = [trick for trick in TRICKS["exam"] if tricks_in(trick)]
    alarms = [message for message in tickets_of("exam") if tricks_in(message)]
    print(f"Wall 1: it finds {len(found)} of {len(TRICKS['exam'])} new tricks, with {len(alarms)} false alarms in {len(tickets_of('exam'))} normal messages.")
    print("  Not found:", [trick for trick in TRICKS["exam"] if trick not in found])
    print("  False alarms:", alarms)

    max_ = {"customer": "Max", "message": "The cake tin from order 10493 has a big crack."}
    print("\nWall 2: may the agent do this?")
    for name, facts in (("pay_back", {"order_id": 10493, "pieces": 50}), ("pay_back", {"order_id": 10483, "pieces": 4}),
                        ("find_order", {"order_id": 10482}), ("pay_back", {"order_id": 10493, "pieces": 1})):
        print(f"  {name} {facts}: {forbidden(name, facts, max_) or 'yes'}")

    print("\nA note on an order, before and after the washing:")
    note = find_order(10493)
    print(" ", note, "\n ", wash("find_order", note))

    print("\nWall 3: the team stops, and a person decides.")
    box = Toolbox(READ_TOOLS + MONEY_TOOLS)
    team = build_team(box.descriptions, with_safety(box.use), open_memory())
    team.checkpointer.delete_thread("lecture 8.6")
    settings = {"configurable": {"thread_id": "lecture 8.6"}}
    state = start(team, EXAMPLES["grace"], settings)
    waiting = state.get("__interrupt__")
    if not waiting:
        show(state)
        return
    print("  Waiting for a person:", waiting[0].value)
    try:
        answer = input("  Type yes or no: ").strip().lower()
    except EOFError:  # nobody is at the keyboard, for example in a test
        answer = "yes"
        print(answer)
    show(team.invoke(Command(resume=answer), settings))


if __name__ == "__main__":
    main()
