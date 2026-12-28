"""Lecture 10.2: everything that belongs to one business stands in the file desk.json. The program itself is the same for every business.

To build a desk for another business, use new_desk.py.
"""
from load_data import FOLDER, load_messages

DESK = load_messages(FOLDER / "desk.json")
TOPICS = sorted(DESK["topics"])


def for_the_page():
    """What the page for customers has to know. The first rules stay with us."""
    return {name: DESK[name] for name in ("name", "hello", "footer", "found", "photos", "examples")} | {
        "topics": {topic: facts["says"] for topic, facts in DESK["topics"].items()}}
