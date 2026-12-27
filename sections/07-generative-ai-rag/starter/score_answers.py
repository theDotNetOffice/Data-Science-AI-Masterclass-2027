"""Lecture 7.5: how good is our search, and can we trust the answers? We give both an exam.

python score_answers.py              the search exam, a few seconds
python score_answers.py --answers    also 20 answers of your AI model, with three different prompts. This takes some minutes
python score_answers.py --fresh      ten new questions that we did not use when we changed the prompt
python score_answers.py --ask "Can I send back a mug after 40 days?"    one question, two searches, two prompts
"""
import re
import sys

from dotenv import load_dotenv

from ai_model import ask, model_name
from better_search import WAYS, BetterSearch
from load_data import FOLDER, load_messages, save_json
from policy_search import RULES, find, make_prompt, open_search

load_dotenv()

EXAM = load_messages(FOLDER / "data" / "policy_exam.json")
ANSWERS_FILE = FOLDER / "outputs" / "policy_answers.json"
NO_POLICY = "You answer the customers of a small online gift shop. Answer in one or two short sentences, in simple English."

# The second version of our prompt: assume nothing, and look at one small example.
CAREFUL_RULES = """You answer the customers of a small online gift shop, in simple English.
Use only the pieces of our policies. Answer in one or two short sentences.
Do not assume anything that the customer did not write.
At the end, write the number of the piece that you used, for example [1].
If the pieces do not answer the question, write only: I don't know. A colleague will answer you.

Example:
[1] The office is open on weekdays. On public holidays, it is closed.
[2] Plants in the office are not for sale.
Question: Is the office open on Tuesday?
Yes, Tuesday is a weekday, so our office is open. [1]"""
PROMPTS = {"no policies": NO_POLICY, "first prompt": RULES, "careful prompt": CAREFUL_RULES}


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

def without_sources(text):
    """The [1] behind an answer is the number of a piece, and not a part of the answer."""
    return re.sub(r"\[\d+\]", "", text)


def numbers_in(text):
    return set(re.findall(r"\d+(?:\.\d+)?", without_sources(text)))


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
    answer = without_sources(answer)
    never = entry.get("never")  # for example, the answer about the mug must not begin with no
    if says_no_idea(answer) or (never and re.search(never, answer, re.IGNORECASE)):
        return False
    return all(re.search(fact, answer, re.IGNORECASE) for fact in entry["facts"])


def ask_policies(search, question, prompt="careful prompt"):
    """Returns the answer and the pieces. Without policies, the model only gets the question."""
    if prompt == "no policies":
        return ask(question, system=NO_POLICY, temperature=0), []
    pieces = search.find(question)
    return ask(make_prompt(question, pieces), system=PROMPTS[prompt], temperature=0), pieces


def answer_exam(search, entries, prompts):
    """Every answer is saved at once. If you stop the program, it goes on from there the next time."""
    saved = load_messages(ANSWERS_FILE) if ANSWERS_FILE.exists() else {}
    for prompt in prompts:
        right, invented, mistakes = 0, 0, []
        for number, entry in enumerate(entries, 1):
            question = entry["question"]
            key = f"{model_name()}, {prompt}: {question}"
            if key not in saved:
                print(f"\r  {prompt}, question {number} of {len(entries)}  ", end="", flush=True)
                saved[key] = ask_policies(search, question, prompt)[0]
                save_json(saved, ANSWERS_FILE)
            answer = saved[key]
            numbers = invented_numbers(answer, question, search.find(question))
            invented += bool(numbers)
            if is_right(answer, entry):
                right += 1
            else:
                mistakes.append(f"      {question}  ->  {one_line(answer)[:110]}")
        print(f"\r  {prompt:14} {right:2} of {len(entries)} right, {invented:2} answers with invented numbers")
        print("\n".join(mistakes))


def ask_four_times(question, search):
    """The answer depends on the pieces, on the prompt and on the model. Here we change the pieces and the prompt."""
    simple = [piece for piece, _ in find(open_search("simple"), question)]
    for name, pieces in (("simple search", simple), ("better search", search.find(question))):
        for prompt in ("first prompt", "careful prompt"):
            answer = ask(make_prompt(question, pieces), system=PROMPTS[prompt], temperature=0)
            print(f"\n  {name}, {prompt}:\n      {one_line(answer)}")


def main():
    simple, better = BetterSearch("simple"), BetterSearch("headings")
    if "--ask" in sys.argv:
        question = sys.argv[sys.argv.index("--ask") + 1]
        print("Question:", question)
        return ask_four_times(question, better)
    print("The search exam:")
    for name, search in (("simple pieces", simple), ("cut at the headings", better)):
        print(f"  {name}")
        for way in WAYS:
            first, top_three, _ = search_exam(search, way)
            print(f"    {way:12} first place {first:4.0%}   top three {top_three:4.0%}")
    if "--answers" in sys.argv:
        print("\nThe answer exam:")
        answer_exam(better, [entry for entry in EXAM if entry.get("ask_model")], PROMPTS)
    if "--fresh" in sys.argv:
        print("\nTen fresh questions:")
        answer_exam(better, [entry for entry in EXAM if entry.get("fresh")], ["first prompt", "careful prompt"])


if __name__ == "__main__":
    main()
