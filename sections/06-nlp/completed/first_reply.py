"""Lecture 2.3: the AI model writes a first draft. New in 3.2: the order comes from the database."""
from dotenv import load_dotenv

from ai_model import ask
from database import find_order
from ticket import Ticket

load_dotenv()  # finds the .env file in this folder or in a folder above it


def write_draft(ticket, order):
    prompt = f"""You work at the help desk of a small online shop.
Write a kind reply of two short sentences to {ticket.customer}.
Say sorry, and say that a person will check the order today.
Do not promise a refund.

Order: {order["summary"]}
Message: {ticket.message}"""
    return ask(prompt)


if __name__ == "__main__":
    ticket = Ticket("Meera", "Order 10482 arrived with a broken cup. I want my money back.")
    ticket.read_message()
    print(ticket)
    print(write_draft(ticket, find_order(ticket.order_id)))
