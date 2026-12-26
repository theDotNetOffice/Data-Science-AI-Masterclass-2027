"""Lecture 6.1: one message, three jobs. Read the text, understand it, and write an answer."""
from dataclasses import dataclass

from ticket import find_order_number

# For each topic, a few words that customers use. Everything else is a question.
TOPIC_WORDS = {
    "damaged": ["broken", "crack", "damaged", "missing", "wrong item", "does not work", "scratch"],
    "delivery": ["where is", "arrive", "deliver", "parcel", "tracking", "courier", "late"],
    "refund": ["money back", "refund", "return", "send back", "exchange"],
    "change": ["cancel", "change", "address", "add ", "remove"],
    "payment": ["pay", "paid", "charged", "invoice", "card", "discount"],
}
FEELING_WORDS = {
    "upset": ["angry", "terrible", "never", "unacceptable", "again", "still", "disappointed", "worst"],
    "happy": ["thank", "great", "love", "perfect", "happy", "wonderful"],
}
ANSWERS = {
    "delivery": "we are checking where your parcel is",
    "damaged": "we are sorry that something is wrong with your order",
    "refund": "we are checking your return",
    "change": "we are looking at your order before it is sent",
    "payment": "we are checking your payment",
    "question": "thank you for your question",
}


@dataclass
class Meaning:
    """What the customer means. Every reader in this section gives back this same small form."""

    topic: str
    feeling: str
    order_id: int | None


def most_words(text, lists, otherwise):
    """Which list has the most words in this text?"""
    # TODO 1: count for each list how many of its words are in the text, with sum(word in text for word in words)
    points = {name: 0 for name, words in lists.items()}
    best = max(points, key=points.get)
    return best if points[best] else otherwise


def understand(message):
    """NLU: from words to meaning."""
    text = message.lower()
    try:
        order_id = find_order_number(message)
    except ValueError:
        order_id = None
    return Meaning(most_words(text, TOPIC_WORDS, "question"), most_words(text, FEELING_WORDS, "calm"), order_id)


def write_reply(customer, meaning):
    """NLG: from meaning to words."""
    start = f"Hello {customer}, we are sorry for the trouble." if meaning.feeling == "upset" else f"Hello {customer}."
    about = f" about order {meaning.order_id}" if meaning.order_id else ""
    return f"{start} We read your message{about}, and {ANSWERS[meaning.topic]}. A person will write to you today."


MESSAGES = [
    ("Meera", "Order 10482 arrived with a broken cup."),
    ("Leo", "Hello, where is order #10483? I am still waiting!"),
    ("Ben", "Great, another broken cup. Thank you so much!"),
]

if __name__ == "__main__":
    for customer, message in MESSAGES:
        meaning = understand(message)
        print("Message:", message)
        print("Meaning:", meaning)
        print("Reply:  ", write_reply(customer, meaning), "\n")
