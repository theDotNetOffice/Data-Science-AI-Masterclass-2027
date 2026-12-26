"""Lecture 6.2: rules for text. Clean it, cut it into words, and find what we need with regular expressions."""
import re

import simplemma
from nltk.stem import PorterStemmer

STOP_WORDS = set("""a about am an and any are as at be been but by can could did do does for from had has have he her
    here hers him his how i if in into is it its just me my of on or our please she so that the their them then there
    they this to us was we were what when which who will with would you your""".split())

# TODO 2: this pattern takes any number with five or six digits, also a phone number. Before the number, we want
#         the word order or the sign #, and then at most twelve characters that are not digits: (?:order|#)\D{0,12}
ORDER = re.compile(r"\b(\d{5,6})\b", re.IGNORECASE)
CARD = re.compile(r"\b(?:\d[ -]?){12,15}\d\b")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
stemmer = PorterStemmer()


def words_of(text):
    """Tokenization: small letters, then every word and every number on its own."""
    return re.findall(r"[a-z]+|\d+", text.lower())


def without_stop_words(words):
    return words  # TODO 1: keep only the words that are not in STOP_WORDS


def stem(word):
    """Cut off the ending, with simple rules."""
    return stemmer.stem(word)


def lemma(word):
    """Look up the basic form in a dictionary."""
    return simplemma.lemmatize(word, lang="en")


def order_number_in(text):
    """A number with five or six digits that stands behind the word order, or behind #."""
    found = ORDER.search(text)
    return int(found.group(1)) if found else None


def hide_private(text):
    """Card numbers and e-mail addresses do not belong in our database."""
    return EMAIL.sub("[e-mail hidden]", CARD.sub("[card number hidden]", text))


def all_steps(text):
    """Everything at once, for the Text lab in our app."""
    words = words_of(text)
    kept = without_stop_words(words)
    return {"safe": hide_private(text), "words": words, "kept": kept,
            "stems": [stem(word) for word in kept], "lemmas": [lemma(word) for word in kept], "order_id": order_number_in(text)}


def main():
    message = "Hello, two of my cups arrived broken and the mice on the plates are missing. It is order no. 10482!"
    steps = all_steps(message)
    print("Message:", message)
    print("Words:  ", steps["words"])
    print("Kept:   ", steps["kept"])
    print("Stems:  ", steps["stems"])
    print("Lemmas: ", steps["lemmas"])

    print("\nWhich number is the order?")
    for text in ["Where is order #10483?", "Order number: 10482, please", "Call me on 0151 123456", "I ordered 3 plates in 2026"]:
        print(f"  {str(order_number_in(text)):7} {text}")

    print("\nWhat should we never save?")
    print(" ", hide_private("My card 4111 1111 1111 1111 was charged twice, write to meera@example.com"))


if __name__ == "__main__":
    main()
