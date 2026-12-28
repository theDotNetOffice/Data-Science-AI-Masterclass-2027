"""Lecture 10.2: eight small questions to every new desk. No language model is needed.

Run it in the new folder:  python -m pytest
"""
import csv
import os
import sys
import tempfile
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
os.environ |= {"LIVE_FOLDER": tempfile.mkdtemp(), "STAFF_PASSWORD": "test", "AI_PROVIDER": "none", "MESSAGES_FOR_ONE": "50", "MLFLOW_TRACKING_URI": ""}

from fastapi.testclient import TestClient

from app import app
from desk import DESK, TOPICS
from light_models import card
from policy_search import search

STAFF = {"Authorization": "Bearer test"}


@pytest.fixture(scope="session")
def desk():
    with TestClient(app) as client:
        yield client


def write(desk, message, customer="Somebody"):
    return desk.post("/api/messages", json={"customer": customer, "message": message})


def test_the_desk_is_awake(desk):
    assert desk.get("/health").json()["status"] == "ok"


def test_the_page_knows_the_name(desk):
    facts = desk.get("/api/desk").json()
    assert facts["name"] == DESK["name"] and sorted(facts["topics"]) == TOPICS
    assert "first_rule" not in str(facts)


def test_every_first_rule_exists():
    headings = [piece.metadata["heading"] for piece in search().pieces]
    assert all(facts.get("first_rule") in [None, *headings] for facts in DESK["topics"].values())


def test_every_example_gets_an_answer(desk):
    for example in DESK["examples"]:
        answer = write(desk, example["message"], example["customer"])
        assert answer.status_code == 201
        if answer.json()["rule"]:
            assert desk.get(answer.json()["rule"]["link"].split("#")[0]).status_code == 200


def test_nobody_sees_the_record_of_a_stranger(desk):
    with open(HERE / "data" / "orders.csv", encoding="utf-8", newline="") as file:
        record = next(csv.DictReader(file))
    message = f"What about {DESK['number_words'][0]} {record['order_id']}?"
    assert record["item"] in write(desk, message, record["customer"]).json()["order"]
    assert write(desk, message, "Stranger").json()["order"] is None


def test_the_staff_page_needs_the_password(desk):
    assert desk.get("/api/staff/tickets").status_code == 401
    assert desk.get("/api/staff/tickets", headers=STAFF).status_code == 200


def test_a_person_can_answer(desk):
    code = write(desk, "Hello?").json()["code"]
    number = desk.get("/api/staff/tickets", headers=STAFF).json()["tickets"][0]["number"]
    desk.post(f"/api/staff/tickets/{number}/reply", json={"text": "We call you."}, headers=STAFF)
    assert desk.get(f"/api/messages/{code}").json()["reply"] == "We call you."


def test_the_reader_has_passed_its_exam():
    assert card()["exam"]["small"]["right when sure"] >= 80
