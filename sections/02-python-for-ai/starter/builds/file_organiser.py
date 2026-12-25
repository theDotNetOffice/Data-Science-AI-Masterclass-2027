"""Small build 2: a file organiser that sorts files into folders by type.

It only works inside the practice folder that it creates next to this file.
"""
from pathlib import Path

PRACTICE = Path(__file__).resolve().parent / "practice-files"
FOLDERS = {".jpg": "pictures", ".png": "pictures", ".pdf": "documents", ".txt": "documents", ".csv": "data"}
SAMPLES = ["cup.jpg", "box.png", "invoice.pdf", "notes.txt", "orders.csv", "song.mp3"]


def make_practice_files():
    PRACTICE.mkdir(exist_ok=True)
    for name in SAMPLES:
        (PRACTICE / name).write_text("practice file", encoding="utf-8")


def organise(folder):
    """Move every file into a folder for its type. Return how many moved."""
    moved = 0
    for file in sorted(folder.iterdir()):
        if not file.is_file():
            continue
        # TODO 1: choose the target folder from FOLDERS ("other" if the type is unknown)
        # TODO 2: create it, move the file there and count it
        pass
    return moved


if __name__ == "__main__":
    make_practice_files()
    print("Moved:", organise(PRACTICE))
