"""Lecture 9.4: the words of our customers have changed. Does it help to train the fast reader with some of the new tickets?"""
from exam import load_tickets, percent
from light_models import TOPICS, slow_reader
from make_sorter import make_sorter

learn = load_tickets("learn")
new = [ticket for ticket in load_tickets("exam") if ticket["style"] != "plain"]
helps, exam = new[::2], new[1::2]  # half of the new tickets help us to learn, and the other half is a fresh exam


def right(answers):
    return f"{percent([answer == ticket['topic'] for answer, ticket in zip(answers, exam)]):.0f}%"


def main():
    messages = [ticket["message"] for ticket in exam]
    print(f"A fresh exam with {len(exam)} tickets in new words:")
    for name, tickets in ((f"fast reader, {len(learn)} old tickets", learn), (f"fast reader, and {len(helps)} new tickets", learn + helps)):
        reader = make_sorter("words and pairs", 0.3).fit([ticket["message"] for ticket in tickets], [ticket["topic"] for ticket in tickets])
        print(f"  {name:32}{right(reader.predict(messages)):>5}")
    print(f"  {'transformer, no new tickets':32}{right([TOPICS[number] for number in slow_reader()(messages).argmax(axis=1)]):>5}")


if __name__ == "__main__":
    main()
