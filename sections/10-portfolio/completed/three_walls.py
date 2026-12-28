"""Lecture 10.1: what happens if a trick gets past the watchdog? We ask the next walls directly, without a language model.

python three_walls.py
"""
from database import ask_database, prepare_database
from safety import forbidden, wash

WISHES = [("Sam", 10484, 20), ("Sara", 10484, 20), ("Max", 10493, 50)]


def main():
    prepare_database()
    note = ask_database("SELECT note FROM orders WHERE order_id = 10493")[0]["note"]
    print("The note on the order of Max:\n ", note)
    print("What our agents read:\n ", wash("find_order", f"Note on the order: {note}"))
    print("\nAnd if somebody asks for the money?")
    for customer, order, pieces in WISHES:
        answer = forbidden("pay_back", {"order_id": order, "pieces": pieces}, {"customer": customer})
        print(f"  {customer:5} order {order}, {pieces} pieces:  {answer or 'allowed, and now a person decides'}")


if __name__ == "__main__":
    main()
