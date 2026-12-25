"""Lecture 5.4: is this parcel damaged? Transfer learning: ready-made eyes, and a new decision."""
import torch
from torch import nn
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small
from torchvision.transforms import Normalize

from load_data import FOLDER
from parcel_photos import load_photos, make_numbers
from training import make_batches, score, train

SIZE = 224
PHOTO_MODEL = FOLDER / "data" / "photo_model.pt"


class PhotoCheck(nn.Module):
    """The eyes of MobileNet, and one new layer that decides: damaged or intact."""

    def __init__(self, weights=None):
        super().__init__()
        ready_made = mobilenet_v3_small(weights=weights)  # with weights, it has learned from 1.2 million photos
        self.colours = Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])  # the same light as in its training
        self.eyes = ready_made.features
        self.decision = nn.Linear(576, 2)

    def notes(self, photos):
        """What do the eyes see? 576 numbers for every photo."""
        return self.eyes(self.colours(photos)).mean(dim=(2, 3))

    def forward(self, photos):
        return self.decision(self.notes(photos))

    def train(self, mode=True):
        """Our batches are small, so the eyes keep the averages from their first training."""
        super().train(mode)
        self.eyes.eval()
        return self

    def look(self, photo):
        """The chance of damage for one photo, and a small 7 x 7 map: where did the network find it?"""
        numbers = make_numbers(SIZE)(photo).unsqueeze(0)
        self.eval()
        with torch.no_grad():
            chance = self(numbers).softmax(dim=1)[0, 0].item()
            seen = self.eyes(self.colours(numbers))[0]
            weights = self.decision.weight[0] - self.decision.weight[1]
            places = torch.einsum("n,nhw->hw", weights, seen).clamp(min=0)
        return chance, (places / places.max().clamp(min=1e-6)).tolist()


def notes_of(model, name):
    """Look at every photo one time, and keep the notes. After that, learning takes only seconds."""
    notes, answers = [], []
    model.eval()
    with torch.no_grad():
        for photos, answer in load_photos(name, SIZE):
            notes.append(model.notes(photos))
            answers.append(answer)
    return torch.cat(notes), torch.cat(answers)


def new_decision(model):
    """Step 1: the eyes stay as they are. Only the last layer learns."""
    for weight in model.eyes.parameters():
        weight.requires_grad = False
    learn, check = notes_of(model, "learn"), notes_of(model, "check")
    train(model.decision, make_batches(*learn, mix=True), make_batches(*check), epochs=30)


def fine_tuning(model):
    """Step 2: the last eight blocks of the eyes may learn too, but only with very small steps."""
    for weight in model.eyes[13:].parameters():  # TODO 1: take the last eight blocks, [-8:]. Now it takes none
        weight.requires_grad = True
    train(model, load_photos("learn", SIZE, mix=True), load_photos("check", SIZE), epochs=8, step=0.0003)


def exam_in_detail(model):
    answers, chances = [], []
    model.eval()
    with torch.no_grad():
        for photos, answer in load_photos("exam", SIZE):
            chances.append(model(photos).softmax(dim=1)[:, 0])
            answers.append(answer)
    said_damaged, damaged = torch.cat(chances) > 0.5, torch.cat(answers) == 0
    print(f"  Damaged parcels found:     {(said_damaged & damaged).sum()} of {damaged.sum()}")
    print(f"  Good parcels, false alarm: {(said_damaged & ~damaged).sum()} of {(~damaged).sum()}")


def load_photo_check():
    model = PhotoCheck()
    model.load_state_dict(torch.load(PHOTO_MODEL, weights_only=True))
    return model.eval()


def main():
    torch.manual_seed(42)
    exam = load_photos("exam", SIZE)
    model = PhotoCheck(MobileNet_V3_Small_Weights.IMAGENET1K_V1)

    print("Step 1: only the new decision learns")
    new_decision(model)
    print(f"  exam: {score(model, exam):.1%}")

    print("\nStep 2: fine tuning, the last blocks learn too")
    fine_tuning(model)
    print(f"  exam: {score(model, exam):.1%}")
    exam_in_detail(model)

    torch.save(model.state_dict(), PHOTO_MODEL)
    print(f"Saved data/{PHOTO_MODEL.name}")


if __name__ == "__main__":
    main()
