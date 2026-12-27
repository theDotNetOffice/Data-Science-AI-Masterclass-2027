"""Lecture 7.3: RAG. First we search in our policies, and then the model answers with the pieces we found."""
from functools import lru_cache

import torch
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from transformers import AutoModel, AutoTokenizer

from ai_model import ask
from attention import MODEL
from load_data import FOLDER

load_dotenv()

POLICIES = FOLDER / "data" / "policies"
SEARCH_FOLDER = FOLDER / "data" / "policy_search"  # the vector database lives here
RULES = """You answer the customers of a small online gift shop.
Use only the pieces of our policies. Answer in one or two short sentences, in simple English.
At the end, write the number of the piece that you used, for example [1].
If the pieces do not answer the question, say only: I don't know. A colleague will answer you."""


# ---------- 1. Read the PDFs and cut them into pieces ----------

def read_policies(folder=POLICIES):
    """One document for each page. The line on top and the line at the bottom are the same everywhere, so we drop them."""
    pages = []
    for file in sorted(folder.glob("*.pdf")):
        for number, page in enumerate(PdfReader(file).pages, 1):
            lines = [line for line in page.extract_text().split("\n") if not line.startswith(("Our shop policies", "Made up for"))]
            pages.append(Document(page_content="\n".join(lines), metadata={"file": file.stem, "page": number}))
    return pages


def cut(pages, size=300, overlap=50):
    """Pieces of up to 300 letters. Two neighbours share up to 50 letters, so no sentence gets lost at the edge."""
    # TODO 1: this knife cuts pieces of only 60 letters, so most rules fall apart. Use chunk_size=size and chunk_overlap=overlap
    knife = RecursiveCharacterTextSplitter(chunk_size=60, chunk_overlap=0, separators=["\n", ". ", " "])
    pieces = knife.split_documents(pages)
    for number, piece in enumerate(pieces):
        piece.id = str(number)
        piece.metadata["number"] = number
    return pieces


# ---------- 2. Turn every piece into an arrow, and save it in a vector database ----------

class Arrows(Embeddings):
    """MiniLM from Section 6. LangChain only wants these two functions, so any other model would fit too."""

    def __init__(self):
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL)
        self.model = AutoModel.from_pretrained(MODEL).eval()

    def embed_documents(self, texts):
        inputs = self.tokenizer(list(texts), padding=True, truncation=True, max_length=256, return_tensors="pt")
        with torch.no_grad():
            arrows = self.model(**inputs).last_hidden_state
        real = inputs["attention_mask"][:, :, None]
        return torch.nn.functional.normalize((arrows * real).sum(dim=1) / real.sum(dim=1)).tolist()

    def embed_query(self, text):
        return self.embed_documents([text])[0]


@lru_cache
def arrows():
    """The model is loaded once, and then we keep it."""
    return Arrows()


def open_search(name="simple"):
    return Chroma(name, arrows(), persist_directory=str(SEARCH_FOLDER), collection_metadata={"hnsw:space": "cosine"})


def build_search(pieces, name="simple"):
    """Start with an empty database, and put all the pieces in."""
    search = open_search(name)
    search.reset_collection()
    search.add_documents(pieces)
    return search


# ---------- 3. Find the pieces, and let the model answer ----------

def find(search, question, count=3):
    """The pieces with the most similar arrows, and how similar they are: 1 is the same, 0 has nothing in common."""
    return [(piece, 1 - distance) for piece, distance in search.similarity_search_with_score(question, k=count)]


def make_prompt(question, pieces):
    text = "\n\n".join(f"[{number}] {piece.page_content}" for number, piece in enumerate(pieces, 1))
    return question  # TODO 2: give the model the pieces too: f"Pieces of our policies:\n\n{text}\n\nQuestion: {question}"


def main():
    pages = read_policies()
    pieces = cut(pages)
    print(f"{len(pages)} pages, {len(pieces)} pieces. This is piece number 3:\n{pieces[3].page_content}")
    search = build_search(pieces)

    question = "Can I send back a mug after 40 days?"
    print("\nQuestion:", question)
    found = find(search, question)
    for piece, score in found:
        print(f"  {score:.2f}  {piece.metadata['file']}, page {piece.metadata['page']}: {piece.page_content[:60]!r}")

    print("\nWithout our policies:")
    print(" ", ask(question, system="You answer the customers of a small online gift shop, in one or two short sentences.", temperature=0))
    print("\nWith our policies:")
    print(" ", ask(make_prompt(question, [piece for piece, _ in found]), system=RULES, temperature=0))


if __name__ == "__main__":
    main()
