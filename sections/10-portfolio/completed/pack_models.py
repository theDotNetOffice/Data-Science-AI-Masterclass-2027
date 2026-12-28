"""Lecture 9.1: pack our trained models, so that they run without PyTorch.

It takes the models from your folder section-08, tests them again, and writes the folder models. Run it once:
    python pack_models.py                       your folder section-08 lies beside this one
    python pack_models.py C:/course/section-08  or it lies somewhere else
"""
import hashlib
import json
import logging as python_logging
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKSHOP = Path(sys.argv[1] if len(sys.argv) > 1 else HERE.parent / "section-08").resolve()
MODELS = HERE / "models"
if not (WORKSHOP / "data" / "ticket_reader.pt").exists():
    raise SystemExit(f"I do not find your trained models in {WORKSHOP / 'data'}. Where is your folder section-08?")
sys.path[0] = str(WORKSHOP)  # from here on, all imports come from the workshop, not from this folder

import warnings

import joblib
import numpy as np
import torch
from onnxruntime.quantization import QuantType, quantize_dynamic
from transformers.utils import logging

from attention import MODEL
from better_search import RERANKER, BetterSearch, second_reader
from photo_check import SIZE, load_photo_check
from policy_search import arrows
from safety import watchdog
from ticket_reader import TOPICS, load_ticket_reader
from ticket_sorter import SORTER_FILE

logging.set_verbosity_error()
warnings.filterwarnings("ignore")
python_logging.getLogger().setLevel(python_logging.ERROR)  # only show real problems


# ---------- 1. The text models: from PyTorch to ONNX ----------

class OneArrow(torch.nn.Module):
    """Reads the tokens and gives back one arrow for each text. With a decision, it gives back the chance of each topic."""

    def __init__(self, body, decision=None):
        super().__init__()
        self.body, self.decision = body, decision

    def forward(self, input_ids, attention_mask, token_type_ids):
        all_arrows = self.body(input_ids=input_ids, attention_mask=attention_mask, token_type_ids=token_type_ids).last_hidden_state
        real = attention_mask[:, :, None]
        arrow = torch.nn.functional.normalize((all_arrows * real).sum(dim=1) / real.sum(dim=1))
        return self.decision(arrow * 10).softmax(dim=1) if self.decision else arrow


class Judge(torch.nn.Module):
    """Reads a question and a text together, and gives points."""

    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, input_ids, attention_mask, token_type_ids):
        return self.model(input_ids=input_ids, attention_mask=attention_mask, token_type_ids=token_type_ids).logits[:, 0]


def save_text_model(model, name):
    """PyTorch follows one example through the network, and writes down every step. That is the ONNX file."""
    example = torch.randint(5, 900, (2, 9))  # two texts with nine tokens
    texts, tokens = torch.export.Dim("texts"), torch.export.Dim("tokens")  # later, both numbers can be different
    file = MODELS / "full" / f"{name}.onnx"
    torch.onnx.export(
        model.eval(), (example, torch.ones_like(example), torch.zeros_like(example)), file,
        input_names=["input_ids", "attention_mask", "token_type_ids"], output_names=["answer"],
        dynamic_shapes=({0: texts, 1: tokens},) * 3, external_data=False, verbose=False)
    quantize_dynamic(file, MODELS / "small" / file.name, weight_type=QuantType.QInt8)  # 8 bits for each number, not 32


# ---------- 2. The photo check ----------

class Photo(torch.nn.Module):
    """The chance of damage, and the small map that shows where the network found it."""

    def __init__(self, checker):
        super().__init__()
        self.checker = checker

    def forward(self, photo):
        middle, spread = torch.tensor([0.485, 0.456, 0.406]), torch.tensor([0.229, 0.224, 0.225])
        seen = self.checker.eyes((photo - middle.view(3, 1, 1)) / spread.view(3, 1, 1))
        weights = self.checker.decision.weight[0] - self.checker.decision.weight[1]
        return self.checker.decision(seen.mean(dim=(2, 3))).softmax(dim=1), torch.einsum("n,bnhw->bhw", weights, seen)


# ---------- 3. The small models: only words and numbers, so a text file is enough ----------

def save_json(data, name):
    (MODELS / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def save_sorter():
    """The words, how rare each word is, and how much each word speaks for each topic. That is the whole model."""
    sorter = joblib.load(SORTER_FILE)
    words, model = sorter[0], sorter[-1]
    save_json({"words": words.get_feature_names_out().tolist(), "rare": words.idf_.round(6).tolist(), "longest": words.ngram_range[1],
               "topics": model.classes_.tolist(), "weights": model.coef_.round(6).tolist(), "start": model.intercept_.round(6).tolist()}, "sorter.json")


def save_search():
    """The pieces of our rules, and the watchdog. For 46 pieces, we do not need a database. A list is enough."""
    save_json([{"text": piece.page_content, **piece.metadata} for piece in BetterSearch().pieces], "pieces.json")
    save_json({"weights": watchdog().coef_[0].round(6).tolist(), "start": round(float(watchdog().intercept_[0]), 6)}, "watchdog.json")


# ---------- 4. The card: what is in the box, and how good is it? ----------

def write_card():
    files = {}
    for file in sorted(MODELS.rglob("*")):
        if file.is_file() and file.name != "card.json":
            files[file.relative_to(MODELS).as_posix()] = {
                "megabytes": round(file.stat().st_size / 1e6, 1), "sha256": hashlib.sha256(file.read_bytes()).hexdigest()}
    card = {"version": date.today().isoformat(), "learned_from": "240 tickets, 600 parcel photos, our shop policies", "exam": {}, "files": files}
    for size in ("full", "small"):  # the light models have to show what they can do, in a fresh Python and without PyTorch
        save_json(card, "card.json")
        done = subprocess.run([sys.executable, HERE / "exam.py", size, "--json"], capture_output=True, text=True, check=True)
        card["exam"][size] = json.loads(done.stdout)
    (MODELS / "card.json").write_text(json.dumps(card, indent=2), encoding="utf-8")
    return card


def main():
    for size in ("full", "small"):
        (MODELS / size).mkdir(parents=True, exist_ok=True)
    print("Packing the models from", WORKSHOP)
    reader, judge = load_ticket_reader(), second_reader()
    save_text_model(OneArrow(reader.body, reader.decision), "reader")
    save_text_model(OneArrow(arrows().model), "arrows")
    save_text_model(Judge(judge[1]), "judge")
    torch.onnx.export(Photo(load_photo_check()).eval(), (torch.rand(1, 3, SIZE, SIZE),), MODELS / "photo.onnx",
                      input_names=["photo"], output_names=["chance", "places"], external_data=False, verbose=False)
    for name, tokenizer in (("arrows", arrows().tokenizer), ("judge", judge[0])):
        tokenizer.backend_tokenizer.save(str(MODELS / f"{name}-tokens.json"))
    save_sorter()
    save_search()
    assert TOPICS == sorted(TOPICS)  # the light reader counts on this order

    card = write_card()
    for name, facts in card["files"].items():
        print(f"  {name:22}{facts['megabytes']:7.1f} MB")
    for size, scores in card["exam"].items():
        print(f"{size:6}", ", ".join(f"{name} {score}" for name, score in scores.items()))


if __name__ == "__main__":
    main()
