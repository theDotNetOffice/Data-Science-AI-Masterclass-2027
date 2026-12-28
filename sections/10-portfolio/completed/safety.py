"""Lecture 8.6: the walls around our agents. The watchdog lives in light_models.py now, and the person sits on the staff page."""
from langgraph.types import interrupt

from database import ask_database
from light_models import tricks_in
from shop_tools import LIMITS

PERSON = "Thank you for your message. A colleague will look at it and write to you today."


# ---------- Wall 1: a trick can also hide in a note on an order ----------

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
    if order["customer"].lower() != ticket["customer"].lower():
        return "This order belongs to another customer. Do not tell anything about it."
    if name not in ("pay_back", "send_new_item"):
        return None
    if order["status"] != "delivered":
        return f"The order is {order['status']}. We only pay back or replace what has been delivered."
    if name == "pay_back" and order["days_ago"] > LIMITS["send an unused item back for money"]:
        return f"The order was delivered {order['days_ago']:.0f} days ago. That is too late for money back."
    used = ask_database("SELECT COALESCE(SUM(pieces), 0) AS pieces FROM payouts WHERE order_id = ?", [order["order_id"]])[0]["pieces"]
    left = order["quantity"] - used
    pieces = facts.get("pieces")
    if not isinstance(pieces, int) or not 1 <= pieces <= left:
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
            answer = interrupt({"action": name, **facts})  # the graph stops here, and waits. If necessary, until tomorrow
            if answer != "yes":
                return "Error: A colleague has said no to this."
        return wash(name, use_tool(name, facts, ticket))

    return use
