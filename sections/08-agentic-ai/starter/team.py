"""Lecture 8.5: a team of agents. Triage, research, resolution and review pass one ticket to each other.

Start the delivery company first, in a second terminal:  python parcel_service.py
"""
import re
import sys
from typing import Literal

from dotenv import load_dotenv
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from agent import MOST_STEPS
from agent_graph import State, Toolbox, build_agent, first_message
from ai_model import chat
from score_answers import numbers_in
from shop_tools import MONEY_TOOLS, READ_TOOLS, prepare_shop
from text_steps import order_number_in
from texts import team as ticket_readers

load_dotenv()

# Every topic needs other facts. So the research agent only gets the tools that fit.
TOOLS_FOR = {
    "delivery": ["find_order", "track_parcel", "search_policies"],
    "damaged": ["find_order", "check_photo", "search_policies"],
    "refund": ["find_order", "check_photo", "search_policies"],
}
REVIEW_AGENT = False  # With our small model, the checks in Python are better. With a bigger model, try True.
NEED_NUMBER = ["find_order", "track_parcel", "check_photo"]  # without an order number, the model would only invent one
OTHER_TOOLS = ["find_order", "search_policies"]

RESEARCH = """You are the research agent of a small online gift shop. You do not answer the customer.
Use the tools to collect the facts that your colleague needs: the order, the parcel or the photo, and the rule of our shop.
Use one tool at a time. Search our rules one or two times, not more. If the customer only says thank you, use no tool. When you have all the facts, write only: ready."""

RESOLUTION = """You are the resolution agent of a small online gift shop. Read the message and the facts, and decide what we do. Go step by step.
kind: exactly one of these.
- broken: an item arrived broken or damaged.
- wrong_or_missing: an item is the wrong one, or a piece is missing.
- not_wanted: the item is fine, but the customer does not want it.
- other: everything else, for example a question, a change, a repair or a thank you.
reason: one or two short sentences. Which line of the facts decides this, and what does it say?
The computer has already checked the days. For broken, look at: report damage. For wrong_or_missing, look at: report a wrong or missing item. For not_wanted, look at: send an unused item back.
pieces: how many pieces are broken, wrong or missing? One cup is 1, two candles are 2. If nothing is broken, wrong or missing, write 0.
action: exactly one of these.
- pay_back: something is broken, wrong or missing, we are in time, and the customer wants the money.
- send_new_item: something is broken, wrong or missing, we are in time, and the customer wants a new, a right or a missing piece.
- ask_customer: we need the order number, or an item is broken and there is no photo.
- hand_to_person: a repair, or something that our rules do not explain.
- answer: everything else. Also if our rules say no, or if the customer has to do something.
reply: two or three short, warm sentences to the customer, in simple English. Use only the facts. Say what our rule allows or not. Do not write an amount of money that we pay back, the computer adds it."""

REVIEW = """You are the review agent of a small online gift shop. A colleague has decided what we do with a message. Check three things, and nothing else.
1. The action: does it fit our rule? If our rule says no, then a friendly no is the right answer.
2. The pieces: is it the number of broken, wrong or missing pieces in the message?
3. The reply: is a sentence against the facts? Friendly words, shorter words and missing details are fine.
check: one or two short sentences. What does our rule say, and does the decision fit?
verdict: right, or wrong. Write wrong only if you can name the rule or the fact that it breaks.
problem: if it is wrong, what has your colleague to change? One short sentence. If it is right, leave it empty."""

# What the review agent reads about the action. It does not see the reason, so it has to find the rule itself.
ACTIONS = {
    "answer": "We only write to the customer. We pay nothing and send nothing.",
    "ask_customer": "We ask the customer for something, and wait.",
    "pay_back": "We pay the money back for {pieces} pieces.",
    "send_new_item": "We send {pieces} new pieces, free of charge.",
    "hand_to_person": "A person takes over.",
}


class Decision(BaseModel):
    """The order is important. The model writes from top to bottom, so it has to think first, and decide after that."""

    kind: Literal["broken", "wrong_or_missing", "not_wanted", "other"]
    reason: str
    pieces: int
    action: Literal["answer", "ask_customer", "pay_back", "send_new_item", "hand_to_person"]
    reply: str


class Review(BaseModel):
    """First the check, then the verdict. The other way round, the model decides first, and then it looks for a reason."""

    check: str
    verdict: Literal["right", "wrong"]
    problem: str


