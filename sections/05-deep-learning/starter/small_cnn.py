"""Lecture 5.3: a small CNN that learns to see from zero."""
import torch
from torch import nn

from parcel_photos import load_photos
from training import score, train

SIZE = 128  # small photos are enough here, and they learn faster


def small_cnn():
    """Four times: look with many small windows, keep the strong signals, make the picture smaller."""
    def look(before, after):
        return [nn.Conv2d(before, after, kernel_size=3, padding=1), nn.BatchNorm2d(after), nn.ReLU(), nn.MaxPool2d(2)]

    return nn.Sequential(
        *look(3, 16), *look(16, 64),  # TODO 1: four looks. From 3 to 16, 16 to 32, 32 to 64, and 64 to 64
        nn.AdaptiveMaxPool2d(1), nn.Flatten(),  # one strong signal anywhere in the photo is enough
        nn.Dropout(0.3), nn.Linear(64, 2),
    )


def main():
    torch.manual_seed(42)
    learn, check, exam = load_photos("learn", SIZE, mix=True), load_photos("check", SIZE), load_photos("exam", SIZE)
    print(f"Photos to learn from: {len(learn.dataset)}, exam: {len(exam.dataset)}")

    model = small_cnn()
    shape = torch.zeros(1, 3, SIZE, SIZE)
    for layer in model:
        shape = layer(shape)
        if isinstance(layer, nn.MaxPool2d):
            print("  after one look:", tuple(shape.shape[1:]))

    train(model, learn, check, epochs=15)
    print(f"  exam: {score(model, exam):.1%}")


if __name__ == "__main__":
    main()
