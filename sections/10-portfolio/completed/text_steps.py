"""Lecture 6.2: rules for text. Only the parts that our finished app needs."""
import re

from nltk.stem import PorterStemmer

from desk import DESK

STOP_WORDS = set("""a about am an and any are as at be been but by can could did do does for from had has have he her
    here hers him his how i if in into is it its just me my of on or our please she so that the their them then there
    they this to us was we were what when which who will with would you your""".split())

ORDER = re.compile(rf"(?:{'|'.join(DESK['number_words'])}|#)\D{{0,12}}(\d{{5,6}})\b", re.IGNORECASE)
CARD = re.compile(r"\b(?:\d[ -]?){12,15}\d\b")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
stemmer = PorterStemmer()


def words_of(text):
    """Tokenization: small letters, then every word and every number on its own."""
    return re.findall(r"[a-z]+|\d+", text.lower())


def without_stop_words(words):
    return [word for word in words if word not in STOP_WORDS]


def stem(word):
    """Cut off the ending, with simple rules."""
    return stemmer.stem(word)


def order_number_in(text):
    """A number with five or six digits that stands behind the word order, or behind #."""
    found = ORDER.search(text)
    return int(found.group(1)) if found else None


def hide_private(text):
    """Card numbers and e-mail addresses do not belong in our database."""
    return EMAIL.sub("[e-mail hidden]", CARD.sub("[card number hidden]", text))


def numbers_in(text):
    """All numbers, but not the [1] behind an answer, because that is only the number of a source."""
    return set(re.findall(r"\d+(?:\.\d+)?", re.sub(r"\[\d+\]", "", text)))
