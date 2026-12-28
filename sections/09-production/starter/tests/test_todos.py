"""One test for every task in this starter project:  python -m pytest tests/test_todos.py"""
import os
import sys
import tempfile
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
os.environ |= {"LIVE_FOLDER": tempfile.mkdtemp(), "STAFF_PASSWORD": "test", "AI_PROVIDER": "none", "MLFLOW_TRACKING_URI": ""}

from fastapi.testclient import TestClient


def text_of(name):
    lines = (HERE / name).read_text(encoding="utf-8").splitlines()
    return "\n".join(line for line in lines if not line.strip().startswith("#"))


@pytest.fixture(scope="session")
def desk():
    from app import app
    with TestClient(app) as client:
        yield client


def test_light_models_todo_1():
    from exam import topic_exam
    assert topic_exam()["fast reader"] == 68.3, "Multiply with self.rare, and then use self.weights and self.start"


def test_app_todo_1(desk):
    code = desk.post("/api/messages", json={"customer": "Leo", "message": "Where is order #10483?"}).json()["code"]
    assert len(code) >= 12, "A code like 1, 2, 3 is easy to guess"


def test_app_todo_2(desk):
    assert desk.get("/api/staff/tickets").status_code == 401, "Without the password, nobody may come in"
    assert desk.get("/api/staff/tickets", headers={"Authorization": "Bearer test"}).status_code == 200, "But our own staff may"


def test_find_best_sorter_todo_1():
    assert "log_params({\"looks_at\"" in text_of("find_best_sorter.py").split("best = None")[1].split("best = (")[0], "mlflow.log_params({...})"
    assert "small_exams" in text_of("find_best_sorter.py").split("best = None")[1].split("print(")[0], "mlflow.log_metrics({\"small_exams\": score, ...})"


def test_tracking_todo_1():
    from tracking import PRICE_READ, PRICE_WRITTEN, cost
    assert cost(1_000_000, 0) == pytest.approx(PRICE_READ) and cost(0, 2_000_000) == pytest.approx(2 * PRICE_WRITTEN)


def test_dockerfile_todo_1_and_2():
    recipe = text_of("Dockerfile")
    assert "COPY requirements.txt" in recipe and "pip install" in recipe, "The packages are missing"
    assert recipe.index("pip install") < recipe.index("COPY . ."), "First the packages, then our files"
    assert "\nUSER desk" in recipe, "Do not work as the boss"


def test_dockerignore_todo_3():
    assert ".env" in text_of(".dockerignore").split(), "Your key and your password must stay outside"


def test_pipeline_todo_1():
    import pipeline
    with pytest.raises(pipeline.Stop):
        pipeline.compare(17.5)
    assert "before" in pipeline.compare(99.0)


def test_watch_todo_1():
    from watch import alarms_for
    assert alarms_for({"unknown": 0.01, "person": 0.0, "right": 1.0}) == [] == alarms_for({"unknown": 0.01, "person": 0.0, "right": None})
    assert len(alarms_for({"unknown": 0.3, "person": 0.4, "right": 0.5})) == 3, "One sentence for every alarm"
