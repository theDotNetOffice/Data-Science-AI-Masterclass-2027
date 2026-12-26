"""Lecture 6.3: sort the tickets with TF-IDF and logistic regression. Fast, small and strong."""
import csv
import time

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from load_data import FOLDER

SORTER_FILE = FOLDER / "data" / "ticket_sorter.joblib"


def load_tickets(name):
    """The learning set has 240 tickets, the exam has 120. Returns the messages, the topics and the style."""
    with open(FOLDER / "data" / "tickets.csv", encoding="utf-8", newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["set"] == name]
    return [[row[column] for row in rows] for column in ("message", "topic", "style")]


def exam_report(name, answers, seconds=None):
    """How many are right: all, the plain tickets, and the tickets in other words?"""
    _, topics, styles = load_tickets("exam")
    right = np.array(answers) == np.array(topics)
    plain = np.array(styles) == "plain"
    speed = "" if seconds is None else f"   {seconds / len(topics) * 1000:8.2f} ms each"
    print(f"  {name:22} all {right.mean():6.1%}   plain {right[plain].mean():6.1%}   other words {right[~plain].mean():6.1%}{speed}")
    return right


def ticket_sorter():
    """Only words with letters. Otherwise the model learns by heart that order 10482 is always broken."""
    # TODO 1: this one only looks at the 20 most used words. Take all words, but only with letters:
    #         TfidfVectorizer(sublinear_tf=True, token_pattern="[a-z]{2,}")
    return make_pipeline(TfidfVectorizer(max_features=20), LogisticRegression(alpha=0.1, max_iter=1000))


def strongest_words(sorter, topic, count=6):
    """Which words push a message to this topic?"""
    words, model = sorter[0].get_feature_names_out(), sorter[-1]
    weights = model.coef_[list(model.classes_).index(topic)]
    return [str(words[number]) for number in np.argsort(weights)[::-1][:count]]


def why(sorter, message, topic, count=5):
    """The words of one message, and how much each one speaks for the topic."""
    words, model = sorter[0].get_feature_names_out(), sorter[-1]
    values = sorter[0].transform([message]).toarray()[0] * model.coef_[list(model.classes_).index(topic)]
    order = np.argsort(np.abs(values))[::-1][:count]
    return [(str(words[number]), round(float(values[number]), 2)) for number in order if values[number]]


def main():
    messages, topics, _ = load_tickets("learn")
    sorter = ticket_sorter().fit(messages, topics)
    print(f"Learned from {len(messages)} tickets with {len(sorter[0].vocabulary_)} different words\n")
    for topic in sorter.classes_:
        print(f"  {topic:9} {', '.join(strongest_words(sorter, topic))}")

    exam, _, _ = load_tickets("exam")
    start = time.perf_counter()
    answers = sorter.predict(exam)
    print("\nThe exam:")
    exam_report("TF-IDF", answers, time.perf_counter() - start)
    for message in ["The cup is broken.", "My tea ends up on the table instead of in my mouth."]:
        print(f"  {sorter.predict([message])[0]:9} {message}")

    joblib.dump(sorter, SORTER_FILE)
    print(f"Saved data/{SORTER_FILE.name}, {SORTER_FILE.stat().st_size / 1000:.0f} KB")


if __name__ == "__main__":
    main()
