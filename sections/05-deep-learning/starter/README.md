# Section 5: Deep learning and computer vision (starter)

You build a neural network with your own hands, you train networks with PyTorch, and you teach your app to look at photos. The live help desk gets two new pages, Network lab and Photo check, and customers can add a photo to a ticket.

## Setup

1. Extract this ZIP **inside your help-desk-bootcamp folder**, so you get `help-desk-bootcamp/section-05-starter`.
2. Copy three files from the `data` folder of Section 4 into the `data` folder of this project: **shop.db**, **customer_model.joblib** and **Online-Retail-Dataset.zip**. Do not extract the ZIP. Is one of the first two missing? Run `make_database.py`, and then `choose_model.py`, here once.
3. Install the two new packages in the same `.venv`: `python -m pip install -r requirements-dl.txt`. PyTorch is a big download, so give it some time.
4. Your `.env` file from Section 1 is found automatically.

You do not need a graphics card.

## Files, in the order of the lectures

| File | Lecture | What it does |
| --- | --- | --- |
| network_from_scratch.py | 5.1 | A neural network with its own backpropagation, only with NumPy |
| training.py | 5.2 | One training loop, used for every network in this course |
| network_in_pytorch.py | 5.2 | The same network in PyTorch, and a network for our customers |
| parcel_photos.py | 5.3 | Opens photos and turns them into numbers |
| how_it_sees.py | 5.3 | A photo as a table, and a filter that finds edges |
| small_cnn.py | 5.3 | A small CNN that learns from zero |
| photo_check.py | 5.4 | Transfer learning and fine-tuning. Saves the photo model |
| photos.py | 5.1 and 5.4 | The new part of the backend: network lab, photo check, photos for tickets |
| app.py and web/ | all | The live help desk, now with eight pages |
| data/parcels | 5.3 and 5.4 | 900 parcel photos: learn, check and exam |
| the other files | Sections 1 to 4 | Used again |

## Run it

Run the files one after the other: `network_from_scratch.py`, `network_in_pytorch.py`, `how_it_sees.py`, `small_cnn.py`, `photo_check.py`. Then start `app.py`. The app opens at http://localhost:8000. Stop it with Ctrl + C.

`small_cnn.py` and `photo_check.py` need a few minutes each. The first run of `photo_check.py` downloads the ready-made network, about 10 MB. After that, it works offline.

## Expected output

- `network_from_scratch.py`: the loss goes from 1.120 to 0.033, exam 99.2%
- `network_in_pytorch.py`: chocolate about 99%, customers about 74%
- `how_it_sees.py`: 150,528 numbers, 10 on the floor, 200 on the edge
- `small_cnn.py`: about 72% in the exam
- `photo_check.py`: about 84% after step 1, about 90% after fine-tuning

## Your TODO lines

Every file runs before you change it, but the results are still wrong. Work in this order:

1. `network_from_scratch.py`: TODO 1 and 2
2. `training.py`: TODO 1
3. `network_in_pytorch.py`: TODO 1
4. `how_it_sees.py`: TODO 1
5. `small_cnn.py`: TODO 1
6. `photo_check.py`: TODO 1

Before you repair `training.py`, no network can learn anything. So start with 1 and 2.

Computers round a little differently, so the results of a network can change by a few points. That is normal.

## Common problems

- **No module named torch:** run step 3 of the setup in the same terminal where you see `(.venv)`.
- **The download of the ready-made network fails:** check your internet connection and run `photo_check.py` again.
- **There is no photo model yet:** run `photo_check.py` once.
- **There is no trained model yet:** copy customer_model.joblib from Section 4, or run `choose_model.py` once.
- **A DLL error on Windows when Python loads torch:** install the free Microsoft Visual C++ Redistributable (x64), and restart the computer.
- **Training is very slow:** close other programs. The numbers on the screen move after every epoch.

## Be careful with the photo check

The network learned from computer-made pictures of parcels. With real photos it makes more mistakes. It gives a hint, and a person decides.

## Data credit

The parcel photos were made with a 3D program for this course. The chocolate parcels are made up. Sales data: Chen, D. (2012). Online Retail II. UCI Machine Learning Repository. DOI 10.24432/C5CG6D. Licence: CC BY 4.0. It was changed from Excel to CSV, no value was changed. The five orders and the messages of the help desk are made up. MobileNetV3 comes from the torchvision project (BSD 3-Clause licence) and was trained on ImageNet.
