"""Lecture 6.6: the modern ticket reader. A ready-made transformer, and a new layer that chooses the topic."""
import torch
from torch import nn
from transformers import AutoConfig, AutoModel, AutoTokenizer

from attention import MODEL
from load_data import FOLDER
from ticket_sorter import exam_report, load_tickets

READER_FILE = FOLDER / "data" / "ticket_reader.pt"
TOPICS = ["change", "damaged", "delivery", "payment", "question", "refund"]


class TicketReader(nn.Module):
    """The same idea as our photo check: borrowed experience, and one new decision."""

    def __init__(self, ready_made=True):
        super().__init__()
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL)
        # The second time, our own weights replace the ready-made ones, so we only need the empty building.
        self.body = AutoModel.from_pretrained(MODEL) if ready_made else AutoModel.from_config(AutoConfig.from_pretrained(MODEL))
        self.decision = nn.Linear(384, len(TOPICS))

    def notes(self, messages):
        """384 numbers for each message: the average of the arrows of its tokens."""
        inputs = self.tokenizer(list(messages), padding=True, truncation=True, max_length=128, return_tensors="pt")
        arrows = self.body(**inputs).last_hidden_state
        real = inputs["attention_mask"][:, :, None]  # short messages are filled up with empty tokens, we skip them
        return nn.functional.normalize((arrows * real).sum(dim=1) / real.sum(dim=1))

    def forward(self, messages):
        return self.decision(self.notes(messages) * 10)

    def read(self, messages):
        """The topic of every message, and how sure we are."""
        self.eval()
        with torch.no_grad():
            chances, best = self(messages).softmax(dim=1).max(dim=1)
        return [(TOPICS[number], chance) for number, chance in zip(best.tolist(), chances.tolist())]


def learn(reader, epochs, body_step):
    """The body makes very small steps, or none at all. The new decision may make bigger ones."""
    messages, topics, _ = load_tickets("learn")
    answers = torch.tensor([TOPICS.index(topic) for topic in topics])
    groups = [{"params": reader.decision.parameters(), "lr": 0.003}]
    if body_step:
        groups.append({"params": reader.body.parameters(), "lr": body_step})
    optimizer = torch.optim.Adam(groups)
    for epoch in range(1, epochs + 1):
        reader.train()
        total = 0
        for batch in torch.randperm(len(messages)).split(16):
            loss = nn.functional.cross_entropy(reader([messages[number] for number in batch]), answers[batch])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total += loss.item() * len(batch)
        print(f"  epoch {epoch}   loss {total / len(messages):.3f}")


def load_ticket_reader():
    reader = TicketReader(ready_made=False)
    reader.load_state_dict(torch.load(READER_FILE, weights_only=True))
    return reader.eval()


def main():
    torch.manual_seed(42)
    exam, _, _ = load_tickets("exam")
    reader = TicketReader()

    print("Step 1: only the new decision learns")
    reader.body.requires_grad_(False)
    learn(reader, epochs=4, body_step=0)
    exam_report("borrowed experience", [topic for topic, _ in reader.read(exam)])

    print("\nStep 2: fine-tuning, the whole transformer learns with very small steps")
    reader.body.requires_grad_(True)
    learn(reader, epochs=4, body_step=0)  # TODO 1: let the body learn too, with very small steps: 0.00005
    exam_report("fine-tuned", [topic for topic, _ in reader.read(exam)])

    torch.save(reader.state_dict(), READER_FILE)
    print(f"Saved data/{READER_FILE.name}, {READER_FILE.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
