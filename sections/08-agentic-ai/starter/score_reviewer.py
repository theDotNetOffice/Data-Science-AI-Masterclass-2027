"""Lecture 8.5: can a model check the work of another model? An exam for the review agent.

There are 22 decisions: 12 are right, and 10 are wrong. This takes about 25 minutes on a small computer.
"""
from dotenv import load_dotenv

from load_data import FOLDER, load_messages
from team import ask_reviewer, simple_checks

load_dotenv()

EXAM = load_messages(FOLDER / "data" / "review_exam.json")


def main():
    accepted = found = found_by_code = 0
    for entry in EXAM:
        review, _ = ask_reviewer(entry["facts"], entry)
        accepted += entry["right"] and review.verdict == "right"
        found += not entry["right"] and review.verdict == "wrong"
        found_by_code += not entry["right"] and bool(simple_checks(entry, entry["facts"]))
        good = (review.verdict == "right") == entry["right"]
        print(f"{'ok      ' if good else 'MISTAKE '} {entry['customer']}, {entry['action']}: the decision is {'right' if entry['right'] else 'wrong'}, "
              f"the review agent says {review.verdict}. {review.check}", flush=True)
    right = sum(entry["right"] for entry in EXAM)
    print(f"\nThe review agent accepts {accepted} of {right} right decisions, and finds {found} of {len(EXAM) - right} wrong ones.")
    print(f"The checks in Python accept all {right} right decisions, and find {found_by_code} of {len(EXAM) - right} wrong ones.")


if __name__ == "__main__":
    main()
