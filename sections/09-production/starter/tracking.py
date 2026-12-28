"""Lecture 9.2: MLflow writes down what our agents do. Without the line MLFLOW_TRACKING_URI in your .env file, nothing happens here.

Start MLflow in its own terminal:  python start_mlflow.py
"""
import os
from contextlib import contextmanager
from functools import wraps

from dotenv import load_dotenv
from langgraph.errors import GraphInterrupt

load_dotenv()
ON = bool(os.getenv("MLFLOW_TRACKING_URI"))
# Dollars for one million tokens, read and written: a small model on the internet, autumn 2026. Look up your own model.
PRICE_READ, PRICE_WRITTEN = float(os.getenv("PRICE_READ", "0.30")), float(os.getenv("PRICE_WRITTEN", "2.50"))

if ON:
    os.environ["MLFLOW_DISABLE_TELEMETRY"] = "true"
    import mlflow
    mlflow.set_experiment("Help desk agents")


def cost(read, written):
    """What these tokens would cost, in dollars."""
    return 0.0  # TODO 1: tokens times price, for both kinds of tokens. The prices are for one million


@contextmanager
def step(name, kind="CHAIN"):
    """Everything inside of this with-block becomes one bar in MLflow. A bar can have smaller bars inside."""
    if not ON:
        yield None
        return
    pause = None
    with mlflow.start_span(name, span_type=kind) as bar:
        try:
            yield bar
        except GraphInterrupt as stop:  # the team waits for a person. That is no mistake, so the bar stays green
            pause = stop
    if pause:
        raise pause


def tracked(kind, name=None):
    """The same for a whole function:  @tracked("TOOL")"""
    def around(function):
        @wraps(function)
        def with_tracking(*facts, **more):
            with step(name or function.__name__, kind) as bar:
                answer = function(*facts, **more)
                if bar:
                    bar.set_inputs({"facts": facts, **more})
                    bar.set_outputs(answer)
                    if kind == "CHAT_MODEL":
                        write_bill(bar, *answer["tokens"])
                return answer
        return with_tracking
    return around


def write_bill(bar, read, written):
    """With these two signs, MLflow adds up the tokens and the dollars of the whole ticket."""
    bar.set_attribute("mlflow.chat.tokenUsage", {"input_tokens": read, "output_tokens": written, "total_tokens": read + written})
    bar.set_attribute("mlflow.llm.cost", {"input_cost": cost(read, 0), "output_cost": cost(0, written), "total_cost": cost(read, written)})


def sign(ticket, **signs):
    """Little signs on the whole trace, so that we can search for them later. All runs of one ticket belong together."""
    if ON:
        mlflow.update_current_trace(tags={name: str(value) for name, value in signs.items()}, metadata={"mlflow.trace.session": f"ticket {ticket}"})
