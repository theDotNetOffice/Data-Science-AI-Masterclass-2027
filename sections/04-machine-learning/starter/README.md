# Section 4: Machine learning (starter)

Which customers will buy again? You turn one million sales rows into a table of facts, train seven models, test them in a fair way, and find customer groups. The live help desk gets three new pages: Customers, Map and Model lab.

## Setup

1. Extract this ZIP **inside your help-desk-bootcamp folder**, so you get `help-desk-bootcamp/section-04-starter`.
2. Copy two files from the `data` folder of Section 3 into the `data` folder of this project: **shop.db** and **Online-Retail-Dataset.zip**. Do not extract the ZIP. No shop.db? Run `make_database.py` here once.
3. Install the two new packages in the same `.venv`: `python -m pip install -r requirements-ml.txt`. XGBoost is a big download, so give it a few minutes.
4. Your `.env` file from Section 1 is found automatically.

## Files, in the order of the lectures

| File | Lecture | What it does |
| --- | --- | --- |
| customer_features.py | 4.1 | One row of facts for every customer, and the answer: came back, yes or no |
| first_models.py | 4.2 | Linear regression for the money, logistic regression for yes or no |
| trees.py | 4.3 | A small tree, trees with different depth, random forest and XGBoost |
| choose_model.py | 4.4 | Seven models, a fair test, better settings, the final exam. Saves the winner |
| customer_groups.py | 4.5 | K-Means groups, and PCA for a flat map |
| customers.py | 4.4 and 4.5 | The new part of the backend: customers, map and model lab |
| app.py and web/ | all | The live help desk, now with six pages |
| the other files | Sections 1 to 3 | Used again. `find_order` in database.py now also returns the customer |

## Run it

Run the files one after the other: `customer_features.py`, `first_models.py`, `trees.py`, `choose_model.py`, `customer_groups.py`, and then `app.py`. The app opens at http://localhost:8000. Stop it with Ctrl + C.

## Expected output

- `customer_features.py`: 5,256 customers, 43.6% came back, always say no is right for 56.5%
- `first_models.py`: average mistake £332, logistic regression 73.5%
- `trees.py`: no limit gives 100.0% in training and 66.1% in the exam, random forest 75.0%, XGBoost 75.2%
- `choose_model.py`: XGBoost is first with 73.1%, after tuning 73.3%, final exam 75.6%
- `customer_groups.py`: four groups, 95% of the picture is left

## Your TODO lines

Every file runs before you change it, but the results are still wrong. Work in this order:

1. `customer_features.py`: TODO 1 to 3
2. `first_models.py`: TODO 1
3. `trees.py`: TODO 1
4. `choose_model.py`: TODO 1 and 2
5. `customer_groups.py`: TODO 1

Before TODO 1, the model can look into the future, and its score is much too good. That is data leakage.

Times in seconds are different on every computer. The last digit of a score can be different with other package versions.

## Common problems

- **No module named sklearn or xgboost:** run step 3 of the setup in the same terminal where you see `(.venv)`.
- **no such table: sales:** the file `data/shop.db` is missing. Copy it from Section 3, or run `make_database.py`.
- **There is no trained model yet:** run `choose_model.py` once.
- **The page does not open:** look for red text in the terminal. If port 8000 is busy, stop the old app with Ctrl + C.
- **XGBoost Library could not be loaded on a Mac:** install OpenMP with `brew install libomp`.

## Data credit

Sales data: Chen, D. (2012). Online Retail II. UCI Machine Learning Repository. DOI 10.24432/C5CG6D. Licence: CC BY 4.0. It was changed from Excel to CSV, no value was changed. The five orders and the messages of the help desk are made up.
