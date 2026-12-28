"""Section 4 in the live app: the customer page, the customer map and the model lab."""
import time
from functools import lru_cache
from typing import Literal

import joblib
import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sklearn.metrics import confusion_matrix
from xgboost import DMatrix

from choose_model import MODEL_FILE, make_model
from customer_features import FEATURES, TODAY, load_orders, make_features, split, training_table
from customer_groups import describe, draw_flat, find_groups, scale
from first_models import NORMAL_CUSTOMER, spend_model

router = APIRouter()


class Facts(BaseModel):
    """The eight facts about one customer. The sliders on the page send them to us."""

    days_since_order: int = Field(ge=0, le=5000)
    orders: int = Field(ge=1, le=5000)
    recent_orders: int = Field(ge=0, le=5000)
    total_spend: float = Field(ge=0, le=10_000_000)
    average_order: float = Field(ge=0, le=10_000_000)
    products_per_order: float = Field(ge=0, le=5000)
    days_as_customer: int = Field(ge=0, le=5000)
    returns: int = Field(ge=0, le=5000)


class Experiment(BaseModel):
    """One try in the model lab."""

    name: Literal["Logistic regression", "Decision tree", "Random forest", "XGBoost", "KNN", "SVM", "Naive Bayes"]
    depth: int = Field(4, ge=1, le=20)
    neighbours: int = Field(5, ge=1, le=100)


# ---------- Loaded once, then kept in memory ----------

@lru_cache
def winner():
    return joblib.load(MODEL_FILE)


@lru_cache
def past():
    """The old customers with the known answers. The models learn from them."""
    return training_table()


@lru_cache
def today():
    """All customers as they are today, with the chance that they buy again in the next 90 days."""
    table = make_features(*load_orders(), TODAY)
    return table.assign(chance=winner().predict_proba(table[FEATURES])[:, 1])


@lru_cache
def groups_of_today(count):
    groups, _ = find_groups(scale(today()), count)
    facts = describe(today(), groups)
    names = {number: f"Group {place}" for place, number in enumerate(facts.index, 1)}
    if count == 4:  # the machine only gives numbers, the names are ours
        best, *others = facts.index
        new, quiet, sleeping = sorted(others, key=lambda number: facts["days_since_order"][number])
        names = {best: "Champions", new: "New friends", quiet: "Quiet regulars", sleeping: "Sleeping"}
    return groups, facts, names


# ---------- One customer ----------

def predict(facts):
    """The chance, the reasons and a rough forecast for one row of facts."""
    row = pd.DataFrame([facts])[FEATURES]
    chance = float(winner().predict_proba(row)[0, 1])
    pushes = winner().get_booster().predict(DMatrix(row), pred_contribs=True)[0][:-1]  # the last number is the start value
    reasons = sorted(zip(FEATURES, pushes.tolist()), key=lambda reason: -abs(reason[1]))
    forecast = None
    if facts["total_spend"] <= NORMAL_CUSTOMER:
        line, *_ = spend_model(past())
        forecast = float(line.predict(row[["total_spend"]])[0])
    return {"chance": chance, "reasons": [{"name": name, "push": push} for name, push in reasons], "forecast": forecast}


@router.get("/api/customers/worth-a-call")
def worth_a_call():
    """Good customers who are slipping away: they spent a lot, and the chance is small."""
    table = today()
    slipping = table[(table["chance"] < 0.5) & (table["orders"] >= 5)].nlargest(6, "total_spend")
    return [
        {"customer": int(number), "spend": row["total_spend"], "chance": row["chance"]}
        for number, row in slipping.iterrows()
    ]


@router.get("/api/customers/{number}")
def one_customer(number: int):
    table = today()
    if number not in table.index:
        raise HTTPException(404, f"We do not know customer {number}")
    groups, _, names = groups_of_today(4)
    facts = table.loc[number, FEATURES].to_dict()
    return {"customer": number, "facts": facts, "group": names[groups[table.index.get_loc(number)]], **predict(facts)}


@router.post("/api/predict")
def what_if(facts: Facts):
    return predict(facts.model_dump())


# ---------- The customer map ----------

@router.get("/api/map")
def customer_map(groups: Literal["2", "3", "4", "5", "6"] = "4"):
    numbers, facts, names = groups_of_today(int(groups))
    flat, kept = draw_flat(scale(today()))
    places = {number: place for place, number in enumerate(facts.index)}
    return {
        "kept": float(kept),
        "groups": [{"name": names[number], **row.to_dict()} for number, row in facts.iterrows()],
        "points": [
            [int(customer), round(float(x), 3), round(float(y), 3), places[number]]
            for customer, (x, y), number in zip(today().index, flat, numbers)
        ],
    }


# ---------- The model lab ----------

@router.post("/api/lab")
def try_model(experiment: Experiment):
    """Train a fresh model, right now, and send back its two scores."""
    x_train, x_test, y_train, y_test = split(past())
    model = make_model(experiment.name, experiment.depth, experiment.neighbours)
    start = time.perf_counter()
    model.fit(x_train, y_train)
    seconds = time.perf_counter() - start
    (true_no, false_yes), (false_no, true_yes) = confusion_matrix(y_test, model.predict(x_test)).tolist()
    return {
        "training": model.score(x_train, y_train),
        "exam": model.score(x_test, y_test),
        "always_no": float(1 - y_test.mean()),
        "learned_from": len(x_train),
        "seconds": seconds,
        "true_no": true_no, "false_yes": false_yes, "false_no": false_no, "true_yes": true_yes,
    }
