"""Lecture 6.3: from words to numbers. A bag of words and TF-IDF, written by hand."""
import numpy as np

from text_steps import words_of

MESSAGES = [
    "My cup is broken",
    "My cup is late",
    "Is my red cup late or is my blue cup late",
]


def bag_of_words(messages):
    """One row for each message, one column for each word: how often is it there?"""
    vocabulary = sorted({word for message in messages for word in words_of(message)})
    table = np.zeros((len(messages), len(vocabulary)))
    for row, message in enumerate(messages):
        for word in words_of(message):
            table[row, vocabulary.index(word)] += 1
    return vocabulary, table


def tf_idf(table):
    """A word counts a lot when it is often in this message, but rare in all the others."""
    often_here = table / table.sum(axis=1, keepdims=True)
    in_messages = (table > 0).sum(axis=0)
    # TODO 1: rare is the logarithm of: number of messages divided by in_messages. Use np.log and len(table)
    rare = np.ones(len(in_messages))
    return often_here * rare


def show(vocabulary, table, places):
    print(" ".join(f"{word:>7}" for word in vocabulary))
    for row in table:
        print(" ".join(f"{value:7.{places}f}" for value in row))


def main():
    vocabulary, table = bag_of_words(MESSAGES)
    print("Bag of words:")
    show(vocabulary, table, 0)
    print("\nTF-IDF:")
    show(vocabulary, tf_idf(table), 2)

    first, second = "the cup is broken not the plate", "the plate is broken not the cup"
    _, table = bag_of_words([first, second])
    print("\nSame bag for both messages?", bool((table[0] == table[1]).all()))


if __name__ == "__main__":
    main()
