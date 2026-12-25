"""Small build 1: an expense tracker that remembers your spending."""
import json
from pathlib import Path

FILE = Path(__file__).resolve().parent / "expenses.json"


def load_expenses():
    if not FILE.exists():
        return []
    return json.loads(FILE.read_text(encoding="utf-8"))


def save_expenses(expenses):
    FILE.write_text(json.dumps(expenses, indent=2), encoding="utf-8")


def add_expense(expenses, name, amount, category):
    # TODO 1: change the amount to a float
    # TODO 2: raise a ValueError if it is not more than zero
    # TODO 3: add a dictionary with name, amount and category to the list
    pass


def total_by_category(expenses):
    totals = {}
    # TODO 4: loop over the expenses and add each amount to its category
    return totals


def main():
    expenses = load_expenses()
    while True:
        name = input("What did you buy? (Enter to finish) ")
        if name == "":
            break
        try:
            add_expense(expenses, name, input("How much? "), input("Category? "))
        except ValueError as error:
            print("Not saved:", error)
    save_expenses(expenses)
    for category, total in total_by_category(expenses).items():
        print(f"{category}: {total:.2f}")


if __name__ == "__main__":
    main()
