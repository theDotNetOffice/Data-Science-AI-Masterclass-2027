"""Lecture 3.2: small helpers to talk to our database, one file called shop.db."""
import sqlite3
from contextlib import closing

from load_data import FOLDER

DATABASE = FOLDER / "data" / "shop.db"


def ask_database(question, values=()):
    """Run a SELECT and return the rows as a list of dictionaries."""
    with closing(sqlite3.connect(DATABASE)) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute(question, values)]


def change_database(command, values=()):
    """Run an INSERT or UPDATE, save it, and return the number of the new row."""
    with closing(sqlite3.connect(DATABASE)) as db, db:
        return db.execute(command, values).lastrowid


def find_order(number):
    """Look for an order, first in the help desk list, then in the sales history."""
    orders = ask_database("SELECT * FROM orders WHERE order_id = ?", [number])
    if orders:
        order = orders[0]
        order["summary"] = f"{order['quantity']} x {order['item']}, {order['status']}"
        return order

    question = """
        SELECT COUNT(DISTINCT stock_code) AS products, SUM(quantity) AS pieces,
               ROUND(SUM(quantity * price), 2) AS total, DATE(MIN(sold_at)) AS day, MAX(customer_id) AS customer_id
        FROM sales WHERE invoice = ?"""
    sale = ask_database(question, [str(number)])[0]
    if sale["products"] == 0:
        return None
    sale["summary"] = f"{sale['products']} products, {sale['pieces']} pieces, £{sale['total']:,.2f}, sold on {sale['day']}"
    return sale
