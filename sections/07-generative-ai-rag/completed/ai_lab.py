"""Section 7 in the live app, part 1: the AI lab. Watch the next word, and compare four kinds of prompts."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from next_word import SAVED, next_words
from reply_writer import with_a_form, with_nothing, with_rules
from text_steps import hide_private

router = APIRouter()


class Start(BaseModel):
    text: str = Field(min_length=1, max_length=400)


class Order(BaseModel):
    customer: str = Field(min_length=1, max_length=60)
    message: str = Field(min_length=1, max_length=1000)
    way: Literal["nothing", "rules", "form"]


def model_problem(error):
    print("AI model error:", error)
    return HTTPException(503, "The AI model did not answer. Is Ollama running, and is your .env file right?")


@router.post("/api/ai/next")
def next_word(start: Start):
    """The page changes the temperature itself, it only needs the list."""
    try:
        return {"words": next_words(start.text), "saved": start.text in SAVED}
    except RuntimeError as error:
        raise HTTPException(400, str(error))
    except Exception as error:
        raise model_problem(error)


@router.post("/api/ai/reply")
def reply(order: Order):
    message = hide_private(order.message)
    try:
        if order.way == "form":
            return {"form": with_a_form(order.customer, message).model_dump()}
        write = with_rules if order.way == "rules" else with_nothing
        return {"text": write(order.customer, message)}
    except Exception as error:
        raise model_problem(error)
