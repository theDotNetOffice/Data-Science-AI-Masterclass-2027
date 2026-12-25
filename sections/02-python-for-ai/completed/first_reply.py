"""Lecture 2.3: messages become tickets, and the AI model writes a first draft."""
from dotenv import load_dotenv

from ai_model import ask
from load_data import FOLDER, load_messages, load_orders, save_json
from ticket import Ticket

load_dotenv()  # finds the .env file in this folder or in a folder above it


def write_draft(ticket, order):
    prompt = f"""You work at the help desk of a small online shop.
Write a kind reply of two short sentences to {ticket.customer}.
Say sorry, and say that a person will check the order today.
Do not promise a refund.

Order: {order["quantity"]} x {order["item"]}, {order["status"]}
Message: {ticket.message}"""
    return ask(prompt)


def main():
    orders = load_orders(FOLDER / "data" / "orders.csv")
    messages = load_messages(FOLDER / "data" / "messages.json")

    tickets = []
    for entry in messages:
        ticket = Ticket(entry["customer"], entry["message"])
        ticket.read_message()
        tickets.append(ticket)
        print(ticket)

    first = tickets[0]
    try:
        draft = write_draft(first, orders[first.order_id])
    except Exception as error:
        print("\nThe AI model did not answer:", error)
        print("Run setup_check.py from Section 1, then try again.")
        return
    print("\nDraft for", first.customer)
    print(draft)

    results = [vars(ticket) for ticket in tickets]
    results[0]["draft"] = draft
    save_json(results, FOLDER / "outputs" / "tickets.json")
    print("\nSaved outputs/tickets.json")


if __name__ == "__main__":
    main()
