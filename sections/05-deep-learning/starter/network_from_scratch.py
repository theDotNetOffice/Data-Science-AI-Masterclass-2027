"""Lecture 5.1: a neural network from scratch, only with NumPy."""
import numpy as np


def chocolate_parcels(count=600, seed=7):
    """Made-up parcels with chocolate. They arrive well only in the middle: not too hot, cold, wet or dry."""
    random = np.random.default_rng(seed)
    facts = random.uniform([2, 20], [34, 80], (count, 2))  # temperature in degrees, humidity in percent
    x = (facts - [18, 50]) / [16, 30]                      # both between -1 and 1
    y = (np.hypot(x[:, 0], x[:, 1]) < 0.65).astype(float).reshape(-1, 1)
    return x, y


def squeeze(number):
    """The S curve from Section 4: any number becomes a chance between 0 and 1."""
    return 1 / (1 + np.exp(-number))


class Network:
    """Two facts go in, a few hidden neurons think, one chance comes out."""

    def __init__(self, neurons, seed=3):
        random = np.random.default_rng(seed)
        self.w1 = random.normal(0, 1, (2, neurons))
        self.b1 = np.zeros(neurons)
        self.w2 = random.normal(0, 1, (neurons, 1))
        self.b2 = np.zeros(1)

    def forward(self, x):
        self.hidden = squeeze(x @ self.w1 + self.b1)
        self.chance = squeeze(self.hidden @ self.w2 + self.b2)
        return self.chance

    def backward(self, x, y, step):
        blame = self.chance - y
        # TODO 1: send the blame back through w2, and multiply it with the slope: hidden * (1 - hidden)
        hidden_blame = np.zeros_like(self.hidden)
        self.w2 -= step * self.hidden.T @ blame / len(x)
        self.b2 -= step * blame.mean(axis=0)
        self.w1 -= step * x.T @ hidden_blame / len(x)
        self.b1 -= step * hidden_blame.mean(axis=0)


def loss(chance, y):
    """How wrong are we? Small is good. A confident mistake costs a lot."""
    # TODO 2: use the cross-entropy, so that a confident mistake costs a lot:
    #         minus the mean of  y * log(chance) + (1 - y) * log(1 - chance)
    return np.mean(np.abs(chance - y))


def score(chance, y):
    return np.mean((chance > 0.5) == y)


def train(network, x, y, rounds=4000, step=3.0, show=False):
    for number in range(rounds + 1):
        chance = network.forward(x)
        if show and number in (0, 100, 500, 1000, 2000, 4000):
            print(f"  round {number:4}   loss {loss(chance, y):.3f}   right {score(chance, y):.1%}")
        network.backward(x, y, step)


def main():
    x, y = chocolate_parcels()
    x_train, y_train, x_test, y_test = x[:480], y[:480], x[480:], y[480:]
    print(f"Always say bad: {1 - y_test.mean():.1%} right")

    print("\nA network with 8 hidden neurons learns:")
    network = Network(8)
    train(network, x_train, y_train, show=True)
    print(f"  exam: {score(network.forward(x_test), y_test):.1%}")

    print("\nHow many hidden neurons do we need?")
    for neurons in (1, 2, 3, 4, 8, 16):
        network = Network(neurons)
        train(network, x_train, y_train)
        print(f"  {neurons:2}: exam {score(network.forward(x_test), y_test):.1%}")


if __name__ == "__main__":
    main()
