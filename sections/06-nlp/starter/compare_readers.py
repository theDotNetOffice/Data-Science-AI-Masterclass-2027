"""Lecture 6.6: rules, TF-IDF, a transformer and a big language model read the same 120 tickets.

python compare_readers.py          the first three, a few seconds
python compare_readers.py --big    also your AI model from the .env file, this takes some minutes
"""
import sys
import time

import joblib
import numpy as np
from dotenv import load_dotenv

from ai_model import ask
from load_data import FOLDER, load_messages, save_json
from meaning import understand
from ticket_reader import TOPICS, load_ticket_reader
from ticket_sorter import SORTER_FILE, exam_report, load_tickets

load_dotenv()  # which AI model do you use? The answer is in your .env file

ANSWERS_FILE = FOLDER / "outputs" / "big_model_answers.json"
QUESTION = """Sort this message to an online shop into one topic.
delivery: where is the parcel, when does it come
damaged: broken, not working, wrong or missing item
refund: give it back, exchange it, get the money back
change: change or cancel an order that is not sent yet
payment: paying, prices on the bill, invoice, discount
question: anything else about products or the shop
Answer with one word only: the topic.

Message: {}
Topic:"""
FAST_IS_SURE, TRANSFORMER_IS_SURE = 0.6, 0.9


def ask_big_model(message):
    """A language model may answer with a whole sentence, so we look for the first topic in it."""
    answer = ask(QUESTION.format(message)).lower()
    found = [topic for topic in TOPICS if topic in answer]
    return min(found, key=answer.find) if found else "no topic"


def big_model_answers(messages):
    """Every answer is saved at once. If you stop the program, it goes on from there the next time."""
    saved = load_messages(ANSWERS_FILE) if ANSWERS_FILE.exists() else {}
    for number, message in enumerate(messages, 1):
        if message not in saved:
            start = time.perf_counter()
            saved[message] = [ask_big_model(message), round(time.perf_counter() - start, 2)]
            save_json(saved, ANSWERS_FILE)
            print(f"\r  the big model reads ticket {number} of {len(messages)}", end="", flush=True)
    print()
    return [saved[message][0] for message in messages], float(np.median([saved[message][1] for message in messages]))


class ReaderTeam:
    """The fast reader goes first. The transformer helps when it is not sure. The rest goes to a person."""

    def __init__(self):
        self.sorter = joblib.load(SORTER_FILE)
        self.reader = load_ticket_reader()

    def fast(self, message):
        chances = self.sorter.predict_proba([message])[0]
        return str(self.sorter.classes_[chances.argmax()]), float(chances.max())

    def read(self, message):
        """Returns the topic, how sure we are, and who made the decision."""
        topic, chance = self.fast(message)
        # TODO 1: only stop here when the fast reader is sure, if chance >= FAST_IS_SURE
        if True:
            return topic, chance, "fast reader"
        topic, chance = self.reader.read([message])[0]
        return topic, chance, "transformer" if chance >= TRANSFORMER_IS_SURE else "a person"


def timed(read, messages):
    start = time.perf_counter()
    return [read(message) for message in messages], time.perf_counter() - start


def main():
    messages, topics, _ = load_tickets("exam")
    team = ReaderTeam()
    team.read(messages[0])  # the first call is always slow, so we do not count it

    print("The exam, 120 tickets:")
    exam_report("rules", *timed(lambda message: understand(message).topic, messages))
    exam_report("TF-IDF", *timed(lambda message: team.fast(message)[0], messages))
    exam_report("transformer", *timed(lambda message: team.reader.read([message])[0][0], messages))
    if "--big" in sys.argv:
        answers, seconds = big_model_answers(messages)
        exam_report("big language model", answers, seconds * len(messages))

    print("\nThe team:")
    results = [team.read(message) for message in messages]
    for who in ("fast reader", "transformer", "a person"):
        right = [topic == answer for (topic, _, decided), answer in zip(results, topics) if decided == who]
        score = f", {np.mean(right):.0%} right" if right else ""
        note = "  (the best guess, a person decides)" if who == "a person" else ""
        print(f"  {who:12} {len(right):3} tickets{score}{note}")


if __name__ == "__main__":
    main()
