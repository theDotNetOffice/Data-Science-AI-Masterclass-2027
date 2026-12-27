"""Lecture 7.2: prompts that work. Rules, examples, and a form that our app can read."""
import sys
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel

from ai_model import ask
from load_data import FOLDER, load_messages
from meaning import FEELING_WORDS, most_words
from text_steps import order_number_in

load_dotenv()

RULES = """You write for the help desk of a small online gift shop.
Write two or three short, warm sentences in simple English, and use the first name of the customer.
Never promise a refund, a new item or a date. A person decides that.
Never invent facts about the order."""

HOW_TO_FILL = """Read the message and fill in the form.
topic: what the message is about.
feeling: upset if something went wrong and the customer is angry, sad or ironic. happy only if the customer is really glad. In all other cases calm.
order_id: the order number in the message, or null.
reply: your answer to the customer. About the order, say only what you can read here.

Examples:
Customer Ana writes: Wow, already the third wrong parcel. You are the best!
topic: damaged, feeling: upset, order_id: null
reply: Hi Ana, I am very sorry that this happened again. Could you please send me the order number? A colleague will look at it today.
Customer Jo writes: The lamp is on my desk and it looks lovely. Do you have it in blue?
topic: question, feeling: happy, order_id: null
reply: Hi Jo, I am glad that you like the lamp. A colleague will check if we have it in blue.
Customer Kim writes: Hello, please send order 11300 to my office.
topic: change, feeling: calm, order_id: 11300
reply: Hi Kim, thank you for your message. Please send me the address of your office. A colleague will check if we can still change it."""


class Reply(BaseModel):
    """The form. The model has to fill in exactly these fields."""

    topic: Literal["change", "damaged", "delivery", "payment", "question", "refund"]
    feeling: Literal["calm", "happy", "upset"]
    order_id: int | None
    reply: str


def message_of(customer, message):
    return f"Customer {customer} writes: {message}"


def with_nothing(customer, message):
    return ask(f"Answer this customer: {message}", temperature=0)


def with_rules(customer, message):
    return ask(message_of(customer, message), temperature=0)  # TODO 1: give the model our RULES, with system=RULES


def with_a_form(customer, message, more=""):
    """The answer is a filled form. We can work with it, but we still check what a rule can check better."""
    answer = ask(message_of(customer, message) + more, system=f"{RULES}\n\n{HOW_TO_FILL}", form=Reply, temperature=0)
    reply = Reply.model_validate_json(answer)
    # TODO 2: a model can invent an order number. Replace reply.order_id with our own rule: order_number_in(message)
    return reply


# ---------- A small exam: who understands the feeling? ----------

class Feeling(BaseModel):
    feeling: Literal["calm", "happy", "upset"]


def ask_feeling(prompt, form, system=None):
    return form.model_validate_json(ask(prompt, system=system, form=form, temperature=0)).feeling


def feeling_exam():
    exam = load_messages(FOLDER / "data" / "feelings.json")
    ways = {
        "word lists": lambda text: most_words(text.lower(), FEELING_WORDS, "calm"),
        "only the question": lambda text: ask_feeling(f"Message: {text}\nWhat is the feeling of this customer?", Feeling),
        "rules and examples": lambda text: ask_feeling(f"Message: {text}\nFill in only the feeling.", Feeling, HOW_TO_FILL),
    }
    print(f"\nThe feeling exam, {len(exam)} messages:")
    for name, read in ways.items():
        answers = [read(entry["message"]) for entry in exam]
        right = sum(answer == entry["feeling"] for answer, entry in zip(answers, exam))
        wrong = [entry["message"] for answer, entry in zip(answers, exam) if answer != entry["feeling"]]
        print(f"  {name:20} {right:2} right" + (f"   wrong: {wrong[0]}" if wrong else ""), flush=True)


def main():
    meera = ("Meera", "Order 10482 arrived with a broken cup. I want my money back.")
    print("1. Only the message:\n" + with_nothing(*meera))
    print("\n2. With rules:\n" + with_rules(*meera))
    print("\n3. With rules, examples and a form:")
    for customer, message in (meera, ("Ben", "Great, another broken cup. Thank you so much!")):
        print(f"  {customer}: {with_a_form(customer, message)!r}")
    if "--exam" in sys.argv:
        feeling_exam()


if __name__ == "__main__":
    main()