# "We will send you a new cup" is a promise. "When it is back, we will pay you" is not, and "we will not refund it" is not.
PROMISE = re.compile(r"\b(we|I)(\s+will|'ll|\s+have)\b.*\b(refund\w*|replace\w*|pay|paid|money back|new)\b", re.I)
CONDITION = re.compile(r"\b(if|when|once|after|as soon as|not|cannot|unable|unfortunately)\b|n't", re.I)


YOUR_PARCEL = re.compile(r"\byour (parcel|package|order)\b|\bDL-\d", re.I)
ASK_NUMBER = "Thank you for your message. Could you please send us your order number? Then we can look for your parcel."


class TeamState(State):
    """The sheet of paper has more lines now: one for every colleague."""

    triage: dict
    decision: dict
    review: dict
    tries: int


def facts_of(state):
    """The message, and all results of the tools, exactly as they came. Nobody retells them, so nothing gets lost."""
    results = [message["content"] for message in state["messages"] if message["role"] == "tool"]
    return state["messages"][0]["content"]  # TODO 1: add the facts: + "\n\nFacts:\n" + ("\n".join(results) or "none")


def simple_checks(decision, facts):
    """What normal code can check, normal code should check. It is fast, and it is always right. The answer is a problem, or nothing."""
    kind, action, reply = decision["kind"], decision["action"], decision["reply"]
    invented = numbers_in(reply) - numbers_in(facts)
    if invented:
        return f"These numbers are not in the facts: {', '.join(sorted(invented))}."
    if action in ("pay_back", "send_new_item"):
        if kind not in ("broken", "wrong_or_missing"):
            return "Nothing is broken, wrong or missing, so we do not pay back or send anything now. Tell the customer what our rule says."
        if kind == "broken" and "report damage: in time" not in facts:
            return "The computer does not say that the damage is reported in time. If our guarantee fits, choose hand_to_person. If not, the answer is a friendly no."
        if kind == "broken" and "There is a photo" not in facts:
            return "There is no photo yet. First we have to ask the customer for a photo."
        if kind == "wrong_or_missing" and "report a wrong or missing item: in time" not in facts:
            return "The computer does not say that this is reported in time. So the answer is a friendly no."
        if decision["pieces"] < 1:
            return f"The action is {action}, so pieces cannot be 0. Count the broken, wrong or missing pieces in the message."
    if action == "ask_customer" and kind == "not_wanted" and "photo" in reply.lower():
        return "Nothing is broken, so we do not need a photo. Is it in time to send an unused item back? Tell the customer what our rule says."
    if action == "answer" and any(PROMISE.search(one) and not CONDITION.search(one) for one in re.split(r"[.!?]", reply)):
        return "The reply promises something, but the action does not do it. Choose the action that does it, or do not promise it."
    if action == "ask_customer" and not re.search(r"\?|please|need|send us|tell us", reply, re.I):
        return "The action is ask_customer, but the reply asks for nothing. Choose the action that does what the customer needs, or ask."
    return ""


def ask_reviewer(facts, decision):
    """The review agent sees the facts and the decision, but not the reason of its colleague."""
    text = f"{facts}\n\nThe decision of your colleague:\nAction: {ACTIONS[decision['action']].format(**decision)}\nReply: {decision['reply']}"
    answer = chat([{"role": "system", "content": REVIEW}, {"role": "user", "content": text}], form=Review)
    return Review.model_validate_json(answer["content"]), answer["tokens"]


