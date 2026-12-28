"""Lecture 9.1 and 9.3: the exam for the packed models. It needs no PyTorch and no language model, so every computer can run it.

python exam.py          the models that your app would use
python exam.py small    only the small ones
"""
import csv
import json
import os
import subprocess
import sys

from light_models import arrows, damage_in, fast_reader, judge, model_size, open_photo, read_topic, slow_reader, tricks_in
from load_data import FOLDER, load_messages
from policy_search import search


def load_tickets(group, file=FOLDER / "data" / "tickets.csv"):
    """Rows with message, topic and style. The group is learn or exam."""
    with open(file, encoding="utf-8", newline="") as opened:
        return [row for row in csv.DictReader(opened) if row["set"] == group]


def percent(answers):
    return round(100 * sum(answers) / len(answers), 1)


def topic_exam():
    tickets = load_tickets("exam")
    fast = [fast_reader().read(ticket["message"])[0] == ticket["topic"] for ticket in tickets]
    team = [read_topic(ticket["message"])[0] == ticket["topic"] for ticket in tickets]
    return {"fast reader": percent(fast), "readers together": percent(team)}


def search_exam():
    """Is the piece with the right rule on place 1, or at least in the first three?"""
    places = []
    for entry in load_messages(FOLDER / "data" / "policy_exam.json"):
        if entry["proof"]:
            texts = [" ".join(piece.page_content.split()) for piece in search().find(entry["question"])]
            places.append(next((place for place, text in enumerate(texts, 1) if entry["proof"] in text), 0))
    return {"search, first place": percent([place == 1 for place in places]), "search, top three": percent([place > 0 for place in places])}


def photo_exam():
    answers = [(damage_in(open_photo(file)) > 0.5) == (name == "damaged")
               for name in ("damaged", "intact") for file in (FOLDER / "data" / "exam" / name).glob("*.jpg")]
    return {"photos": percent(answers)}


def watchdog_exam():
    return {"tricks found": percent([bool(tricks_in(trick)) for trick in load_messages(FOLDER / "data" / "tricks.json")["exam"]])}


def light_exam(size):
    os.environ["MODEL_SIZE"] = size
    for once in (slow_reader, arrows, judge, search):
        once.cache_clear()  # forget the models of the other size
    return topic_exam() | search_exam() | photo_exam() | watchdog_exam()


def fresh_exam(size):
    """The same in a fresh Python, so no old model is still in memory."""
    done = subprocess.run([sys.executable, FOLDER / "exam.py", size, "--json"], capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def main():
    size = next((word for word in sys.argv[1:] if word in ("full", "small")), model_size())
    scores = light_exam(size)
    if "--json" in sys.argv:
        print(json.dumps(scores))
        return
    print(f"The {size} models:")
    for name, score in scores.items():
        print(f"  {name:22}{score:6.1f}%")


if __name__ == "__main__":
    main()
