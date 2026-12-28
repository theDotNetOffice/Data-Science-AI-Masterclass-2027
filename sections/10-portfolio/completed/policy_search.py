"""The policy search of lecture 7.4, without a database. The 46 pieces of our rules fit into a list."""
from functools import lru_cache
from types import SimpleNamespace

import numpy as np
from rank_bm25 import BM25Okapi

from light_models import arrows, checked, judge
from load_data import load_messages
from text_steps import stem, without_stop_words, words_of


def search_words(text):
    return [stem(word) for word in without_stop_words(words_of(text))]


def mix(*lists):
    """Reciprocal rank fusion: a piece gets points for a good place in each list. The first places count the most."""
    points = {}
    for ranking in lists:
        for place, number in enumerate(ranking, 1):
            points[number] = points.get(number, 0) + 1 / (60 + place)
    return sorted(points, key=points.get, reverse=True)


class PolicySearch:
    def __init__(self):
        rows = load_messages(checked("pieces.json"))
        self.pieces = [SimpleNamespace(page_content=row.pop("text"), metadata=row) for row in rows]
        texts = [piece.page_content for piece in self.pieces]
        self.arrows = arrows()(texts)
        self.word_search = BM25Okapi([search_words(text) for text in texts])

    def by_words(self, question, count=5):
        points = self.word_search.get_scores(search_words(question))
        return [int(number) for number in np.argsort(-points, kind="stable")[:count] if points[number] > 0]

    def by_meaning(self, question, count=5):
        return [int(number) for number in np.argsort(-(self.arrows @ arrows()([question])[0]), kind="stable")[:count]]

    def ranking(self, question):
        """Words and meaning, and then the judge has a second look at the best pieces of both lists."""
        numbers = mix(self.by_words(question), self.by_meaning(question))
        pieces = [self.pieces[number] for number in numbers]
        points = judge()([(question, f"{piece.metadata['file'].replace('-', ' ')}: {piece.page_content}") for piece in pieces])
        return [number for _, number in sorted(zip(points.tolist(), numbers), reverse=True)]

    def find(self, question, count=3):
        return [self.pieces[number] for number in self.ranking(question)[:count]]


@lru_cache
def search():
    return PolicySearch()
