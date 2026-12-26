"""Lecture 6.5: attention, first by hand with three words, then inside a real transformer."""
import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer
from transformers.utils import logging

MODEL = "sentence-transformers/all-MiniLM-L6-v2"  # a small BERT with 6 layers, about 90 MB
logging.disable_progress_bar()


# ---------- By hand ----------

def softmax(scores):
    """Turn any numbers into parts of 100%."""
    powers = np.exp(scores - scores.max(axis=-1, keepdims=True))
    return powers / powers.sum(axis=-1, keepdims=True)


def attention(queries, keys, values):
    """Every word asks a question, compares it with the label of every word, and mixes the answers."""
    # TODO 1: compare every question with every label: queries @ keys.T, divided by the square root of keys.shape[1]
    scores = np.zeros((len(queries), len(keys)))
    weights = softmax(scores)
    return weights, weights @ values


def by_hand():
    words = ["cup", "broken", "it"]
    # Two made-up numbers for each word:  (is it a thing?, is it a state?)
    keys = np.array([[3, 0], [0, 3], [1, 0]])          # the label:    what am I?
    queries = np.array([[0, 1], [1, 0], [2, 0]])       # the question: what do I look for?
    values = np.array([[1, 0], [0, 1], [0, 0]])        # the content:  what do I give away?
    weights, mixed = attention(queries, keys, values)
    print("        " + "".join(f"{word:>8}" for word in words))
    for word, row, new in zip(words, weights, mixed):
        print(f"{word:>8}" + "".join(f"{part:8.0%}" for part in row) + f"   new meaning {new.round(2)}")


# ---------- Inside a real transformer ----------

class Transformer:
    """MiniLM reads a sentence, and we can look at everything that it does."""

    def __init__(self):
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL)
        self.model = AutoModel.from_pretrained(MODEL, attn_implementation="eager").eval()

    def read(self, text):
        """Returns the tokens, one arrow for each token, and the attention: layer, head, from, to."""
        inputs = self.tokenizer(text, return_tensors="pt", truncation=True, max_length=48)
        with torch.no_grad():
            result = self.model(**inputs, output_attentions=True)
        tokens = self.tokenizer.convert_ids_to_tokens(inputs["input_ids"][0].tolist())
        return tokens, result.last_hidden_state[0].numpy(), torch.stack(result.attentions)[:, 0].numpy()

    def arrow(self, text, word):
        tokens, arrows, _ = self.read(text)
        arrow = arrows[tokens.index(word)]
        return arrow / np.linalg.norm(arrow)


def main():
    print("Attention by hand:")
    by_hand()

    transformer = Transformer()
    text = "The cup arrived broken and I want to return it."
    tokens, _, maps = transformer.read(text)
    print(f"\nInside the transformer: {maps.shape[0]} layers with {maps.shape[1]} heads")
    print("Tokens:", tokens)
    print("Where does 'it' look? Layer 6, head 8:")
    row = maps[5, 7, tokens.index("it")]
    for place in np.argsort(row)[::-1][:3]:
        print(f"  {row[place]:4.0%}  {tokens[place]}")

    print("\nOne word, many meanings. How similar is 'light'?")
    lamp = transformer.arrow("The lamp gives a warm light.", "light")
    for other in ["The light does not switch on.", "This bag is very light.", "The box is light and easy to carry."]:
        print(f"  {lamp @ transformer.arrow(other, 'light'):.2f}  {other}")


if __name__ == "__main__":
    main()
