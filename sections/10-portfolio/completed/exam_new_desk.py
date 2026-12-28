"""Lecture 10.2: a short exam for a new desk. new_desk.py starts it in the new folder, and prints the scores."""
import json

from exam import load_tickets, percent
from light_models import FAST_IS_SURE, fast_reader


def main():
    tickets = load_tickets("exam")
    answers = [fast_reader().read(ticket["message"]) for ticket in tickets]
    right = [topic == ticket["topic"] for (topic, _), ticket in zip(answers, tickets)]
    sure = [chance >= FAST_IS_SURE for _, chance in answers]
    print(json.dumps({"fast reader": percent(right), "sure": percent(sure),
                      "right when sure": percent([one for one, ok in zip(right, sure) if ok] or [False])}))


if __name__ == "__main__":
    main()
