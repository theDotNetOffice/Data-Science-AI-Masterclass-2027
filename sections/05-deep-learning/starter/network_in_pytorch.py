"""Lecture 5.2: the same network in PyTorch, and then a network for our customers."""
import torch
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from torch import nn

from customer_features import split, training_table
from network_from_scratch import chocolate_parcels
from training import make_batches, score, train


def chocolate_network():
    """Lecture 5.1 again. We write the way forward, PyTorch finds the way back."""
    x, y = [torch.tensor(part, dtype=torch.float32) for part in chocolate_parcels()]
    # TODO 1: put nn.ReLU() between the two layers. Without it, eight neurons can only draw one straight line
    model = nn.Sequential(nn.Linear(2, 8), nn.Linear(8, 1), nn.Sigmoid())
    loss_function = nn.BCELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    for number in range(1001):
        optimizer.zero_grad()
        loss = loss_function(model(x[:480]), y[:480])
        loss.backward()
        optimizer.step()
        if number % 250 == 0:
            print(f"  round {number:4}   loss {loss.item():.3f}")
    right = ((model(x[480:]) > 0.5) == y[480:]).float().mean().item()
    print(f"  exam: {right:.1%}")


def customer_network():
    """Eight facts go in, two numbers come out: one for no, one for yes."""
    return nn.Sequential(
        nn.Linear(8, 32), nn.ReLU(), nn.Dropout(0.3),
        nn.Linear(32, 16), nn.ReLU(),
        nn.Linear(16, 2),
    )


def main():
    torch.manual_seed(42)
    print("The chocolate network in PyTorch:")
    chocolate_network()

    x_train, x_exam, y_train, y_exam = split(training_table())
    x_learn, x_check, y_learn, y_check = train_test_split(x_train, y_train, test_size=0.2, random_state=42, stratify=y_train)
    scaler = StandardScaler().fit(x_learn)
    learn = make_batches(scaler.transform(x_learn), list(y_learn), mix=True)
    check = make_batches(scaler.transform(x_check), list(y_check))
    exam = make_batches(scaler.transform(x_exam), list(y_exam))

    model = customer_network()
    print(f"\nThe customer network has {sum(p.numel() for p in model.parameters())} weights:")
    train(model, learn, check, epochs=15)
    print(f"  exam with the best version: {score(model, exam):.1%}")


if __name__ == "__main__":
    main()
