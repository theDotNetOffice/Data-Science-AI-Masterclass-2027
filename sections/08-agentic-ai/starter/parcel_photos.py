"""Lecture 5.3: open the parcel photos, and turn them into numbers for a network."""
from PIL import Image, ImageOps
from torch.utils.data import DataLoader
from torchvision import datasets, transforms

from load_data import FOLDER

PHOTOS = FOLDER / "data" / "parcels"  # three folders: learn, check and exam. Each one has damaged and intact inside


def open_photo(file):
    """Open one photo from a file, turn it the right way up, and give it three colours: red, green and blue."""
    return ImageOps.exif_transpose(Image.open(file)).convert("RGB")


def make_numbers(size, mix=False):
    """Every photo gets the same size. While learning, we also mirror some of them and change the light a little."""
    steps = [transforms.Resize((size, size))]
    if mix:
        steps += [transforms.RandomHorizontalFlip(), transforms.ColorJitter(brightness=0.2, contrast=0.2)]
    return transforms.Compose([*steps, transforms.ToTensor()])


def load_photos(name, size, mix=False, batch=32):
    """The names of the folders are the answers: 0 is damaged, 1 is intact."""
    photos = datasets.ImageFolder(PHOTOS / name, make_numbers(size, mix))
    return DataLoader(photos, batch_size=batch, shuffle=mix)
