# Section 3: Data, statistics and maths (starter)

You clean one million real sales rows, put them into a database, ask questions with SQL, draw charts, and find products that belong together. The live help desk gets a memory, a Sales page and an order lookup.

## Setup

1. Extract this ZIP **inside your help-desk-bootcamp folder**, so you get `help-desk-bootcamp/section-03-starter`.
2. Copy **Online-Retail-Dataset.zip** into the `data` folder of this project. Do **not** extract it. The code reads it directly.
3. Keep using the same `.venv`. NumPy, Pandas, Matplotlib and Seaborn are there since Section 1, FastAPI since lecture 2.5. If one is missing, run `python -m pip install -r requirements.txt -r requirements-app.txt` in this folder.
4. Your `.env` file from Section 1 is found automatically.

## Files, in the order of the lectures

| File | Lecture | What it does |
| --- | --- | --- |
| clean_sales.py | 3.1 | Reads the sales data, finds five problems and returns clean tables |
| make_database.py | 3.2 | Writes the clean tables into `data/shop.db`. Run it once |
| database.py | 3.2 | Small helpers: ask the database, change it, find an order |
| sales_questions.py | 3.2 | Five questions, answered with SQL |
| sales_charts.py | 3.3 | Three charts, saved in `outputs` |
| sales_facts.py | 3.4 | Mean, median, spread, chance, correlation and a test for luck |
| vectors.py | 3.5 | Similar products and gradient descent |
| app.py and web/ | 3.2 to 3.5 | The live help desk with three pages |
| ticket.py, first_reply.py, load_data.py, ai_model.py | Sections 1 and 2 | Used again, with small changes marked "New in 3.2" |

## Run it

Run the files one after the other: `clean_sales.py`, `make_database.py`, `sales_questions.py`, `sales_charts.py`, `sales_facts.py`, `vectors.py`, and then `app.py`. The database file needs about 120 MB.

## Expected output

- `clean_sales.py`: 1,067,371 rows at the start, 1,003,214 clean sales rows, 17,914 return rows, shop total 19,642,692.15
- `sales_questions.py`: order 536365 has seven lines
- `sales_facts.py`: mean £497.08, median £301.23, p-values 0.7720 and 0.0002
- `vectors.py`: the closest product to the white hanging heart is the red one, with 0.60

## Your TODO lines

Every file runs before you change it, but the numbers are still wrong or missing. Work in this order:

1. `clean_sales.py`: TODO 1 to 3
2. `sales_questions.py`: TODO 1 and 2
3. `sales_facts.py`: TODO 1 and 2
4. `vectors.py`: TODO 1 and 2
5. `app.py`: TODO 1

Run `make_database.py` after step 1.

The times of the race in `clean_sales.py` are different on every computer.

## Common problems

- **Please copy Online-Retail-Dataset.zip into the data folder:** the file is missing, or it was extracted. Copy the ZIP itself.
- **no such table: sales:** run `make_database.py` first.
- **There is no database yet:** the same, run `make_database.py` once.
- **database is locked:** stop the live app with Ctrl + C, then run `make_database.py` again.
- **The heat map on the Sales page is missing:** run `sales_charts.py` once.
- **I want to start again with empty tickets:** stop the app, delete `data/shop.db` and run `make_database.py`.

## Data credit

Sales data: Chen, D. (2012). Online Retail II. UCI Machine Learning Repository. DOI 10.24432/C5CG6D. Licence: CC BY 4.0. It was changed from Excel to CSV, no value was changed. The five orders and the messages of the help desk are made up.
