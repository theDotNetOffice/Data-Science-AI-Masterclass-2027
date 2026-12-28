"""Lecture 8.3: the same agent in LangGraph, with a memory for the conversation and a memory for the customer.

Start the delivery company first, in a second terminal:  python parcel_service.py
"""
import sqlite3
from operator import add
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_core.utils.function_calling import convert_to_openai_tool
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from agent import MOST_STEPS, RULES
from ai_model import chat
from database import ask_database, change_database
from load_data import FOLDER
from shop_tools import READ_TOOLS, prepare_shop

load_dotenv()

MEMORY_FILE = FOLDER / "data" / "agent_memory.db"
AGAIN = "You have already done exactly this. Look at the result above, and go on with the facts that you have."


class State(TypedDict):
    """The sheet of paper that goes from station to station. New messages are added at the end."""

    messages: Annotated[list, add]
    tokens: Annotated[list, add]  # how much the model has read and written, for the bill in lecture 8.7
    ticket: dict


# ---------- 1. The graph: two stations and one question ----------

def steps_now(messages):
    """Everything after the last message of the customer."""
    last = max((number for number, message in enumerate(messages) if message["role"] == "user"), default=-1)
    return messages[last + 1:]


def build_agent(tools, use_tool, rules=RULES, memory=None, thinking=False, most_steps=MOST_STEPS):
    def think(state):
        steps = steps_now(state["messages"])
        # If the model turns in a circle, or needs too many steps, we take the tools away. Then it has to write an answer.
        stop = steps and (steps[-1]["content"] == AGAIN or sum("tool_calls" in step for step in steps) >= most_steps - 1)
        answer = chat([{"role": "system", "content": rules}, *state["messages"]], None if stop else tools, think=thinking and not stop)
        if stop and not answer["content"]:
            answer["content"] = "I could not finish this. A colleague will write to you today."
        return {"messages": [answer], "tokens": [answer.pop("tokens")]}

    def act(state):
        results = []
        done = [call for step in steps_now(state["messages"][:-1]) for call in step.get("tool_calls", [])]
        for call in state["messages"][-1]["tool_calls"]:
            name, facts = call["function"]["name"], call["function"]["arguments"]
            result = AGAIN if call in done else use_tool(name, facts, state["ticket"])
            results.append({"role": "tool", "tool_name": name, "content": result})
        return {"messages": results}

    def what_next(state):
        return END  # TODO 1: go to "act" if the last message has "tool_calls", else to END

    graph = StateGraph(State)
    graph.add_node("think", think)
    graph.add_node("act", act)
    graph.add_edge(START, "think")
    graph.add_conditional_edges("think", what_next, ["act", END])
    graph.add_edge("act", "think")
    return graph.compile(checkpointer=memory)


# ---------- 2. LangChain turns our functions into tools ----------

class Toolbox:
    """Our function describe from lecture 8.2 is not needed any more. LangChain reads the functions for us."""

    def __init__(self, functions):
        self.tools = {function.__name__: tool(function) for function in functions}
        self.descriptions = [short(convert_to_openai_tool(one)["function"]) for one in self.tools.values()]

    def use(self, name, facts, ticket=None):
        if name not in self.tools:
            return f"Error: there is no tool {name}. You have {', '.join(self.tools)}."
        try:
            return self.tools[name].invoke(facts)
        except Exception as error:
            return "Error: " + " ".join(str(error).split("\n")[:3])


def short(function):
    """The model reads every word of the descriptions in every step. So we only keep what it needs."""
    fields = {name: {"type": facts["type"], "description": facts["description"]}
              for name, facts in function["parameters"]["properties"].items()}
    return {"type": "function", "function": {
        "name": function["name"], "description": function["description"],
        "parameters": {"type": "object", "properties": fields, "required": list(fields)}}}


# ---------- 3. Short-term memory: one conversation ----------

def open_memory(file=MEMORY_FILE):
    """After every station, LangGraph saves the state here. So a conversation can go on tomorrow."""
    return SqliteSaver(sqlite3.connect(file, check_same_thread=False))


# ---------- 4. Long-term memory: what we know about a customer ----------

def remember(customer, note):
    change_database("INSERT INTO customer_notes (customer, note) VALUES (?, ?)", [customer, note])


def first_message(ticket):
    """The message of the customer, and below it the last notes about this customer."""
    text = f"Customer {ticket['customer']} writes: {ticket['message']}"
    if ticket.get("photo"):
        text += "\n(The customer sent a photo.)"
    notes = []  # TODO 2: read the last three notes with ask_database: SELECT note FROM customer_notes WHERE customer = ? ORDER BY number DESC LIMIT 3
    if notes:
        text += "\nWhat we know about this customer: " + " ".join(note["note"] for note in reversed(notes))
    return {"messages": [{"role": "user", "content": text}], "ticket": ticket}


def main():
    prepare_shop()
    box = Toolbox(READ_TOOLS)
    agent = build_agent(box.descriptions, box.use, memory=open_memory())
    print(agent.get_graph().draw_mermaid())

    settings = {"configurable": {"thread_id": "lecture 8.3"}, "recursion_limit": 2 * MOST_STEPS}
    agent.checkpointer.delete_thread("lecture 8.3")  # so that you can run this file again
    leo = {"customer": "Leo", "message": "Hello, where is order #10483?"}
    print("Leo:  ", leo["message"])
    for station in agent.stream(first_message(leo), settings, stream_mode="updates"):
        for name, change in station.items():
            for message in change["messages"]:
                calls = [call["function"] for call in message.get("tool_calls", [])]
                print(f"  {name:6} {calls or message['content'][:140]!r}")

    question = "Which letter do you need from me?"
    print("\nLeo:  ", question)
    answer = agent.invoke({"messages": [{"role": "user", "content": question}]}, settings)
    print("Agent:", answer["messages"][-1]["content"])

    print("\nThe same question without the memory:")
    print("Agent:", build_agent(box.descriptions, box.use).invoke(
        first_message({"customer": "Leo", "message": question}))["messages"][-1]["content"])


if __name__ == "__main__":
    main()
