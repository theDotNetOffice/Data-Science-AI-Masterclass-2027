"""Lecture 10.2: a help desk for another business. The program stays the same, and we change what it knows.

python new_desk.py businesses/college          builds the folder ../help-desk-college beside this one
python new_desk.py businesses/my-business      the same with your own files

A business needs four files: desk.json, rules/*.txt, messages.csv and records.csv. No language model is needed.
"""
import csv
import hashlib
import json
import shutil
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAYS_HERE = ("businesses", "live", "outputs", "full", ".env", ".venv", ".git", "__pycache__", ".pytest_cache", "policies", "examples", "new_desk.py",
              "find_best_sorter.py", "pack_models.py", "try_new_tickets.py", "spoiled.csv", "policy_exam.json", "agent_exam*.json")
MOST_WORDS = 120  # a longer rule is hard to find, and nobody reads it


class Stop(Exception):
    """Something is missing in the four files. Then we build nothing."""


def read_csv(file):
    with open(file, encoding="utf-8-sig", newline="") as opened:
        return list(csv.DictReader(opened))


def check(home):
    """Step 1. Do the four files fit together?"""
    desk = json.loads((home / "desk.json").read_text(encoding="utf-8"))
    messages, records = read_csv(home / "messages.csv"), read_csv(home / "records.csv")
    pieces = cut(home / "rules")
    headings = [piece["heading"] for piece in pieces]
    for topic, facts in desk["topics"].items():
        if facts.get("first_rule") and facts["first_rule"] not in headings:
            raise Stop(f"the first rule of the topic {topic} is not in the folder rules: {facts['first_rule']}")
    if {row["topic"] for row in messages} != set(desk["topics"]):
        raise Stop(f"desk.json and messages.csv have different topics: {sorted({row['topic'] for row in messages} ^ set(desk['topics']))}")
    for (group, topic), count in Counter((row["set"], row["topic"]) for row in messages).items():
        if count < {"learn": 10, "exam": 3}[group]:
            raise Stop(f"the topic {topic} has only {count} messages in the set {group}. Please write at least {'10' if group == 'learn' else '3'}")
    if {row["message"].strip().lower() for row in messages if row["set"] == "learn"} & {row["message"].strip().lower() for row in messages if row["set"] == "exam"}:
        raise Stop("a message is in the learning set and in the exam")
    if not all(row["number"].isdigit() and 5 <= len(row["number"]) <= 6 for row in records):
        raise Stop("every number in records.csv needs five or six digits")
    return desk, messages, records, pieces


def cut(folder):
    """Every rule starts with a line like  ## When you can apply  and becomes one piece for the search."""
    pieces = []
    for file in sorted(folder.glob("*.txt")):
        for part in file.read_text(encoding="utf-8-sig").split("\n## ")[1:]:
            heading, text = part.strip().split("\n", 1)
            if len(text.split()) > MOST_WORDS:
                raise Stop(f"the rule {heading} is too long. Please make two rules out of it")
            pieces.append({"text": f"{heading.strip()}\n{text.strip()}", "file": file.stem, "page": "1", "heading": heading.strip(), "number": str(len(pieces))})
    if not pieces:
        raise Stop("I do not find any rule. A rule starts with ## and a heading")
    return pieces


def copy_program(new):
    """Step 2. The program, the search models and the pages stay the same."""
    for old in ("data", "models", "web", "tests"):
        shutil.rmtree(new / old, ignore_errors=True)  # an older try. Your .env file and your tickets in the folder live stay
    shutil.copytree(HERE, new, ignore=shutil.ignore_patterns(*STAYS_HERE), dirs_exist_ok=True)
    for folder in ("data/policies", "data/examples", "outputs"):
        (new / folder).mkdir(parents=True, exist_ok=True)