def build_team(tools, use_tool, memory=None):
    """tools are the descriptions of all tools, and use_tool does the work."""

    def triage(state):
        """No language model here. Our fast readers from Section 6 do this in a moment."""
        ticket = state["ticket"]
        topic, chance, _ = ticket_readers().read(ticket["message"])
        return {"triage": {"topic": topic, "chance": round(chance, 2), "order_id": order_number_in(ticket["message"])},
                "tries": 0, **first_message(ticket)}

    def research(state):
        names = TOOLS_FOR.get(state["triage"]["topic"], OTHER_TOOLS)
        if state["triage"]["order_id"] is None:
            names = [name for name in names if name not in NEED_NUMBER]
        agent = build_agent([one for one in tools if one["function"]["name"] in names], use_tool, RESEARCH, most_steps=5)
        work = agent.invoke({"messages": state["messages"], "ticket": state["ticket"]}, {"recursion_limit": 2 * MOST_STEPS})
        return {"messages": work["messages"][len(state["messages"]):], "tokens": work["tokens"]}

    def resolution(state):
        text = facts_of(state)
        if state["tries"]:
            text += (f"\n\nYour last try: action {state['decision']['action']}, {state['decision']['pieces']} pieces, reply: {state['decision']['reply']}"
                     f"\nThe review agent says: {state['review']['problem']}")
        answer = chat([{"role": "system", "content": RESOLUTION}, {"role": "user", "content": text}], form=Decision)
        decision = Decision.model_validate_json(answer["content"]).model_dump()
        return {"decision": decision, "tokens": [answer["tokens"]], "tries": state["tries"] + 1}

    def review(state):
        decision, facts = state["decision"], facts_of(state)
        if f"Order {state['triage']['order_id']} of customer" not in facts and YOUR_PARCEL.search(decision["reply"]):
            # Nobody knows which parcel this is, so every answer about it is invented. We do not ask the model again, we know the right reply.
            return {"decision": decision | {"action": "ask_customer", "reply": ASK_NUMBER}, "review": {"ok": True, "problem": ""}}
        problem = simple_checks(decision, facts)
        if problem or not REVIEW_AGENT or decision["action"] == "hand_to_person":
            return {"review": {"ok": not problem, "problem": problem}}
        result, tokens = ask_reviewer(facts, decision)
        ok = result.verdict == "right"
        return {"review": {"ok": ok, "problem": "" if ok else result.problem or result.check}, "tokens": [tokens]}

    def act(state):
        """Only here, something really happens."""
        decision, number = state["decision"], state["triage"]["order_id"]
        result = use_tool(decision["action"], {"order_id": number, "pieces": decision["pieces"]}, state["ticket"])
        return {"decision": decision | {"result": result}}

    def after_review(state):
        # TODO 2: if state["review"]["ok"] is False, go back to "resolution" while state["tries"] < 2, and after that to END
        return "act" if state["decision"]["action"] in ("pay_back", "send_new_item") else END

    graph = StateGraph(TeamState)
    for station in (triage, research, resolution, review, act):
        graph.add_node(station.__name__, station)
    graph.add_edge(START, "triage")
    graph.add_edge("triage", "research")
    graph.add_edge("research", "resolution")
    graph.add_edge("resolution", "review")
    graph.add_conditional_edges("review", after_review, ["resolution", "act", END])
    graph.add_edge("act", END)
    return graph.compile(checkpointer=memory)


def outcome(state):
    """What does the customer get? If the team is not sure, a person takes over."""
    decision, review = state["decision"], state["review"]
    if not review["ok"] or decision["action"] == "hand_to_person" or decision.get("result", "").startswith("Error"):
        return "hand_to_person", "Thank you for your message. A colleague will look at it and write to you today."
    done = decision.get("result", "").removeprefix("Done. ")
    return decision["action"], f"{decision['reply']} {done}".strip()


def show(state):
    """Print the way of one ticket through the team."""
    print("  Triage:    ", state["triage"])
    for message in state["messages"][1:]:
        for call in message.get("tool_calls", []):
            print("  Research:  ", call["function"]["name"], call["function"]["arguments"])
    print("  Resolution:", {name: state["decision"][name] for name in ("kind", "action", "pieces", "reason")})
    print("  Review:    ", "ok" if state["review"]["ok"] else state["review"]["problem"], f"({state['tries']} tries)")
    if state["decision"].get("result"):
        print("  Act:       ", state["decision"]["result"])
    print("  Reply:     ", outcome(state)[1])


EXAMPLES = {
    "leo": {"customer": "Leo", "message": "Hello, where is order #10483?"},
    "nora": {"customer": "Nora", "message": "I never used the tea pot from order 10486. Can I still send it back?"},
    "grace": {"customer": "Grace", "message": "There are only three cups in the box, but order 10498 has four. One is missing. Please send it to me."},
}


def main():
    prepare_shop(empty=True)
    box = Toolbox(READ_TOOLS + MONEY_TOOLS)
    team = build_team(box.descriptions, box.use)
    for name in sys.argv[1:] or EXAMPLES:
        ticket = EXAMPLES[name.lower()]
        print(f"\n{ticket['customer']}: {ticket['message']}")
        show(team.invoke({"ticket": ticket}))


if __name__ == "__main__":
    main()
