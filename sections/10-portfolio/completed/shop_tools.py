"""Lecture 8.2: the tools of our agent. Every tool is a normal Python function that gives back a short text."""
import json
import urllib.error
import urllib.request
from typing import Annotated

from pydantic import Field

from database import ask_database, change_database
from policy_search import search

PARCEL_SERVICE = "http://127.0.0.1:9000/parcels/"
OrderNumber = Annotated[int, Field(description="The order number")]
Pieces = Annotated[int, Field(description="How many pieces")]
# The time limits from our policies, in days after delivery. If a rule changes, change it here, too.
LIMITS = {"report damage": 7, "report a wrong or missing item": 14, "send an unused item back for money": 45}


# ---------- Tools that only read ----------

def find_order(order_id: OrderNumber) -> str:
    """Look up an order: the customer, the item, the price, the status, and how many days ago it was delivered."""
    rows = ask_database("SELECT * FROM orders WHERE order_id = ?", [order_id])
    if not rows:
        return f"Error: there is no order {order_id}."
    order = rows[0]
    if order["status"] == "in transit":
        order["country"] += ". Use track_parcel to see where the parcel is"
    when = f" {order['days_ago']:.0f} days ago" if order["days_ago"] is not None else ""
    note = f" Note on the order: {order['note']}" if order["note"] else ""
    return (f"Order {order_id} of customer {order['customer']}: {order['quantity']} x {order['item']}, "
            f"£{order['price']:.2f} each, {order['status']}{when}, {order['country']}.{check_days(order['days_ago'])}{note}")


def check_days(days):
    """A language model is bad at comparing numbers. So the computer does it, and the model only reads the result."""
    if days is None:
        return ""
    checks = [f"{what}: {'in time' if days <= limit else 'too late'} (limit {limit} days)" for what, limit in LIMITS.items()]
    if days > 45:
        checks.append(f"get a gift card for half of the price: {'in time' if days <= 60 else 'too late'} (limit 60 days)")
    return f" Checked by the computer: {', '.join(checks)}."


def track_parcel(order_id: OrderNumber) -> str:
    """Ask the delivery company where a parcel is right now. Only for orders that are in transit."""
    try:
        with urllib.request.urlopen(f"{PARCEL_SERVICE}{order_id}", timeout=5) as response:
            parcel = json.loads(response.read())
    except urllib.error.HTTPError:
        return f"Error: the delivery company has no open parcel for order {order_id}."
    except OSError:
        return "Error: the delivery company does not answer."
    return (f"The parcel of order {order_id} has the code {parcel['code']}. Place: {parcel['place']}, for {parcel['days']} days. "
            f"Search our policies for the tracking code {parcel['code']}, to see what it means.")


def search_policies(question: Annotated[str, Field(description="What you want to know, as a short question")]) -> str:
    """Search the rules of our shop, for example about returns, damage, tracking codes and payment. Ask about the problem, for example: item arrived broken. If the result does not help, search again with other words."""
    return "\n\n".join(piece.page_content.strip() for piece in search().find(question, 3))


def check_photo(order_id: OrderNumber) -> str:
    """Look at the photo that the customer sent for an order. It says how sure we are that the parcel is damaged."""
    rows = ask_database("SELECT damaged FROM tickets WHERE order_id = ? AND photo IS NOT NULL ORDER BY number DESC", [order_id])
    if not rows:
        return f"There is no photo for order {order_id}."
    chance = min(99, max(1, round(rows[0]["damaged"] * 100)))
    return f"There is a photo for order {order_id}. The parcel looks {'damaged' if chance >= 50 else 'fine'}, the chance of damage is {chance}%."


# ---------- Tools that do something ----------

def pay_back(order_id: OrderNumber, pieces: Pieces) -> str:
    """Pay money back to the customer. The computer knows the price and calculates the amount."""
    return compensate("pay back", order_id, pieces)


def send_new_item(order_id: OrderNumber, pieces: Pieces) -> str:
    """Send a new item to the customer, free of charge."""
    return compensate("new item", order_id, pieces)


def compensate(kind, order_id, pieces):
    """There is no real bank behind our shop. The payment is a new row in the table payouts."""
    rows = ask_database("SELECT * FROM orders WHERE order_id = ?", [order_id])
    if not rows:
        return f"Error: there is no order {order_id}."
    amount = round(pieces * rows[0]["price"], 2) if kind == "pay back" else 0
    change_database("INSERT INTO payouts (order_id, kind, pieces, amount) VALUES (?, ?, ?, ?)", [order_id, kind, pieces, amount])
    if kind == "pay back":
        return f"Done. We paid back £{amount:.2f} for {pieces} x {rows[0]['item']}."
    return f"Done. {pieces} x {rows[0]['item']} will be sent today, free of charge."


READ_TOOLS = [find_order, track_parcel, search_policies, check_photo]
MONEY_TOOLS = [pay_back, send_new_item]
