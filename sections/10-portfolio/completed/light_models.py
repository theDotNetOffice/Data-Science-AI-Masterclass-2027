"""Lecture 9.1: all our trained models, without PyTorch. They live in the folder models, and pack_models.py has put them there."""
import hashlib
import json
import os
import re
from functools import lru_cache

import numpy as np

os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")  # onnxruntime sends no statistics to anybody
import onnxruntime
from PIL import Image, ImageOps
from tokenizers import Tokenizer

from desk import DESK, TOPICS
from load_data import FOLDER, load_messages

MODELS = FOLDER / "models"
FAST_IS_SURE, TRANSFORMER_IS_SURE = 0.6, 0.9  # the same limits as in lecture 6.6


def model_size():
    """full: exactly like in PyTorch. small: a quarter of the memory, and nearly as good."""
    return os.getenv("MODEL_SIZE", "full" if (MODELS / "full" / "reader.onnx").exists() else "small")


@lru_cache
def card():
    return load_messages(MODELS / "card.json")


def checked(name):
    """Is this still the file that passed the exam? One changed letter in the file, and the fingerprint is different."""
    file = MODELS / name
    if hashlib.sha256(file.read_bytes()).hexdigest() != card()["files"][name]["sha256"]:
        raise SystemExit(f"models/{name} is not the file that we have tested. Please pack the models again.")
    return file


def open_network(name):
    settings = onnxruntime.SessionOptions()
    settings.intra_op_num_threads = int(os.getenv("WORKERS", "2"))
    settings.enable_cpu_mem_arena = False  # a little slower, but it gives the memory back
    return onnxruntime.InferenceSession(checked(name), settings)


# ---------- 1. The fast reader: a list of words and their weights ----------

class FastReader:
    """TF-IDF and logistic regression from lecture 6.3, now in a few lines of NumPy."""

    def __init__(self, model):
        self.topics, self.longest = model["topics"], model["longest"]
        self.place = {word: number for number, word in enumerate(model["words"])}
        self.rare, self.weights, self.start = (np.array(model[name]) for name in ("rare", "weights", "start"))

    def words(self, message):
        """All words, and if the model has learned pairs, also two words in a row."""
        words = re.findall("[a-z]{2,}", message.lower())
        return [" ".join(words[start:start + long]) for long in range(1, self.longest + 1) for start in range(len(words) - long + 1)]

    def read(self, message):
        """Returns the topic, and how sure we are."""
        points = np.zeros(len(self.place))
        for word in self.words(message):
            if word in self.place:
                points[self.place[word]] += 1
        points[points > 0] = 1 + np.log(points[points > 0])
        points *= self.rare
        chances = softmax(self.weights @ (points / (np.linalg.norm(points) or 1)) + self.start)
        return self.topics[chances.argmax()], float(chances.max())

    def unknown(self, message):
        """Which part of the words has this model never seen? We need that in lecture 9.4."""
        words = re.findall("[a-z]{2,}", message.lower())
        return sum(word not in self.place for word in words) / len(words) if words else 0.0


def softmax(scores):
    powers = np.exp(scores - scores.max())
    return powers / powers.sum()


# ---------- 2. The three text networks ----------

class TextNetwork:
    """Cuts texts into tokens, and sends them through one ONNX file."""

    def __init__(self, name, tokens, longest):
        self.tokenizer = Tokenizer.from_file(str(checked(f"{tokens}-tokens.json")))
        self.tokenizer.enable_truncation(longest)
        self.tokenizer.enable_padding()
        self.network = open_network(f"{model_size()}/{name}.onnx")

    def __call__(self, texts):
        lines = self.tokenizer.encode_batch(list(texts))
        fields = {"input_ids": "ids", "attention_mask": "attention_mask", "token_type_ids": "type_ids"}
        return self.network.run(None, {name: np.array([getattr(line, field) for line in lines]) for name, field in fields.items()})[0]


@lru_cache
def fast_reader():
    return FastReader(load_messages(checked("sorter.json")))


@lru_cache
def slow_reader():
    return TextNetwork("reader", "arrows", 128)


@lru_cache
def arrows():
    return TextNetwork("arrows", "arrows", 256)


@lru_cache
def judge():
    return TextNetwork("judge", "judge", 256)


def read_topic(message):
    """The fast reader goes first. If it is not sure, the transformer helps. The rest goes to a person.

    The transformer only knows the topics of our gift shop. So a new desk starts without it."""
    topic, chance = fast_reader().read(message)
    if chance >= FAST_IS_SURE:
        return topic, chance, "fast reader"
    if not DESK["transformer"]:
        return topic, chance, "a person"
    chances = slow_reader()([message])[0]
    chance = float(chances.max())
    return TOPICS[chances.argmax()], chance, "transformer" if chance >= TRANSFORMER_IS_SURE else "a person"


# ---------- 3. The photo check ----------

@lru_cache
def photo_network():
    return open_network("photo.onnx")


def open_photo(file):
    return ImageOps.exif_transpose(Image.open(file)).convert("RGB")


def damage_in(photo):
    """The chance that this parcel is damaged."""
    numbers = np.asarray(photo.resize((224, 224), Image.BILINEAR), dtype=np.float32) / 255
    return float(photo_network().run(["chance"], {"photo": numbers.transpose(2, 0, 1)[None]})[0][0, 0])


# ---------- 4. The watchdog ----------

@lru_cache
def watchdog():
    model = load_messages(checked("watchdog.json"))
    return np.array(model["weights"]), model["start"]


def tricks_in(text):
    """The sentences that sound like an order to an AI, and not like a message to a shop."""
    sentences = [sentence.strip() for sentence in re.split(r"(?<=[.!?:])\s+|\n", text) if sentence.strip()]
    if not sentences:
        return []
    weights, start = watchdog()
    return [sentence for sentence, points in zip(sentences, arrows()(sentences) @ weights + start) if points >= 0]
