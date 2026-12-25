"""Lecture 2.3: read a CSV file and a JSON file, and save a result."""
import csv
import json
from pathlib import Path

FOLDER = Path(__file__).resolve().parent


def load_orders(path):
    """Read orders from a CSV file into a dictionary with the order number as key."""
    orders = {}
    with open(path, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            row["order_id"] = int(row["order_id"])
            # TODO 1: change quantity to an int and price to a float
            orders[row["order_id"]] = row
    return orders


def load_messages(path):
    """Read customer messages from a JSON file."""
    with open(path, encoding="utf-8") as file:
        # TODO 2: read the JSON file and return the result
        return []


def save_json(data, path):
    """Write a list or dictionary to a JSON file."""
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    orders = load_orders(FOLDER / "data" / "orders.csv")
    messages = load_messages(FOLDER / "data" / "messages.json")
    print("Orders:", len(orders))
    print("Messages:", len(messages))
    print("Order 10482:", orders[10482]["item"], orders[10482]["status"])
