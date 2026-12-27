"""Lecture 7.5: how good is our search, and can we trust the answers? We give both an exam.

python score_answers.py              the search exam, a few seconds
python score_answers.py --answers    also the answers of your AI model, this takes some minutes
"""
import re
import sys

from dotenv import load_dotenv

from ai_model import ask
from better_search import WAYS, BetterSearch
from load_data import FOLDER, load_messages, save_json
from policy_search import RULES, make_prompt

load_dotenv()

EXAM = load_messages(FOLDER / "data" / "policy_exam.json")
ANSWERS_FILE = FOLDER / "outputs" / "policy_answers.json"
NO_POLICY = "You answer the customers of a small online gift shop. Answer in one or two short sentences, in simple English."


# ---------- 1. The search: does it find the right piece? ----------

def one_line(text):
    return " ".join(text.split())


def place_of(entry, search, way):
    """On which place is the piece with the right rule? 0 means that it is not in the list."""
    for place, number in enumerate(search.ranking(entry["question"], way), 1):
        if entry["proof"] in one_line(search.pieces[number].page_content):
            return place
    return 0


def search_exam(search, way):
    places = [place_of(entry, search, way) for entry in EXAM if entry["proof"]]
    first = sum(place == 1 for place in places) / len(places)
    top_three = sum(1 <= place <= 3 for place in places) / len(places)
    return first, top_three, places


# ---------- 2. The answers: are they right, and did the model invent something? ----------

def numbers_in(text):
    return set(re.findall(r"\d+(?:\.\d+)?", re.sub(r"\[\d+\]", "", text)))


def invented_numbers(answer, question, pieces):
    """Every number in the answer has to be in our policies or in the question. If not, the model made it up."""
    known = numbers_in(question + " " + " ".join(piece.page_content for piece in pieces))
    return []  # TODO 1: which numbers are in the answer, but not in known? sorted(numbers_in(answer) - known)


def says_no_idea(answer):
    return any(words in answer.lower().replace("’", "'") for words in ("don't know", "do not know"))


def is_right(answer, entry):
    """For a question without a rule, the only right answer is: I don't know."""
    if not entry["proof"]:
        return says_no_idea(answer)
    return not says_no_idea(answer) and all(re.search(fact, answer, re.IGNORECASE) for fact in entry["facts"])


def ask_policies(search, question, count=3):
    pieces = search.find(question, count)
    return ask(make_prompt(question, pieces), system=RULES, temperature=0), pieces


def answer_exam(search):
    """Every answer is saved at once. If you stop the program, it goes on from there the next time."""
    entries = [entry for entry in EXAM if entry.get("ask_model")]
    saved = load_messages(ANSWERS_FILE) if ANSWERS_FILE.exists() else {}
    for number, entry in enumerate(entries, 1):
        question = entry["question"]
        if question not in saved:
            print(f"\r  question {number} of {len(entries)}", end="", flush=True)
            saved[question] = {"without": ask(question, system=NO_POLICY, temperature=0),
                               "with": ask_policies(search, question)[0]}
            save_json(saved, ANSWERS_FILE)
    print()
    for way in ("without", "with"):
        answers = [(entry, saved[entry["question"]][way]) for entry in entries]
        right = sum(is_right(answer, entry) for entry, answer in answers)
        invented = [invented_numbers(answer, entry["question"], search.find(entry["question"])) for entry, answer in answers]
        print(f"  {way:8} our policies: {right:2} of {len(entries)} right, {sum(map(bool, invented)):2} answers with invented numbers")
        for (entry, answer), numbers in zip(answers, invented):
            if not is_right(answer, entry) or numbers:
                print(f"      {entry['question']}  ->  {one_line(answer)[:110]}  {numbers or ''}")


def main():
    print("The search exam:")
    simple, better = BetterSearch("simple"), BetterSearch("headings")
    for name, search in (("simple pieces", simple), ("cut at the headings", better)):
        print(f"  {name}")
        for way in WAYS:
            first, top_three, _ = search_exam(search, way)
            print(f"    {way:12} first place {first:4.0%}   top three {top_three:4.0%}")
    if "--answers" in sys.argv:
        print("\nThe answer exam:")
        answer_exam(better)


if __name__ == "__main__":
    main()
