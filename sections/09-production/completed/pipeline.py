"""Lecture 9.3: from tickets to a tested model, with one command. If the new model is worse, it stays outside.

python pipeline.py                              check the data, train, give the exam, and save
python pipeline.py --data data/spoiled.csv      the same with another file
"""
import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from exam import fresh_exam, load_tickets, percent
from light_models import MODELS, TOPICS, FastReader
from make_sorter import make_sorter

LOOKS_AT, ALPHA = "words and pairs", 0.3  # the winner of our experiments


class Stop(Exception):
    """One step has said no. Everything after it does not happen."""


def check_data(file):
    """Step 1. Bad data makes bad models, so we look before we train."""
    with open(file, encoding="utf-8", newline="") as opened:
        rows = list(csv.DictReader(opened))
    if not rows or not {"set", "message", "topic", "style"} <= set(rows[0]):
        raise Stop("a column is missing")
    wrong = {row["topic"] for row in rows} - set(TOPICS)
    if wrong:
        raise Stop(f"unknown topics: {', '.join(sorted(wrong))}")
    if any(not row["message"].strip() for row in rows):
        raise Stop("a message is empty")
    learn, exam = load_tickets("learn", file), load_tickets("exam", file)
    if {row["message"] for row in learn} & {row["message"] for row in exam}:
        raise Stop("some tickets are in the learning set and in the exam")
    fewest = min(Counter(row["topic"] for row in learn).values())
    if fewest < 30:
        raise Stop(f"one topic has only {fewest} tickets to learn from")
    return f"{len(learn)} tickets to learn, {len(exam)} for the exam"


def train(file):
    """Step 2. The whole model becomes a small text file, like in lecture 9.1."""
    tickets = load_tickets("learn", file)
    words, model = make_sorter(LOOKS_AT, ALPHA).fit([ticket["message"] for ticket in tickets], [ticket["topic"] for ticket in tickets])
    return {"words": words.get_feature_names_out().tolist(), "rare": words.idf_.round(6).tolist(), "longest": words.ngram_range[1],
            "topics": model.classes_.tolist(), "weights": model.coef_.round(6).tolist(), "start": model.intercept_.round(6).tolist()}


def give_exam(model):
    """Step 3. Always our own exam, never the one from the new file. Otherwise, a wrong file could pass its own wrong exam."""
    reader = FastReader(model)
    return percent([reader.read(ticket["message"])[0] == ticket["topic"] for ticket in load_tickets("exam")])


def compare(score):
    """Step 4, the gate. The new model has to be at least as good as the one that works today."""
    today = json.loads((MODELS / "card.json").read_text(encoding="utf-8"))["exam"]["small"]["fast reader"]
    if score < today:
        raise Stop(f"the new model has {score}%, but the model of today has {today}%")
    return f"{score}% now, {today}% before"


def write_card(card):
    (MODELS / "card.json").write_text(json.dumps(card, indent=2), encoding="utf-8")


def save(model, file):
    """Step 5. The new model, its fingerprint, and all exams once more, because the readers work together."""
    data = json.dumps(model).encode("utf-8")
    (MODELS / "sorter.json").write_bytes(data)
    card = json.loads((MODELS / "card.json").read_text(encoding="utf-8"))
    card["version"], card["sorter"] = date.today().isoformat(), f"{LOOKS_AT}, alpha {ALPHA}, from {Path(file).name}"
    card["files"]["sorter.json"] = {"megabytes": round(len(data) / 1e6, 1), "sha256": hashlib.sha256(data).hexdigest()}
    write_card(card)
    for size in ("full", "small"):
        if (MODELS / size / "reader.onnx").exists():
            card["exam"][size] = fresh_exam(size)
    write_card(card)


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--data", default="data/tickets.csv")
    file = Path(options.parse_args().data)
    try:
        print("1. Check the data:   ", check_data(file))
        model = train(file)
        print("2. Train:            ", len(model["words"]), "words and pairs")
        score = give_exam(model)
        print("3. The exam:         ", f"{score}%")
        print("4. Better than today?", compare(score))
    except Stop as reason:
        print("STOP:", reason)
        print("Nothing has changed. The help desk works with the old model.")
        sys.exit(1)  # every program after us can see that something went wrong
    save(model, file)
    print("5. Saved in the folder models. Start the app again, and it uses the new one.")


if __name__ == "__main__":
    main()
