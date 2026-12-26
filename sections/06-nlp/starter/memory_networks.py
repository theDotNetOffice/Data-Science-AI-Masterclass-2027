"""Lecture 6.4: networks that read word by word. How long can RNN, LSTM and GRU remember the first word?"""
import torch
from torch import nn

FIRST_WORDS, OTHER_WORDS = 4, 4


class Reader(nn.Module):
    """Reads one word after the other. At the end, it has to say: what was the first word?"""

    def __init__(self, kind, size=32):
        super().__init__()
        self.memory = getattr(nn, kind)(FIRST_WORDS + OTHER_WORDS, size, batch_first=True)
        self.answer = nn.Linear(size, FIRST_WORDS)
        if kind != "RNN":  # a well-known trick: start with an open gate, so nothing is forgotten too early
            with torch.no_grad():
                self.memory.bias_ih_l0[size:2 * size] = 1
                self.memory.bias_hh_l0[size:2 * size] = 1

    def forward(self, words):
        notes, _ = self.memory(words)
        return self.answer(notes[:, -1])  # only the notes after the last word


def memory_test(count, length):
    """The first word is important. All the words after it are only noise."""
    words = torch.randint(FIRST_WORDS, FIRST_WORDS + OTHER_WORDS, (count, length))
    words[:, 0] = torch.randint(0, FIRST_WORDS, (count,))
    return nn.functional.one_hot(words, FIRST_WORDS + OTHER_WORDS).float(), words[:, 0]


def learn(model, length, rounds=1000):
    """Train until the network has understood the task, or until the time is over. Returns the exam score."""
    optimizer = torch.optim.Adam(model.parameters(), lr=0.005)
    for _ in range(rounds):
        words, first = memory_test(64, length)
        loss = nn.functional.cross_entropy(model(words), first)
        optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 1)  # no giant steps, or the training explodes
        optimizer.step()
        if loss.item() < 0.02:
            break
    words, first = memory_test(1000, length)
    return (model(words).argmax(dim=1) == first).float().mean().item()


def main():
    torch.set_num_threads(1)
    print("Who remembers the first word? 25% is a pure guess. Average of three tries.\n")
    print("Words   " + "".join(f"{kind:>8}" for kind in ("RNN", "LSTM", "GRU")))
    for length in (10, 40, 100):
        print(f"{length:5}   ", end="", flush=True)
        for kind in ("RNN", "LSTM", "GRU"):
            scores = []
            for start in (1, 2, 3):
                torch.manual_seed(start)
                scores.append(learn(Reader(kind), length))
            print(f"{sum(scores) / 3:8.0%}", end="", flush=True)
        print()


if __name__ == "__main__":
    main()
