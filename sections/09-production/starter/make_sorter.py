"""The recipes for our fast ticket reader. The experiments of lecture 9.2 and the pipeline of lecture 9.3 both use this file."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

LOOKS_AT = {  # what does the reader look at?
    "words": {"token_pattern": "[a-z]{2,}"},
    "words and pairs": {"token_pattern": "[a-z]{2,}", "ngram_range": (1, 2)},
    "pieces of words": {"analyzer": "char_wb", "ngram_range": (3, 5)},
}
ALPHAS = [1, 0.3, 0.1, 0.03, 0.01]  # big: only simple rules. small: the model may also learn rare words


def make_sorter(looks_at, alpha):
    return make_pipeline(TfidfVectorizer(sublinear_tf=True, **LOOKS_AT[looks_at]), LogisticRegression(alpha=alpha, max_iter=2000))
