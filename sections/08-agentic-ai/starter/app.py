"""The live help desk. New in Section 8: agents that use tools, a team of four agents, and a page where a person says yes or no.

Run make_database.py, choose_model.py, photo_check.py, ticket_sorter.py, word_vectors.py, ticket_reader.py,
policy_search.py and better_search.py once. Then press Run here, or type:  python app.py
Then open http://localhost:8000 (it opens by itself). Stop the app with Ctrl + C.
"""
import webbrowser
from functools import lru_cache
from threading import Timer

import numpy as np
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from agents import prepare_agents
from agents import router as agent_router
from ai_lab import router as ai_router
from choose_model import MODEL_FILE
from customers import groups_of_today, router, today
from database import DATABASE, ask_database, change_database, find_order
from load_data import FOLDER, load_messages
from parcel_photos import PHOTOS
from photo_check import PHOTO_MODEL
from photos import TICKET_PHOTOS, checker, prepare_tickets
from photos import router as photo_router
from policies import prepare_drafts, search, simple_search, write_policy_draft
from policies import router as policy_router
from policy_search import POLICIES, SEARCH_FOLDER
from sales_questions import ORDER_LINES
from text_steps import hide_private
from texts import prepare_topics, save_topic, team, transformer
from texts import router as text_router
from ticket import Ticket
from ticket_reader import READER_FILE
from ticket_sorter import SORTER_FILE
from vectors import most_similar, product_matrix
from word_vectors import SHOP_FILE

load_dotenv()

app = FastAPI(title="Help desk")
app.include_router(router)         # the three pages of Section 4 live in customers.py
app.include_router(photo_router)   # the two pages of Section 5 live in photos.py
app.include_router(text_router)    # the Text lab of Section 6 lives in texts.py
app.include_router(ai_router)      # the AI lab of Section 7 lives in ai_lab.py
app.include_router(policy_router)  # the policy chat of Section 7 lives in policies.py
app.include_router(agent_router)   # the agents of Section 8 live in agents.py


class NewMessage(BaseModel):
    """What the page has to send us. FastAPI refuses anything else."""

    customer: str = Field(min_length=1, max_length=60)
    message: str = Field(min_length=1, max_length=1000)


# ---------- Tickets, now kept in the database ----------

def show(ticket):
    """Everything the page needs to draw one ticket."""
    ticket["order"] = find_order(ticket["order_id"]) if ticket["order_id"] else None
    number = ticket["order"] and ticket["order"].get("customer_id")
    ticket["buyer"] = {"number": number, "chance": float(today()["chance"][number])} if number else None
    return ticket


def get_ticket(number):
    rows = ask_database("SELECT * FROM tickets WHERE number = ?", [number])
    if not rows:
        raise HTTPException(404, "This ticket does not exist")
    return show(rows[0])


@app.get("/api/tickets")
def list_tickets():
    return [show(ticket) for ticket in ask_database("SELECT * FROM tickets ORDER BY number")]


@app.post("/api/tickets")
def add_ticket(new: NewMessage):
    ticket = Ticket(new.customer, hide_private(new.message))
    ticket.read_message()
    number = change_database(
        "INSERT INTO tickets (customer, message, order_id, status) VALUES (?, ?, ?, ?)",
        [ticket.customer, ticket.message, ticket.order_id, ticket.status],
    )
    save_topic(number, ticket.message)
    return get_ticket(number)


@app.post("/api/tickets/{number}/draft")
def draft_reply(number: int):
    ticket = get_ticket(number)
    try:
        write_policy_draft(ticket)
    except Exception as error:
        print("AI model error:", error)
        raise HTTPException(503, "The AI model did not answer. Run setup_check.py from Section 1.")
    return get_ticket(number)


# ---------- The Sales page ----------

@app.get("/api/countries")
@lru_cache
def countries():
    rows = ask_database("SELECT country FROM sales GROUP BY country HAVING COUNT(DISTINCT invoice) >= 50 ORDER BY country")
    return [row["country"] for row in rows]


