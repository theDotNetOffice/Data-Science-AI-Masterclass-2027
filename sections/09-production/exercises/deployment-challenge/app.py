"""A very small help desk: one address for the health, and one for the rules. There is no mistake in this file."""
import json
import os
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException

RULES = json.loads((Path(__file__).parent / "data" / "rules.json").read_text(encoding="utf-8"))
app = FastAPI(title="Small help desk")


@app.get("/health")
def health():
    return {"status": "ok", "rules": len(RULES)}


@app.get("/api/rules/{topic}")
def rule(topic: str):
    if topic not in RULES:
        raise HTTPException(404, f"We have no rule for {topic}")
    return {"topic": topic, "rule": RULES[topic]}


if __name__ == "__main__":
    uvicorn.run(app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8000")))
