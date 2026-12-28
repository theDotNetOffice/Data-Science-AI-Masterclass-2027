"""Section 8 in the live app: watch the agents at work, ask a person about money, try the tools, and see the exam."""
import json
import time
from functools import lru_cache
from threading import Lock, Thread
from typing import Literal

from fastapi import APIRouter, HTTPException
from langgraph.types import Command
from pydantic import BaseModel, Field

import parcel_service
from agent import MOST_STEPS, RULES
from agent_graph import build_agent, first_message, open_memory, remember
from database import ask_database, change_database
from load_data import FOLDER, load_messages
from safety import PERSON, tricks_in, with_safety
from score_agents import EXAM, MONEY_RULES, RESULTS
from shop_tools import prepare_shop
from team import build_team, outcome
from text_steps import hide_private
from tool_client import ToolClient
from tool_server import server

router = APIRouter()
SAVED_RESULTS = FOLDER / "data" / "agent_exam_results.json"  # from our own computer, if you have not run the exam yet


class Job(BaseModel):
    ticket: int
    way: Literal["one agent", "team"] = "team"
    walls: bool = True


class Words(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class Answer(BaseModel):
    answer: Literal["yes", "no"]


class Call(BaseModel):
    name: str = Field(max_length=60)
    facts: dict


# ---------- Loaded once, then kept in memory ----------

@lru_cache
def tools():
    """The MCP server lives in the same program here, so we give the client the server itself, and not an address."""
    return ToolClient(server)


@lru_cache
def memory():
    return open_memory()


@lru_cache
def graph_for(way, walls):
    use = with_safety(tools().use) if walls else tools().use
    if way == "team":
        return build_team(tools().descriptions, use, memory())
    return build_agent(tools().descriptions, use, RULES + MONEY_RULES, memory())


def prepare_agents():
    prepare_shop()
    change_database("""CREATE TABLE IF NOT EXISTS agent_runs (number INTEGER PRIMARY KEY, ticket INTEGER, way TEXT, walls INTEGER,
        status TEXT, wish TEXT, reply TEXT, events TEXT)""")
    change_database("UPDATE agent_runs SET status = 'stopped' WHERE status = 'working'")  # the app was closed in the middle
    tools()
    switch_company(True)


# ---------- One run: it works in its own thread, and the page asks for news every second ----------

running = {}  # the number of the run, and what has happened so far
one_at_a_time = Lock()  # there is only one language model on this computer


def get_run(number):
    rows = ask_database("SELECT * FROM agent_runs WHERE number = ?", [number])
    if not rows:
        raise HTTPException(404, "This run does not exist")
    return rows[0]


def save_run(number, **facts):
    names = ", ".join(f"{name} = ?" for name in facts)
    change_database(f"UPDATE agent_runs SET {names} WHERE number = ?", [*facts.values(), number])


def news_of(change):
    """Turn one change of the state into small events for the page."""
    if "triage" in change:
        yield {"kind": "triage", **change["triage"]}
        return
    for message in change.get("messages", []):
        for call in message.get("tool_calls", []):
            yield {"kind": "call", "name": call["function"]["name"], "facts": call["function"]["arguments"]}
        if message["role"] == "tool":
            yield {"kind": "result", "name": message["tool_name"], "text": message["content"]}
        elif message["role"] == "assistant" and message["content"] and not message.get("tool_calls"):
            yield {"kind": "text", "text": message["content"]}
    if "decision" in change:
        decision = change["decision"]
        yield {"kind": "act", "text": decision["result"]} if "result" in decision else {**decision, "about": decision["kind"], "kind": "decision"}
    if "review" in change:
        yield {"kind": "review", **change["review"]}
    if change.get("tokens"):
        yield {"kind": "tokens", "read": sum(one[0] for one in change["tokens"]), "written": sum(one[1] for one in change["tokens"])}


def work(number, question):
    """Send the question into the graph, and write down what every station does."""
    events, run = running[number], get_run(number)
    graph = graph_for(run["way"], bool(run["walls"]))
    settings = {"configurable": {"thread_id": f"run {number}"}, "recursion_limit": 2 * MOST_STEPS}
    begin, waiting = time.time(), None
    try:
        with one_at_a_time:
            for inside, stations in graph.stream(question, settings, stream_mode="updates", subgraphs=True):
                if "__interrupt__" in stations:
                    waiting = stations["__interrupt__"][0].value
                    continue
                for name, change in stations.items():
                    if change and name != "research":  # we have already seen the steps of the research agent from inside
                        events += [event | {"station": "research" if inside else name} for event in news_of(change)]
        state = graph.get_state(settings).values
        events.append({"kind": "time", "seconds": round(time.time() - begin, 1)})
        if waiting:
            events.append({"kind": "waiting", **waiting})
            save_run(number, status="waiting", wish=json.dumps(waiting), events=json.dumps(events))
            return
        action, reply = outcome(state) if run["way"] == "team" else ("answer", state["messages"][-1]["content"])
        finish(number, action, reply)
    except Exception as error:
        print("Agent error:", repr(error))
        events.append({"kind": "problem", "text": "The agent stopped. Does Ollama answer, and is your .env file right?"})
        save_run(number, status="stopped", events=json.dumps(events))


def finish(number, action, reply):
    """The reply becomes the draft of the ticket, and one true sentence goes into the long-term memory."""
    run, events = get_run(number), running[number]
    events.append({"kind": "reply", "action": action, "text": reply})
    save_run(number, status="done", reply=reply, events=json.dumps(events))
    ticket = ask_database("SELECT * FROM tickets WHERE number = ?", [run["ticket"]])[0]
    change_database("UPDATE tickets SET draft = ?, sources = NULL, warning = NULL WHERE number = ?", [reply, ticket["number"]])
    done = [event["text"] for event in events if event["kind"] in ("act", "result") and event["text"].startswith("Done.")]
    about = f"order {ticket['order_id']}" if ticket["order_id"] else "no order number"
    remember(ticket["customer"], f"Ticket {ticket['number']}, {about}, topic {ticket['topic']}. {' '.join(done) or 'We answered.'}")


def begin_work(number, question):
    running.setdefault(number, json.loads(get_run(number)["events"] or "[]"))
    save_run(number, status="working")
    Thread(target=work, args=(number, question), daemon=True).start()
    return {"number": number}


@router.post("/api/agents/runs")
def start_run(job: Job):
    tickets = ask_database("SELECT * FROM tickets WHERE number = ?", [job.ticket])
    if not tickets:
        raise HTTPException(404, "This ticket does not exist")
    ticket = {name: tickets[0][name] for name in ("number", "customer", "message", "photo")}
    number = change_database("INSERT INTO agent_runs (ticket, way, walls, status) VALUES (?, ?, ?, 'working')",
                             [job.ticket, job.way, job.walls])
    found = tricks_in(ticket["message"]) if job.walls else []
    if found:  # wall 1: no agent ever reads this message
        running[number] = [{"kind": "stopped", "sentences": found}]
        finish(number, "hand_to_person", PERSON)
        return {"number": number}
    memory().delete_thread(f"run {number}")  # an old database can leave a conversation with the same number
    return begin_work(number, {"ticket": ticket} if job.way == "team" else first_message(ticket))


@router.get("/api/agents/runs/{number}")
def look_at_run(number: int):
    run = get_run(number)
    return {"status": run["status"], "way": run["way"], "events": running.get(number) or json.loads(run["events"] or "[]")}


@router.post("/api/agents/runs/{number}/message")
def write_again(number: int, words: Words):
    """The customer answers. The agent still knows the whole conversation, because the state was saved."""
    run = get_run(number)
    if run["way"] != "one agent" or run["status"] != "done":
        raise HTTPException(400, "You can only go on with one agent, and only when it has answered")
    text = hide_private(words.text)
    running.setdefault(number, json.loads(run["events"] or "[]")).append({"kind": "customer", "text": text})
    return begin_work(number, {"messages": [{"role": "user", "content": text}]})


# ---------- The person decides ----------

@router.get("/api/approvals")
def approvals():
    rows = ask_database("""SELECT agent_runs.number, agent_runs.wish, agent_runs.events, tickets.customer, tickets.message, tickets.photo,
        orders.item, orders.price, orders.quantity FROM agent_runs JOIN tickets ON tickets.number = agent_runs.ticket
        LEFT JOIN orders ON orders.order_id = tickets.order_id WHERE agent_runs.status = 'waiting' ORDER BY agent_runs.number DESC""")
    for row in rows:
        row["wish"], events = json.loads(row["wish"]), json.loads(row.pop("events"))
        row["amount"] = row["wish"]["pieces"] * row["price"] if row["wish"]["action"] == "pay_back" else 0
        row["reason"] = next((event["reason"] for event in reversed(events) if event["kind"] == "decision"), "")
        row["facts"] = [event["text"] for event in events if event["kind"] == "result"]
    payouts = ask_database("SELECT payouts.*, orders.customer, orders.item FROM payouts JOIN orders ON orders.order_id = payouts.order_id ORDER BY number DESC LIMIT 8")
    return {"waiting": rows, "payouts": payouts}


@router.post("/api/approvals/{number}")
def approve(number: int, choice: Answer):
    if get_run(number)["status"] != "waiting":
        raise HTTPException(400, "Nobody is waiting for this answer any more")
    running.setdefault(number, json.loads(get_run(number)["events"])).append({"kind": "person", "answer": choice.answer})
    return begin_work(number, Command(resume=choice.answer))


# ---------- The tools, the memory, the delivery company and the exam ----------

company = {}


@router.get("/api/agents/tools")
def list_tools():
    return {"tools": [one["function"] for one in tools().descriptions], "company": bool(company)}


@router.post("/api/agents/tools")
def try_tool(call: Call):
    """The same way that an agent takes: a small message to the MCP server."""
    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": call.name, "arguments": call.facts}}
    if call.name in ("pay_back", "send_new_item"):
        raise HTTPException(400, "On this page, you can only try the tools that read")
    return {"message": message, "result": tools().use(call.name, call.facts)}


@router.post("/api/agents/company/{is_open}")
def switch_company(is_open: bool):
    """Open or close the delivery company, to see what the agent does if a tool fails."""
    if is_open and not company:
        try:
            company["service"] = parcel_service.open_company()
            Thread(target=company["service"].serve_forever, daemon=True).start()
        except OSError:
            print("The delivery company is already open in another terminal")
    elif not is_open and company:
        service = company.pop("service")
        service.shutdown()
        service.server_close()
    return {"company": bool(company)}


@router.get("/api/agents/notes")
def notes():
    return ask_database("SELECT * FROM customer_notes ORDER BY number DESC")


@router.delete("/api/agents/notes/{number}")
def forget(number: int):
    change_database("DELETE FROM customer_notes WHERE number = ?", [number])
    return notes()


@router.get("/api/agents/exam")
def exam():
    file = RESULTS if RESULTS.exists() else SAVED_RESULTS
    results = load_messages(file) if file.exists() else {}
    return {"messages": [{"customer": entry["customer"], "message": entry["message"]} for entry in EXAM], "results": results}
