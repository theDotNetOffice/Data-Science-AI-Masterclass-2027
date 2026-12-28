"""Lecture 3.2 and 9.1: small helpers to talk to our database, one file called desk.db.

Everything that changes while the app is running lives in one folder: live. In lecture 9.3, this folder gets a safe place outside of the box.
"""
import csv
import os
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from load_data import FOLDER

LIVE = Path(os.getenv("LIVE_FOLDER", FOLDER / "live"))
DATABASE = LIVE / "desk.db"
TABLES = """
CREATE TABLE IF NOT EXISTS tickets (number INTEGER PRIMARY KEY, code TEXT UNIQUE, created TEXT DEFAULT CURRENT_TIMESTAMP, visitor TEXT,
    customer TEXT, message TEXT, order_id INTEGER, photo TEXT, damaged REAL, status TEXT DEFAULT 'new', reply TEXT,
    topic TEXT, chance REAL, decided TEXT, unknown REAL, right_topic TEXT);
CREATE TABLE IF NOT EXISTS runs (number INTEGER PRIMARY KEY, ticket INTEGER, status TEXT, wish TEXT, action TEXT, events TEXT DEFAULT '[]',
    seconds REAL DEFAULT 0, read INTEGER DEFAULT 0, written INTEGER DEFAULT 0, answer TEXT);
CREATE TABLE IF NOT EXISTS payouts (number INTEGER PRIMARY KEY, order_id INTEGER, kind TEXT, pieces INTEGER, amount REAL);
CREATE TABLE IF NOT EXISTS customer_notes (number INTEGER PRIMARY KEY, customer TEXT, note TEXT);
"""


@contextmanager
def connect():
    """Open the database, save the changes, and close it again."""
    with closing(sqlite3.connect(DATABASE, timeout=20)) as db, db:
        db.row_factory = sqlite3.Row
        yield db


def ask_database(question, values=()):
    """Run a SELECT and return the rows as a list of dictionaries."""
    with connect() as db:
        return [dict(row) for row in db.execute(question, values)]


def change_database(command, values=()):
    """Run an INSERT or UPDATE, save it, and return the number of the new row."""
    with connect() as db:
        return db.execute(command, values).lastrowid


def prepare_database():
    """You can call this as often as you like. Tickets stay as they are, and the orders of today are read again."""
    LIVE.mkdir(parents=True, exist_ok=True)
    with open(FOLDER / "data" / "orders.csv", encoding="utf-8", newline="") as file:
        orders = [{name: value or None for name, value in row.items()} for row in csv.DictReader(file)]
    with connect() as db:
        db.executescript(TABLES)
        db.execute("DROP TABLE IF EXISTS orders")
        db.execute("""CREATE TABLE orders (order_id INTEGER, customer TEXT, item TEXT, quantity INTEGER, price REAL,
            status TEXT, days_ago REAL, country TEXT, note TEXT)""")
        names = list(orders[0])
        db.executemany(f"INSERT INTO orders ({', '.join(names)}) VALUES ({', '.join(':' + name for name in names)})", orders)
