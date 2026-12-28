"""Lecture 7.4: a better search. Cleaner pieces, words and meaning together, and a second look by a model that reads both texts."""
import re
from functools import lru_cache

import numpy as np
import torch
from langchain_core.documents import Document
from pypdf import PdfReader
from rank_bm25 import BM25Okapi
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from policy_search import POLICIES, build_search, find, open_search
from text_steps import stem, without_stop_words, words_of

RERANKER = "cross-encoder/ms-marco-MiniLM-L6-v2"
WAYS = ["words", "meaning", "both", "second look"]


# ---------- 1. Cleaner pieces: cut at the headings ----------

def cut_at_headings(folder=POLICIES):
    """The letters of a heading are bigger. So we start a new piece there, and the heading goes on top of the piece."""
    pieces = []
    for file in sorted(folder.glob("*.pdf")):
        for number, page in enumerate(PdfReader(file).pages, 1):
            words = []
            page.extract_text(visitor_text=lambda text, _, __, font, size: words.append((text, size)))
            for text, size in words:
                if 15 < size < 20 and text.strip():
                    facts = {"number": len(pieces), "file": file.stem, "page": number, "heading": text.strip()}
                    pieces.append(Document(id=str(len(pieces)), page_content=text.strip() + "\n", metadata=facts))
                elif size == 13 and pieces:
                    pieces[-1].page_content += text
    return pieces


# ---------- 2. Search by words, by meaning, and mix the two lists ----------

def search_words(text):
    return [stem(word) for word in without_stop_words(words_of(text))]


def mix(*lists):
    """Reciprocal rank fusion: a piece gets points for a good place in each list. The first places count the most."""
    points = {}
    for ranking in lists:
        for place, number in enumerate(ranking, 1):
            points[number] = points.get(number, 0) + 1 / (60 + place)
    return sorted(points, key=points.get, reverse=True)


@lru_cache
def second_reader():
    return AutoTokenizer.from_pretrained(RERANKER), AutoModelForSequenceClassification.from_pretrained(RERANKER, dtype=torch.float32).eval()


class BetterSearch:
    def __init__(self, name="headings"):
        self.search = open_search(name)
        if name == "headings" and not self.search.get()["ids"]:  # the folder policy_search is missing: build it now
            self.search = build_search(cut_at_headings(), "headings")
        saved = self.search.get()
        rows = sorted(zip(saved["metadatas"], saved["documents"]), key=lambda row: row[0]["number"])
        self.pieces = [Document(page_content=text, metadata=facts) for facts, text in rows]
        self.word_search = BM25Okapi([search_words(piece.page_content) for piece in self.pieces])

    def by_words(self, question, count=5):
        """BM25, the big brother of TF-IDF. A piece without any of the words is left out."""
        points = self.word_search.get_scores(search_words(question))
        return [int(number) for number in np.argsort(-points, kind="stable")[:count] if points[number] > 0]

    def by_meaning(self, question, count=5):
        return [piece.metadata["number"] for piece, _ in find(self.search, question, count)]

    def both(self, question):
        return mix(self.by_words(question), self.by_meaning(question))

    # ---------- 3. The second look ----------

    def judge(self, question, texts):
        """This model reads the question and one text together, and gives points. It is slower, but it reads much better."""
        tokenizer, model = second_reader()
        inputs = tokenizer([question] * len(texts), list(texts), padding=True, truncation=True, max_length=256, return_tensors="pt")
        with torch.no_grad():
            return model(**inputs).logits[:, 0].tolist()

    def second_look(self, question):
        """Only the best pieces of both lists get a second look, at most ten. The judge also sees the name of the document."""
        numbers = self.both(question)
        pieces = [self.pieces[number] for number in numbers]
        points = self.judge(question, [f"{piece.metadata['file'].replace('-', ' ')}: {piece.page_content}" for piece in pieces])
        return [number for _, number in sorted(zip(points, numbers), reverse=True)]

    def ranking(self, question, way="second look"):
        return dict(zip(WAYS, (self.by_words, self.by_meaning, self.both, self.second_look)))[way](question)

    def find(self, question, count=3):
        return [self.pieces[number] for number in self.second_look(question)[:count]]

    def squeeze(self, question, piece, count=2):
        """Context compression: keep only the best sentences, in the old order. A shorter prompt is faster and cheaper."""
        sentences = re.split(r"(?<=[.?])\s+", piece.page_content)
        points = self.judge(question, sentences)
        best = sorted(sorted(range(len(sentences)), key=points.__getitem__)[-count:])
        return " ".join(sentences[place] for place in best)


def main():
    pieces = cut_at_headings()
    print(f"{len(pieces)} pieces. This is one of them:\n{pieces[13].page_content}")
    build_search(pieces, "headings")
    search = BetterSearch()

    for question in ("What does DL-7 mean?", "How much does it cost to send a parcel to Germany?"):
        print("\nQuestion:", question)
        for way in WAYS:
            print(f"  {way:12}" + "  |  ".join(search.pieces[number].metadata["heading"] for number in search.ranking(question, way)[:3]))

    question = "Can I send back a mug after 40 days?"
    best = search.find(question, 1)[0]
    short = search.squeeze(question, best)
    print(f"\nFrom {len(best.page_content)} letters to {len(short)}: {short}")


if __name__ == "__main__":
    main()
