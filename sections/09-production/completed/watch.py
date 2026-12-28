"""Lecture 9.4: is our help desk still as good as on the first day? We look at the words, at the readers, and at the agents.

python watch.py          the numbers of your own desk
python watch.py --play   eight practice weeks. In week five, a new kind of customer comes
"""
import statistics
import sys

from database import ask_database, prepare_database
from exam import load_tickets
from light_models import fast_reader, read_topic
from tracking import cost

MOST_UNKNOWN, MOST_FOR_PEOPLE, FEWEST_RIGHT = 0.10, 0.25, 0.80  # our alarm limits


# ---------- 1. The words and the readers ----------

def summary(name, tickets):
    """One bar for the page. right needs the right topic from a person, the other numbers need nobody."""
    known = [ticket for ticket in tickets if ticket["right_topic"]]
    numbers = {
        "name": name, "tickets": len(tickets),
        "unknown": statistics.mean(ticket["unknown"] for ticket in tickets),
        "person": sum(ticket["decided"] == "a person" for ticket in tickets) / len(tickets),
        "right": sum(ticket["topic"] == ticket["right_topic"] for ticket in known) / len(known) if known else None,
        "topics": {topic: sum(ticket["topic"] == topic for ticket in tickets) for topic in sorted({ticket["topic"] for ticket in tickets})},
    }
    numbers["alarms"] = alarms_for(numbers)
    return numbers


def alarms_for(numbers):
    alarms = []
    if numbers["unknown"] > MOST_UNKNOWN:
        alarms.append(f"Data drift: {numbers['unknown']:.0%} of the words are new for the fast reader")
    if numbers["person"] > MOST_FOR_PEOPLE:
        alarms.append(f"The readers are not sure: {numbers['person']:.0%} of the tickets go to a person")
    if numbers["right"] is not None and numbers["right"] < FEWEST_RIGHT:
        alarms.append(f"Model drift: only {numbers['right']:.0%} of the topics are right")
    return alarms


def practice_weeks():
    """The 120 exam tickets of Section 6 play eight weeks with 15 tickets each. From week five on, people write in other words."""
    tickets = sorted(load_tickets("exam"), key=lambda ticket: ticket["style"] != "plain")
    plain, other = [mixed([ticket for ticket in tickets if (ticket["style"] == "plain") == wanted]) for wanted in (True, False)]
    rows = []
    for ticket in plain + other:
        topic, _, decided = read_topic(ticket["message"])
        rows.append({"topic": topic, "decided": decided, "unknown": fast_reader().unknown(ticket["message"]), "right_topic": ticket["topic"]})
    return [summary(f"Week {week + 1}", rows[week * 15:week * 15 + 15]) for week in range(8)]


def mixed(tickets):
    """The file is sorted by topic. So we deal the tickets like cards, and every week gets some of each topic."""
    return [ticket for start in range(4) for ticket in tickets[start::4]]


def our_days():
    rows = ask_database("SELECT DATE(created) AS day, topic, decided, unknown, right_topic FROM tickets ORDER BY number")
    return [summary(day, [row for row in rows if row["day"] == day]) for day in sorted({row["day"] for row in rows})][-8:]


# ---------- 2. The agents ----------

def agents():
    """Four numbers tell us if the language model still does its job."""
    runs = ask_database("SELECT * FROM runs WHERE status = 'done'")
    asked = [run for run in runs if run["answer"]]
    if not runs:
        return None
    return {
        "tickets": len(runs),
        "person": sum(run["action"] == "hand_to_person" for run in runs) / len(runs),
        "said_no": sum(run["answer"] == "no" for run in asked) / len(asked) if asked else None,
        "seconds": statistics.median(run["seconds"] for run in runs),
        "read": round(statistics.mean(run["read"] for run in runs)), "written": round(statistics.mean(run["written"] for run in runs)),
        "dollars": 1000 * statistics.mean(cost(run["read"], run["written"]) for run in runs),
    }


def watch_desk(practice=False):
    return {"periods": practice_weeks() if practice else our_days(), "agents": agents(),
            "limits": {"unknown": MOST_UNKNOWN, "person": MOST_FOR_PEOPLE, "right": FEWEST_RIGHT}}


def main():
    prepare_database()
    periods = watch_desk("--play" in sys.argv)["periods"]
    if not periods:
        print("Your desk has no tickets yet. Try: python watch.py --play")
    for one in periods:
        right = "  -" if one["right"] is None else f"{one['right']:4.0%}"
        print(f"{one['name']:11}{one['tickets']:3} tickets   new words {one['unknown']:4.0%}   to a person {one['person']:4.0%}   right {right}   "
              f"{'ALARM' if one['alarms'] else 'ok'}")
    for alarm in periods[-1]["alarms"] if periods else []:
        print("  ", alarm)


if __name__ == "__main__":
    main()