def write_facts(home, new, desk, messages, records, pieces):
    """Step 3. What the desk knows about the new business."""
    (new / "desk.json").write_text(json.dumps(desk, indent=2, ensure_ascii=False), encoding="utf-8")
    for file in (home / "rules").glob("*.txt"):
        shutil.copy(file, new / "data" / "policies")
    with open(new / "data" / "tickets.csv", "w", encoding="utf-8", newline="") as opened:
        table = csv.DictWriter(opened, ["set", "message", "topic", "style"])
        table.writeheader()
        table.writerows({"set": row["set"], "message": row["message"], "topic": row["topic"], "style": "plain"} for row in messages)
    with open(new / "data" / "orders.csv", "w", encoding="utf-8", newline="") as opened:
        table = csv.DictWriter(opened, ["order_id", "customer", "item", "quantity", "price", "status", "days_ago", "country", "note"])
        table.writeheader()
        table.writerows({"order_id": row["number"], "customer": row["customer"], "item": row["what"], "quantity": 1, "price": 0, "status": row["status"]} for row in records)
    (new / "models" / "pieces.json").write_text(json.dumps(pieces, indent=2, ensure_ascii=False), encoding="utf-8")
    shutil.copy(HERE / "businesses" / "check_new_desk.py", new / "tests" / "test_desk.py")


def train(new, desk, messages):
    """Step 4. A new fast reader for the new topics. It is the pipeline of lecture 9.3, only without an old model to compare with."""
    from make_sorter import make_sorter
    groups = {name: [row for row in messages if row["set"] == name] for name in ("learn", "exam")}
    words, model = make_sorter("words and pairs", 0.03).fit([row["message"] for row in groups["learn"]], [row["topic"] for row in groups["learn"]])
    reader = {"words": words.get_feature_names_out().tolist(), "rare": words.idf_.round(6).tolist(), "longest": words.ngram_range[1],
              "topics": model.classes_.tolist(), "weights": model.coef_.round(6).tolist(), "start": model.intercept_.round(6).tolist()}
    (new / "models" / "sorter.json").write_text(json.dumps(reader), encoding="utf-8")
    write_card(new, {}, len(groups["learn"]), desk)
    done = subprocess.run([sys.executable, "exam_new_desk.py"], cwd=new, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        raise Stop("the exam did not work:\n" + done.stderr[-800:])
    scores = json.loads(done.stdout)
    write_card(new, scores, len(groups["learn"]), desk)
    return groups, scores


def write_card(new, scores, learned, desk):
    """Step 5. The card with the fingerprints, like in lecture 9.1."""
    files = {}
    for file in sorted((new / "models").rglob("*")):
        if file.is_file() and file.name != "card.json":
            data = file.read_bytes()
            files[file.relative_to(new / "models").as_posix()] = {"megabytes": round(len(data) / 1e6, 1), "sha256": hashlib.sha256(data).hexdigest()}
    card = {"version": date.today().isoformat(), "learned_from": f"{learned} messages of {desk['name']}", "exam": {"small": scores}, "files": files}
    (new / "models" / "card.json").write_text(json.dumps(card, indent=2), encoding="utf-8")


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    home = Path(sys.argv[1]).resolve()
    new = HERE.parent / f"help-desk-{home.name}"
    try:
        desk, messages, records, pieces = check(home)
        print(f"1. The files fit together: {len(desk['topics'])} topics, {len(pieces)} rules, {len(messages)} messages, {len(records)} records")
        copy_program(new)
        print("2. The program is copied, nothing in it has changed")
        write_facts(home, new, desk, messages, records, pieces)
        groups, scores = train(new, desk, messages)
        print(f"3. The new reader has learned from {len(groups['learn'])} messages")
        print(f"4. The exam with {len(groups['exam'])} other messages: {scores['fast reader']}% right, and {scores['sure']}% without help")
        print(f"5. When it is sure, {scores['right when sure']}% are right. The rest goes to a person")
    except Stop as reason:
        print("STOP:", reason)
        sys.exit(1)
    print(f"\nReady. Go to the folder {new.name}, and type:  python app.py")


if __name__ == "__main__":
    main()