@app.get("/api/sales")
@lru_cache
def sales(country: str = ""):
    where, values = ("WHERE country = ?", [country]) if country else ("", [])
    orders = ask_database(f"SELECT SUM(quantity * price) AS value FROM sales {where} GROUP BY invoice", values)
    if not orders:
        raise HTTPException(404, "We have no sales in this country")
    value = np.array([order["value"] for order in orders])
    months = ask_database(
        f"SELECT STRFTIME('%Y-%m', sold_at) AS month, ROUND(SUM(quantity * price)) AS revenue "
        f"FROM sales {where} GROUP BY month ORDER BY month", values)
    products = ask_database(
        f"SELECT products.stock_code, products.product, SUM(sales.quantity) AS pieces FROM sales "
        f"JOIN products ON products.stock_code = sales.stock_code {where} "
        f"GROUP BY sales.stock_code ORDER BY pieces DESC LIMIT 5", values)
    return {
        "revenue": float(value.sum()),
        "orders": len(value),
        "mean": float(value.mean()),
        "median": float(np.median(value)),
        "months": months,
        "products": products,
        "last_day": ask_database("SELECT DATE(MAX(sold_at)) AS day FROM sales")[0]["day"],
    }


# ---------- Order lookup and similar products ----------

@app.get("/api/orders/{number}")
def look_up_order(number: str):
    lines = ask_database(ORDER_LINES, [number])
    if not lines:
        raise HTTPException(404, f"Order {number} is not in the sales history")
    return {"number": number, "order": find_order(number), "lines": lines}


@lru_cache
def matrix_once():
    """The matrix takes a few seconds, so we build it one time and keep it."""
    return product_matrix()


@app.get("/api/products/{stock_code}/similar")
def similar(stock_code: str):
    matrix, products = matrix_once()
    if stock_code not in products:
        raise HTTPException(404, "Too few customers bought this product, so we cannot compare it")
    names = {row["stock_code"]: row["product"] for row in ask_database("SELECT * FROM products")}
    found = most_similar(matrix, products.index(stock_code))
    return [{"product": names[products[row]], "score": round(score, 2)} for row, score in found]


# The page itself. This line stays last, so the /api addresses above are found first.
app.mount("/policies", StaticFiles(directory=POLICIES))
app.mount("/charts", StaticFiles(directory=FOLDER / "outputs"))
app.mount("/ticket-photos", StaticFiles(directory=TICKET_PHOTOS))
app.mount("/parcels", StaticFiles(directory=PHOTOS))
app.mount("/", StaticFiles(directory=FOLDER / "web", html=True))


if __name__ == "__main__":
    if not DATABASE.exists():
        raise SystemExit("There is no database yet. Please run make_database.py first.")
    if not MODEL_FILE.exists():
        raise SystemExit("There is no trained model yet. Please run choose_model.py first.")
    if not PHOTO_MODEL.exists():
        raise SystemExit("There is no photo model yet. Please run photo_check.py first.")
    for file, program in ((SORTER_FILE, "ticket_sorter.py"), (SHOP_FILE, "word_vectors.py"), (READER_FILE, "ticket_reader.py")):
        if not file.exists():
            raise SystemExit(f"One reader is missing. Please run {program} first.")
    if not SEARCH_FOLDER.exists():
        raise SystemExit("There is no policy search yet. Please run policy_search.py and better_search.py first.")
    print("Loading the customers, the models and the policy search ...")
    groups_of_today(4)
    checker()
    team()
    transformer()
    search()
    simple_search()
    prepare_tickets()
    prepare_topics()
    prepare_drafts()
    prepare_agents()
    if not ask_database("SELECT number FROM tickets"):
        for entry in load_messages(FOLDER / "data" / "messages.json"):
            add_ticket(NewMessage(**entry))
    Timer(1.5, webbrowser.open, ["http://localhost:8000"]).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)
