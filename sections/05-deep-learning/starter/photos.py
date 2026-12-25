"""Section 5 in the live app: the network lab, the photo check, and photos for the tickets."""
from functools import lru_cache
from io import BytesIO
from typing import Literal

import numpy as np
import torch
from fastapi import APIRouter, HTTPException, Query, Request
from PIL import Image
from pydantic import BaseModel, Field
from torch import nn

from database import ask_database, change_database
from load_data import FOLDER
from network_from_scratch import chocolate_parcels
from parcel_photos import PHOTOS, open_photo
from photo_check import load_photo_check

router = APIRouter()
TICKET_PHOTOS = FOLDER / "data" / "ticket-photos"
TICKET_PHOTOS.mkdir(exist_ok=True)
BIGGEST_PHOTO = 15_000_000  # bytes. A phone photo has about 3 to 8 million


# ---------- The network lab ----------

class Lab(BaseModel):
    """The settings that the page sends us."""

    neurons: int = Field(8, ge=1, le=16)
    activation: Literal["sigmoid", "tanh", "ReLU"] = "sigmoid"
    optimizer: Literal["SGD", "Adam"] = "SGD"
    start: int = Field(1, ge=0, le=1000)


ACTIVATIONS = {"sigmoid": nn.Sigmoid, "tanh": nn.Tanh, "ReLU": nn.ReLU}
STEPS = {"sigmoid": 3.0, "tanh": 0.8, "ReLU": 0.5}  # good step sizes for SGD, found by trying
ROUNDS = 3000
torch.set_num_threads(1)  # our networks are small, and one worker is the fastest for them


@router.post("/api/network")
def network_lab(lab: Lab):
    """Train a small network on the chocolate parcels, and take a picture of it from time to time."""
    x, y = [torch.tensor(part, dtype=torch.float32) for part in chocolate_parcels()]
    line = torch.linspace(-1, 1, 41)
    places = torch.cartesian_prod(line.flip(0), line).flip(1)  # every place on the map: temperature, humidity

    torch.manual_seed(lab.start)
    model = nn.Sequential(nn.Linear(2, lab.neurons), ACTIVATIONS[lab.activation](), nn.Linear(lab.neurons, 1), nn.Sigmoid())
    optimizer = (torch.optim.SGD(model.parameters(), lr=STEPS[lab.activation]) if lab.optimizer == "SGD"
                 else torch.optim.Adam(model.parameters(), lr=0.02))
    loss_function = nn.BCELoss()
    moments = set(np.unique(np.geomspace(1, ROUNDS, 45).astype(int))) | {0}
    frames = []
    for number in range(ROUNDS + 1):
        loss = loss_function(model(x[:480]), y[:480])
        if number in moments:
            with torch.no_grad():
                exam = ((model(x[480:]) > 0.5) == y[480:]).float().mean().item()
                map_ = (model(places)[:, 0] * 100).round().int().tolist()
                neurons = torch.cat([model[0].weight, model[0].bias[:, None]], dim=1).tolist()
            frames.append({"round": number, "loss": loss.item(), "exam": exam, "map": map_, "neurons": neurons})
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return {
        "parcels": [[round(a, 3), round(b, 3), int(good)] for (a, b), good in zip(x.tolist(), y[:, 0].tolist())],
        "frames": frames,
    }


# ---------- The photo check ----------

@lru_cache
def checker():
    """Loaded once, then kept in memory."""
    return load_photo_check()


async def read_photo(request):
    """The page sends the photo as it is. We check that it really is a photo, and that it is not too big."""
    data = b""
    async for piece in request.stream():
        data += piece
        if len(data) > BIGGEST_PHOTO:
            raise HTTPException(413, "This photo is too big. Please send one with less than 15 MB.")
    try:
        return open_photo(BytesIO(data))
    except (OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(400, "This file is not a photo that we can open. Please send a JPG or PNG.")


@router.post("/api/photo-check")
async def photo_check(request: Request):
    chance, places = checker().look(await read_photo(request))
    return {"damaged": chance, "places": places}


@router.get("/api/photo-examples")
def photo_examples(page: int = Query(0, ge=0)):
    """Six photos from the exam, three of each kind. The network has never learned from them."""
    chosen = []
    for name in ("damaged", "intact"):
        files = sorted((PHOTOS / "exam" / name).glob("*.jpg"))
        first = page * 3 % len(files)
        chosen.append([f"/parcels/exam/{name}/{file.name}" for file in files[first:first + 3]])
    return [address for pair in zip(*chosen) for address in pair]


# ---------- A photo for a ticket ----------

def prepare_tickets():
    """The table of Section 3 gets two new columns, once: the photo and the chance of damage."""
    columns = [column["name"] for column in ask_database("PRAGMA table_info(tickets)")]
    for name, kind in (("photo", "TEXT"), ("damaged", "REAL")):
        if name not in columns:
            change_database(f"ALTER TABLE tickets ADD COLUMN {name} {kind}")


@router.put("/api/tickets/{number}/photo")
async def add_photo(number: int, request: Request):
    if not ask_database("SELECT number FROM tickets WHERE number = ?", [number]):
        raise HTTPException(404, "This ticket does not exist")
    photo = await read_photo(request)
    photo.thumbnail((1200, 1200))
    photo.save(TICKET_PHOTOS / f"{number}.jpg", quality=88)  # we save our own copy, without the hidden data of the phone
    chance, _ = checker().look(photo)
    change_database("UPDATE tickets SET photo = ?, damaged = ? WHERE number = ?", [f"/ticket-photos/{number}.jpg", chance, number])
    return {"photo": f"/ticket-photos/{number}.jpg", "damaged": chance}
