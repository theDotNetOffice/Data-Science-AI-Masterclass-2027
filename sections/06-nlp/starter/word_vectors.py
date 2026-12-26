"""Lecture 6.4: words as arrows. We train Word2Vec on our product names, and we use GloVe for English."""
from collections import Counter

import numpy as np
import torch
from sklearn.manifold import TSNE
from torch import nn

from database import ask_database
from load_data import FOLDER
from text_steps import STOP_WORDS, words_of

GLOVE_FILE = FOLDER / "data" / "word_vectors.npz"
SHOP_FILE = FOLDER / "data" / "shop_words.npz"


# ---------- Word2Vec: guess the neighbours ----------

def neighbours(sentences, vocabulary, window=2):
    """Pairs of words that stand close to each other in a product name."""
    pairs = []
    for words in sentences:
        numbers = [vocabulary[word] for word in words if word in vocabulary]
        for place, word in enumerate(numbers):
            for other in numbers[max(0, place - window):place] + numbers[place + 1:place + 1 + window]:
                pairs.append((word, other))
    return torch.tensor(pairs)


def train_word2vec(sentences, size=32, epochs=30):
    """Real neighbours pull their arrows together. Five random words are pushed away."""
    counts = Counter(word for words in sentences for word in words)
    names = [word for word, count in counts.most_common() if count >= 8]
    pairs = neighbours(sentences, {word: number for number, word in enumerate(names)})
    chance = torch.tensor([counts[word] ** 0.75 for word in names])

    arrows, partners = nn.Embedding(len(names), size), nn.Embedding(len(names), size)
    nn.init.normal_(arrows.weight, std=0.1)
    nn.init.zeros_(partners.weight)
    optimizer = torch.optim.Adam([*arrows.parameters(), *partners.parameters()], lr=0.01)
    for _ in range(epochs):
        for batch in torch.randperm(len(pairs)).split(1024):
            word, other = pairs[batch].T
            strangers = torch.multinomial(chance, len(batch) * 5, replacement=True).view(-1, 5)
            near = (arrows(word) * partners(other)).sum(dim=1)
            far = (partners(strangers) @ arrows(word)[:, :, None])[:, :, 0]
            loss = -nn.functional.logsigmoid(near).mean() - nn.functional.logsigmoid(-far).sum(dim=1).mean()
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
    return names, arrows.weight.detach().numpy()


# ---------- Work with the arrows ----------

class WordVectors:
    """Words and their arrows. All arrows get the same length, so one multiplication compares them."""

    def __init__(self, words, vectors):
        self.words = [str(word) for word in words]
        self.place = {word: number for number, word in enumerate(self.words)}
        vectors = np.asarray(vectors, dtype=np.float32)
        self.vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

    def nearest(self, arrow, count=5, without=()):
        scores = self.vectors @ (arrow / np.linalg.norm(arrow))
        best = [number for number in np.argsort(scores)[::-1] if self.words[number] not in without]
        return [(self.words[number], round(float(scores[number]), 2)) for number in best[:count]]

    def similar(self, word, count=5):
        return self.nearest(self.vectors[self.place[word]], count, [word])

    def calculate(self, plus, minus, count=3):
        """king - man + woman = ?"""
        # TODO 1: add the arrows of the plus words, and then subtract the arrows of the minus words
        arrow = sum(self.vectors[self.place[word]] for word in plus)
        return self.nearest(arrow, count, [*plus, *minus])


def load_vectors(file):
    data = np.load(file)
    return WordVectors(data["words"], data["vectors"])


def word_map(vectors, count=120):
    """A flat map of the most used words: t-SNE puts words with similar arrows close to each other."""
    words = [word for word in vectors.words if len(word) > 2 and word not in STOP_WORDS][:count]
    arrows = np.stack([vectors.vectors[vectors.place[word]] for word in words])
    flat = TSNE(perplexity=12, init="pca", random_state=42).fit_transform(arrows)
    return words, (flat - flat.min(axis=0)) / (flat.max(axis=0) - flat.min(axis=0))


def show(vectors, word):
    print(f"  {word:8} {', '.join(f'{other} {score:.2f}' for other, score in vectors.similar(word))}")


def main():
    torch.manual_seed(42)
    sentences = [words_of(row["product"]) for row in ask_database("SELECT DISTINCT product FROM products")]
    print(f"Word2Vec learns from {len(sentences):,} product names ...")
    shop = WordVectors(*train_word2vec(sentences))
    for word in ("blue", "small", "cup"):
        show(shop, word)
    map_words, places = word_map(shop)
    np.savez_compressed(SHOP_FILE, words=shop.words, vectors=shop.vectors, map_words=map_words, places=places)

    glove = load_vectors(GLOVE_FILE)
    print(f"\nGloVe, {len(glove.words):,} English words:")
    for word in ("angry", "cup", "courier"):
        show(glove, word)
    print("  king - man + woman =", glove.calculate(["king", "woman"], ["man"])[0])
    print("  paris - france + india =", glove.calculate(["paris", "india"], ["france"])[0])
    print("  doctor - man + woman =", glove.calculate(["doctor", "woman"], ["man"])[0])


if __name__ == "__main__":
    main()
