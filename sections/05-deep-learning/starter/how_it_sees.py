"""Lecture 5.3: a photo is a table of numbers, and a filter is a small window that slides over it."""
import numpy as np
from PIL import Image

from load_data import FOLDER
from parcel_photos import PHOTOS, open_photo

# Nine numbers. The window reacts when the left side and the right side are different: an edge.
UPRIGHT_EDGES = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]])


def slide(photo, window):
    """Lay the window on every place of the photo, multiply, add up, and write one number down."""
    height, width = photo.shape
    result = np.zeros((height - 2, width - 2))
    for row in range(height - 2):
        for column in range(width - 2):
            result[row, column] = 0  # TODO 1: cut 3 x 3 numbers out of the photo, multiply with the window, and add up
    return result


def main():
    file = sorted((PHOTOS / "learn" / "damaged").iterdir())[0]
    photo = open_photo(file)
    numbers = np.asarray(photo)
    print(f"{file.name}: {numbers.shape[0]} x {numbers.shape[1]} points, {numbers.shape[2]} colours")
    print(f"That is {numbers.size:,} numbers in one small photo")

    gray = np.asarray(photo.convert("L"), dtype=float)
    print("\nFive rows and eight columns at the left side of the parcel, 0 is black and 255 is white:")
    print(gray[96:101, 35:43].astype(int))
    print("The window on the first three columns:", int(np.sum(gray[96:99, 35:38] * UPRIGHT_EDGES)))
    print("The window on the edge:", int(np.sum(gray[96:99, 37:40] * UPRIGHT_EDGES)))

    edges = np.abs(slide(gray, UPRIGHT_EDGES)) + np.abs(slide(gray, UPRIGHT_EDGES.T))
    picture = np.clip(edges, 0, 255).astype(np.uint8)
    Image.fromarray(picture).save(FOLDER / "outputs" / "edges.png")
    print("\nSaved outputs/edges.png")


if __name__ == "__main__":
    main()
