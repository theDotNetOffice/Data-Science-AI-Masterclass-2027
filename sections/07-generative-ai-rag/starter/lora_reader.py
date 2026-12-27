"""Lecture 7.6: fine-tuning with LoRA. We keep the big model as it is, and we only learn two very small tables beside it."""
import torch
from torch import nn

from load_data import FOLDER
from ticket_reader import TicketReader, learn
from ticket_sorter import exam_report, load_tickets

LORA_FILE = FOLDER / "data" / "ticket_lora.pt"


class LoRA(nn.Module):
    """The old layer is frozen. Beside it, we put a detour: 384 numbers go through a small door of 8, and back to 384."""

    def __init__(self, old, size=8, power=2):
        super().__init__()
        self.old, self.power = old, power
        self.down = nn.Parameter(torch.randn(size, old.in_features) / size)
        self.up = nn.Parameter(torch.zeros(old.out_features, size))  # zeros: at the start, the detour changes nothing

    def forward(self, x):
        # TODO 1: add the detour: x @ self.down.T @ self.up.T * self.power
        return self.old(x) + 0 * (self.down.sum() + self.up.sum())


def add_lora(reader):
    """In every attention, the query and the value get a detour."""
    reader.requires_grad_(False)
    for layer in reader.body.encoder.layer:
        attention = layer.attention.self
        attention.query, attention.value = LoRA(attention.query), LoRA(attention.value)
    reader.decision.requires_grad_(True)


def learning_weights(reader):
    return {name: weight for name, weight in reader.named_parameters() if weight.requires_grad}


def count(weights):
    return sum(weight.numel() for weight in weights)


# ---------- The Q in QLoRA: smaller numbers ----------

def squeeze_numbers(weight, bits=4, group=32):
    """Every group of 32 numbers gets its own ruler. With 4 bits, the ruler has only 16 lines, and we round to the nearest one."""
    groups = weight.reshape(-1, group)
    low, high = groups.min(dim=1, keepdim=True).values, groups.max(dim=1, keepdim=True).values
    step = (high - low) / (2**bits - 1)
    return (((groups - low) / step).round() * step + low).reshape(weight.shape)


def main():
    exam, _, _ = load_tickets("exam")
    for bits in (32, 4, 2):
        torch.manual_seed(42)
        reader = TicketReader()
        if bits < 32:
            for layer in reader.body.modules():
                if isinstance(layer, nn.Linear):
                    layer.weight.data = squeeze_numbers(layer.weight.data, bits)
        add_lora(reader)
        small = learning_weights(reader)
        print(f"\nThe big model with {bits} bits for each number. {count(small.values()):,} of {count(reader.parameters()):,} weights learn")
        if bits == 32:
            exam_report("before", [topic for topic, _ in reader.read(exam)])
        learn(reader, epochs=8, body_step=0.002)
        exam_report("after", [topic for topic, _ in reader.read(exam)])
        if bits == 32:
            torch.save(small, LORA_FILE)
            print(f"  Saved data/{LORA_FILE.name}, {LORA_FILE.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
