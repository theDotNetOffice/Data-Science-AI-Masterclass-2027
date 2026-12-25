"""Lecture 5.2: one training loop that we use for every network in this course."""
import copy

import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


def make_batches(x, y, size=32, mix=False):
    """Cut a table into small packets. The network learns from one packet at a time."""
    table = TensorDataset(torch.as_tensor(x, dtype=torch.float32), torch.as_tensor(y, dtype=torch.long))
    return DataLoader(table, batch_size=size, shuffle=mix)


def score(model, batches):
    """How many answers are right? No learning here, only a test."""
    model.eval()
    right = total = 0
    with torch.no_grad():
        for x, y in batches:
            right += (model(x).argmax(dim=1) == y).sum().item()
            total += len(y)
    return right / total


def train(model, learn, check, epochs=20, step=0.001):
    """Learn from one set, look at the other set after every epoch, and keep the best version."""
    loss_function = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam([p for p in model.parameters() if p.requires_grad], lr=step)
    best, best_score, history = None, 0, []

    for epoch in range(1, epochs + 1):
        model.train()
        total = 0
        for x, y in learn:
            optimizer.zero_grad()             # 1. forget the old blame
            answer = model(x)                 # 2. forward: give an answer
            loss = loss_function(answer, y)   # 3. how wrong is it?
            loss.backward()                   # 4. backward: who is to blame?
            optimizer.step()                  # 5. turn every weight a little
            total += loss.item() * len(y)

        learned, checked = score(model, learn), score(model, check)
        history.append({"epoch": epoch, "loss": total / len(learn.dataset), "learned": learned, "checked": checked})
        print(f"  epoch {epoch:3}   loss {history[-1]['loss']:.3f}   learning {learned:.1%}   check {checked:.1%}")
        if checked > best_score:
            best, best_score = copy.deepcopy(model.state_dict()), checked

    model.load_state_dict(best)
    return history
