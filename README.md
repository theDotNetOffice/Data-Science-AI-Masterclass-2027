# Data Science & AI Masterclass 2027

Code for the DotNet Office bootcamp: 10 sections that build one real app, an AI customer support desk for an online shop.

![The help desk in section 2](sections/02-python-for-ai/help-desk-page.png)

## What is here

| Folder | What it holds |
| --- | --- |
| sections/01-start-here | The setup check and a first notebook |
| sections/02-python-for-ai/completed | The first live help desk: an HTML page with a FastAPI backend |
| sections/02-python-for-ai/starter | The same project with TODO lines to fill in |
| sections/02-python-for-ai/exercises | The practice notebook and its data |
| sections/03-data-statistics-maths/completed | The help desk with a database, a Sales page and an order lookup |
| sections/03-data-statistics-maths/starter | The same project with TODO lines to fill in |
| sections/03-data-statistics-maths/exercises | The practice notebook and a small sample of the sales data |

The reply in the picture is an example. Your model will use its own words.

Each new section adds its own folder, and the app grows with it. This is the Sales page of section 3:

![The Sales page in section 3](sections/03-data-statistics-maths/sales-page.png)

Section 3 needs the sales data first. See sections/03-data-statistics-maths/DATA.md. Then run `make_database.py` once, `sales_charts.py` once, and `app.py`.

## Run the live app

You need Python 3.12 or newer, and either a free Gemini key or Ollama with the model `qwen3.5:4b`.

Windows:

```
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r sections/02-python-for-ai/completed/requirements-app.txt
copy .env.example .env
.venv\Scripts\python sections/02-python-for-ai/completed/app.py
```

Mac or Linux:

```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r sections/02-python-for-ai/completed/requirements-app.txt
cp .env.example .env
.venv/bin/python sections/02-python-for-ai/completed/app.py
```

Choose Gemini or Ollama in `.env` before you press **Write a draft**. The app opens at http://127.0.0.1:8000. It has no sign-in yet, so keep it on your own computer.

## Good to know

- The help desk customers, their orders and messages are made up. The sales data is real: Online Retail II by D. Chen, UCI Machine Learning Repository, CC BY 4.0.
- `.env` holds your key. It is in `.gitignore` and must never be committed.
- Tested on Python 3.12 and 3.14.

© DotNet Office. All rights reserved.
