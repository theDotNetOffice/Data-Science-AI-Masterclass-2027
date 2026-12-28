"""Lecture 8.2: an agent from scratch. A model, some tools, and a loop around them.

Start the delivery company first, in a second terminal:  python parcel_service.py
With a name, it only answers this customer:  python agent.py leo
"""
import json
import sys
from typing import get_type_hints

from dotenv import load_dotenv

from ai_model import chat
from shop_tools import find_order, prepare_shop, search_policies, track_parcel

load_dotenv()

RULES = """You are the help desk agent of a small online gift shop.
Use the tools to find the facts. Never guess a fact about an order, a parcel or a rule.
Use one tool at a time, and read the result before you go on. If the customer only says thank you, use no tool.
If you need an order number and the customer did not write it, ask for it. Never invent one.
When you know enough, answer the customer in two or three short, warm sentences in simple English."""
MOST_STEPS = 8


# ---------- 1. Tell the model which tools it has ----------

def describe(function):
    """The model never sees our code. It only sees this description: the name, one sentence, and the fields."""
    kinds = {int: "integer", str: "string"}
    fields = {}
    for name, hint in get_type_hints(function, include_extras=True).items():
        if name != "return":
            fields[name] = {"type": kinds[hint.__origin__], "description": hint.__metadata__[0].description}
    return {"type": "function", "function": {
        "name": function.__name__,
        "description": "",  # TODO 1: the model chooses a tool by its description. Give it function.__doc__
        "parameters": {"type": "object", "properties": fields, "required": list(fields)},
    }}


# ---------- 2. Do what the model asks for ----------

def use_tool(functions, name, facts):
    """Whatever goes wrong, the model gets a text. Then it can try something else."""
    tools = {function.__name__: function for function in functions}
    if name not in tools:
        return f"Error: there is no tool {name}. You have {', '.join(tools)}."
    # TODO 2: call the tool with tools[name](**facts). If there is an exception, give back f"Error: {error}"
    return "Error: this tool is not connected yet"


# ---------- 3. The loop ----------

def run_agent(message, functions, rules=RULES):
    """Think, act, look at the result, and think again, until the model has an answer."""
    tools = [describe(function) for function in functions]
    messages = [{"role": "system", "content": rules}, {"role": "user", "content": message}]
    for step in range(1, MOST_STEPS + 1):
        answer = chat(messages, tools)
        messages.append(answer)
        if not answer.get("tool_calls"):
            return answer["content"]
        for call in answer["tool_calls"]:
            name, facts = call["function"]["name"], call["function"]["arguments"]
            result = use_tool(functions, name, facts)
            # TODO 3: the model has to see the result: messages.append({"role": "tool", "tool_name": name, "content": result})
            print(f"  step {step}: {name} {facts}\n          -> {result[:150]!r}")
    return "I could not finish this. A colleague will write to you today."


MESSAGES = {"leo": "Hello, where is order #10483?", "ben": "My parcel has not arrived. Where is it?", "jo": "Can you find order 99999 for me?"}


def main():
    prepare_shop()
    names = [name for name in sys.argv[1:] if name in MESSAGES]
    if not names:
        print("What the model sees:")
        print(json.dumps(describe(find_order), indent=2))
    for name in names or MESSAGES:
        customer, message = name.capitalize(), MESSAGES[name]
        print(f"\n{customer} writes: {message}")
        print("Answer:", run_agent(f"Customer {customer} writes: {message}", [find_order, track_parcel, search_policies]))


if __name__ == "__main__":
    main()
