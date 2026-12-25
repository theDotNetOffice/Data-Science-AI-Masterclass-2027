"""Lecture 2.5: the help desk as a live app. FastAPI is the backend, web/index.html is the page.

Press Run, or type:  python app.py
Then open http://127.0.0.1:8000 (it opens by itself). Stop the app with Ctrl + C.
"""
import webbrowser
from threading import Timer

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from first_reply import write_draft
from load_data import FOLDER, load_messages, load_orders, save_json
from ticket import Ticket

load_dotenv()

app = FastAPI(title="Help desk")
orders = load_orders(FOLDER / "data" / "orders.csv")
tickets = []
drafts = {}


class NewMessage(BaseModel):
    """What the page has to send us. FastAPI refuses anything else."""

    customer: str = Field(min_length=1, max_length=60)
    message: str = Field(min_length=1, max_length=1000)


def show(number):
    """Everything the page needs to draw one ticket."""
    ticket = tickets[number]
    return {
        "number": number,
        "customer": ticket.customer,
        "message": ticket.message,
        "status": ticket.status,
        "order_id": ticket.order_id,
        "order": orders.get(ticket.order_id),
        "draft": drafts.get(number),
    }


# TODO 1: answer GET requests to "/api/tickets" with this function
def list_tickets():
    return [show(number) for number in range(len(tickets))]


@app.post("/api/tickets")
def add_ticket(new: NewMessage):
    # TODO 2: make a Ticket, read its message and add it to tickets
    # TODO 3: return show(...) for the new ticket
    raise HTTPException(501, "Finish TODO 2 and 3 in app.py")


@app.post("/api/tickets/{number}/draft")
def draft_reply(number: int):
    if number < 0 or number >= len(tickets):
        raise HTTPException(404, "This ticket does not exist")
    ticket = tickets[number]
    order = orders.get(ticket.order_id)
    if order is None:
        # TODO 4: change this text, then restart the app and try Tom's message again
        drafts[number] = f"Hello {ticket.customer}, we could not find your order. Could you please send us the order number?"
    else:
        try:
            drafts[number] = write_draft(ticket, order)
        except Exception as error:
            print("AI model error:", error)
            raise HTTPException(503, "The AI model did not answer. Run setup_check.py from Section 1.")
    save_json(list_tickets(), FOLDER / "outputs" / "tickets.json")
    return show(number)


# The page itself. This line stays last, so the /api addresses above are found first.
app.mount("/", StaticFiles(directory=FOLDER / "web", html=True))


if __name__ == "__main__":
    for entry in load_messages(FOLDER / "data" / "messages.json"):
        try:
            add_ticket(NewMessage(**entry))
        except HTTPException as error:
            print(error.detail)
    Timer(1.5, webbrowser.open, ["http://127.0.0.1:8000"]).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)
