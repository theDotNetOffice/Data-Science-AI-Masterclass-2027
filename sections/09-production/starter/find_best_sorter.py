"""Lecture 9.2: fifteen experiments with our fast ticket reader, and MLflow writes everything down.

Start MLflow first, in a second terminal:  python start_mlflow.py
Then run this file, and open http://localhost:5000
"""
import os

os.environ |= {"MLFLOW_DISABLE_TELEMETRY": "true", "MLFLOW_SUPPRESS_PRINTING_URL_TO_STDOUT": "true"}
import mlflow
from mlflow.models import infer_signature
from sklearn.model_selection import StratifiedKFold, cross_val_score

from exam import load_tickets, percent
from make_sorter import ALPHAS, LOOKS_AT, make_sorter

ADDRESS = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
NAME = "ticket-sorter"


def five_small_exams(sorter, messages, topics):
    """Cross-validation, only with the learning tickets. The real exam stays in the drawer."""
    parts = StratifiedKFold(5, shuffle=True, random_state=42)
    return round(100 * cross_val_score(sorter, messages, topics, cv=parts).mean(), 1)


def main():
    mlflow.set_tracking_uri(ADDRESS)
    mlflow.set_experiment("Ticket sorter")
    tickets = load_tickets("learn")
    messages, topics = [ticket["message"] for ticket in tickets], [ticket["topic"] for ticket in tickets]

    best = None
    for looks_at in LOOKS_AT:
        for alpha in ALPHAS:
            with mlflow.start_run(run_name=f"{looks_at}, {alpha}"):
                sorter = make_sorter(looks_at, alpha)
                score = five_small_exams(sorter, messages, topics)
                size = len(sorter.fit(messages, topics)[0].vocabulary_)
                # TODO 1: write down the recipe with mlflow.log_params: looks_at, alpha and tickets
                # TODO 1: write down the result with mlflow.log_metrics: small_exams and size
            print(f"  {looks_at:16} alpha {alpha:<5} small exams {score:.1f}%   {size:5} words or pieces")
            if best is None or (score, -size) > best[0]:
                best = (score, -size), looks_at, alpha

    _, looks_at, alpha = best
    print(f"\nThe winner: {looks_at}, alpha {alpha}")
    exam = load_tickets("exam")
    with mlflow.start_run(run_name="the winner"):
        winner = make_sorter(looks_at, alpha).fit(messages, topics)
        answers = winner.predict([ticket["message"] for ticket in exam])
        score = percent([answer == ticket["topic"] for answer, ticket in zip(answers, exam)])
        mlflow.log_params({"looks_at": looks_at, "alpha": alpha, "tickets": len(messages)})
        mlflow.log_metric("exam", score)
        saved = mlflow.sklearn.log_model(winner, name="model", registered_model_name=NAME, signature=infer_signature(messages[:2], list(answers[:2])))
    mlflow.MlflowClient().set_registered_model_alias(NAME, "champion", saved.registered_model_version)
    print(f"The real exam, only once: {score:.1f}%. MLflow keeps it as {NAME}, version {saved.registered_model_version}, with the sign champion.")


if __name__ == "__main__":
    main()
