"""The agents at work. One ticket goes through the team, and the staff page asks for news every second. Mostly from lecture 8.6."""
import json
import time
from functools import lru_cache
from threading import Lock, Thread

from langgraph.types import Command

from agent_graph import MOST_STEPS, Toolbox, open_memory, remember
from ai_model import provider
from database import ask_database, change_database
from desk import DESK
from light_models import tricks_in
from safety import PERSON, with_safety
from shop_tools import MONEY_TOOLS, READ_TOOLS
from team import build_team, outcome
from tracking import sign, step

running = {}  # the number of the run, and what has happened so far
one_at_a_time = Lock()  # a small computer can only think about one ticket


@lru_cache
def team():
    box = Toolbox(READ_TOOLS + MONEY_TOOLS)

    def use(name, facts, ticket):
        with step(name, "TOOL") as bar:
            result = box.use(name, facts, ticket)
            if bar:
                bar.set_inputs(facts)
                bar.set_outputs(result)
            return result

    return build_team(box.descriptions, with_safety(use), open_memory())


def get_run(number):
    return ask_database("SELECT * FROM runs WHERE number = ?", [number])[0]


def change(table, number, **facts):
    names = ", ".join(f"{name} = ?" for name in facts)
    change_database(f"UPDATE {table} SET {names} WHERE number = ?", [*facts.values(), number])


def news_of(news):
    """Turn one change of the state into small events for the page."""
    if "triage" in news:
        yield {"kind": "triage", **news["triage"]}
        return
    for message in news.get("messages", []):
        for call in message.get("tool_calls", []):
            yield {"kind": "call", "name": call["function"]["name"], "facts": call["function"]["arguments"]}
        if message["role"] == "tool":
            yield {"kind": "result", "name": message["tool_name"], "text": message["content"]}
    if "decision" in news:
        decision = news["decision"]
        yield {"kind": "act", "text": decision["result"]} if "result" in decision else {**decision, "about": decision["kind"], "kind": "decision"}
    if "review" in news:
        yield {"kind": "review", **news["review"]}
    if news.get("tokens"):
        yield {"kind": "tokens", "read": sum(one[0] for one in news["tokens"]), "written": sum(one[1] for one in news["tokens"])}


def start_run(ticket):
    """Send the message through wall 1, and then to the team."""
    number = change_database("INSERT INTO runs (ticket, status) VALUES (?, 'working')", [ticket["number"]])
    change("tickets", ticket["number"], status="working")
    found = tricks_in(ticket["message"])
    if found:  # no agent ever reads this message
        running[number] = [{"kind": "stopped", "sentences": found}]
        finish(number, "hand_to_person", PERSON)
        return number
    team().checkpointer.delete_thread(f"run {number}")
    question = {"ticket": {name: ticket[name] for name in ("number", "customer", "message", "photo")}}
    running[number] = []
    Thread(target=work, args=(number, question), daemon=True).start()
    return number


def work(number, question):
    """Write down what every station does, what it costs, and how long it takes."""
    events, run = running[number], get_run(number)
    settings = {"configurable": {"thread_id": f"run {number}"}, "recursion_limit": 2 * MOST_STEPS}
    waiting = None
    try:
        with one_at_a_time, step("help desk team", "AGENT") as bar:
            begin = time.time()
            sign(run["ticket"], run=number)
            for inside, stations in team().stream(question, settings, stream_mode="updates", subgraphs=True):
                if "__interrupt__" in stations:
                    waiting = stations["__interrupt__"][0].value
                    continue
                for name, news in stations.items():
                    if news and name != "research":  # we have already seen the steps of the research agent from inside
                        events += [event | {"station": "research" if inside else name} for event in news_of(news)]
            state = team().get_state(settings).values
            seconds = run["seconds"] + time.time() - begin
            if bar:
                bar.set_inputs(question if isinstance(question, dict) else {"a person says": question.resume})
                bar.set_outputs(waiting or outcome(state))
        change("runs", number, seconds=round(seconds, 1), **bill(events))
        if waiting:
            events.append({"kind": "waiting", **waiting})
            change("runs", number, status="waiting", wish=json.dumps(waiting), events=json.dumps(events))
            change("tickets", run["ticket"], status="waiting")
            return
        finish(number, *outcome(state))
    except Exception as error:
        print("Agent error:", repr(error))
        events.append({"kind": "problem", "text": "The agents stopped. Does the language model answer?"})
        change("runs", number, status="stopped", events=json.dumps(events))
        change("tickets", run["ticket"], status="person")


def bill(events):
    tokens = [event for event in events if event["kind"] == "tokens"]
    return {"read": sum(event["read"] for event in tokens), "written": sum(event["written"] for event in tokens)}


def finish(number, action, reply):
    """An answer goes to the customer. If the team is not sure, the ticket goes to a person."""
    run, events = get_run(number), running[number]
    events.append({"kind": "reply", "action": action, "text": reply})
    change("runs", number, status="done", action=action, events=json.dumps(events))
    if action == "hand_to_person":
        change("tickets", run["ticket"], status="person")
        return
    change("tickets", run["ticket"], status="answered", reply=reply)
    ticket = ask_database("SELECT * FROM tickets WHERE number = ?", [run["ticket"]])[0]
    done = [event["text"] for event in events if event["kind"] == "act" and event["text"].startswith("Done.")]
    about = f"order {ticket['order_id']}" if ticket["order_id"] else "no order number"
    remember(ticket["customer"], f"Ticket {ticket['number']}, {about}, topic {ticket['topic']}. {' '.join(done) or 'We answered.'}")


def decide(number, answer):
    """A person says yes or no, and the team goes on from exactly this place."""
    running.setdefault(number, json.loads(get_run(number)["events"])).append({"kind": "person", "answer": answer})
    change("runs", number, status="working", answer=answer)
    Thread(target=work, args=(number, Command(resume=answer)), daemon=True).start()


def last_run(ticket):
    """The newest run of a ticket with all its events, or None."""
    rows = ask_database("SELECT * FROM runs WHERE ticket = ? ORDER BY number DESC LIMIT 1", [ticket])
    if not rows:
        return None
    run = rows[0]
    run["events"] = running.get(run["number"]) or json.loads(run["events"])
    run["wish"] = run["wish"] and json.loads(run["wish"])
    return run


def tidy_up():
    """If the app was closed in the middle of a ticket, a person takes over."""
    change_database("UPDATE tickets SET status = 'person' WHERE status = 'working'")
    change_database("UPDATE runs SET status = 'stopped' WHERE status = 'working'")


def can_think():
    """A new desk starts without its team, because these agents only know the rules and the tools of our gift shop."""
    return provider() != "none" and DESK["team"]
