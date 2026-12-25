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

The reply in the picture is an example. Your model will use its own words.

Each new section adds its own folder, and the app grows with it.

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

- The customers, orders and messages are made up.
- `.env` holds your key. It is in `.gitignore` and must never be committed.
- Tested on Python 3.12 and 3.14.

© DotNet Office. All rights reserved.
