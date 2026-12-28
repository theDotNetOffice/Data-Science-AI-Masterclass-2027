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
| sections/04-machine-learning/completed | The help desk with customer predictions, a customer map and a model lab |
| sections/04-machine-learning/starter | The same project with TODO lines to fill in |
| sections/04-machine-learning/exercises | The practice notebook, the customer table and the house prices of assignment 2 |
| sections/05-deep-learning/completed | The help desk with a network lab, a photo check and 900 parcel photos |
| sections/05-deep-learning/starter | The same project with TODO lines to fill in. Copy data/parcels from the completed project |
| sections/05-deep-learning/exercises | The practice notebook with a small build for handwritten numbers |
| sections/06-nlp/completed | The help desk that sorts its tickets, with a Text lab. Copy data/parcels from section 5 |
| sections/06-nlp/starter | The same project with TODO lines to fill in. Copy data/parcels from section 5 |
| sections/06-nlp/exercises | The practice notebook, and the text messages for the spam filter of assignment 3 |
| sections/07-generative-ai-rag/completed | The help desk that knows the rules of the shop, with an AI lab and a Policies page. Copy data/parcels from section 5 |
| sections/07-generative-ai-rag/starter | The same project with TODO lines to fill in. Copy data/parcels from section 5 |
| sections/07-generative-ai-rag/exercises | The practice notebook, an old policy for the bug hunt, and the bike shop files for assignment 4 |
| sections/08-agentic-ai/completed | The help desk with a team of agents, safety walls and an Approvals page. Copy data/parcels from section 5 |
| sections/08-agentic-ai/starter | The same project with TODO lines to fill in. Copy data/parcels from section 5 |
| sections/08-agentic-ai/exercises | The practice notebook |
| sections/09-production/completed | The finished help desk: a page for customers, a page for the staff, Docker, tests and a drift watch |
| sections/09-production/starter | The same project with TODO lines to fill in. Copy models and data/exam from the completed project |
| sections/09-production/exercises | The practice notebook, and a broken deployment to repair |
| sections/10-portfolio/completed | The final app, a second desk for a college, and new_desk.py, which builds a desk for your own business |
| sections/10-portfolio/capstone-template | A README and a plan for a demo video |

The reply in the picture is an example. Your model will use its own words.

Each new section adds its own folder, and the app grows with it. This is the Sales page of section 3:

![The Sales page in section 3](sections/03-data-statistics-maths/sales-page.png)

Section 3 needs the sales data first. See sections/03-data-statistics-maths/DATA.md. Then run `make_database.py` once, `sales_charts.py` once, and `app.py`.

Section 4 predicts who will buy again. This is its Customers page:

![The Customers page in section 4](sections/04-machine-learning/customers-page.png)

It uses the same `data/shop.db` as section 3. Install `sections/04-machine-learning/completed/requirements-ml.txt`, run `choose_model.py` once, and then `app.py`.

Section 5 lets the app look at photos. This is its Photo check page:

![The Photo check page in section 5](sections/05-deep-learning/photo-check-page.png)

It needs `data/shop.db` and `data/customer_model.joblib` from section 4. Install `sections/05-deep-learning/completed/requirements-dl.txt`, run `photo_check.py` once, and then `app.py`. The parcel photos were made with a 3D program, so there are no private photos in this repo.

Section 6 teaches the app to read. This is the attention page of its Text lab:

![The attention page in section 6](sections/06-nlp/attention-page.png)

It needs `shop.db`, `customer_model.joblib` and `photo_model.pt` from the data folder of section 5. Install `sections/06-nlp/completed/requirements-nlp.txt`, run `ticket_sorter.py`, `word_vectors.py` and `ticket_reader.py` once, and then `app.py`. The tickets were written for this course, so there are no private messages in this repo.

Section 7 lets the app read the rules of the shop. Every draft shows its sources, and this page tests four ways to search:

![The exam of the policy search in section 7](sections/07-generative-ai-rag/policy-exam-page.png)

It needs six files from the data folder of section 6, the README of section 7 names them. Install `sections/07-generative-ai-rag/completed/requirements-rag.txt`, run `policy_search.py` and `better_search.py` once, and then `app.py`. The policies are made up, no real shop has these rules.

In section 8, agents use tools, and a person decides about money. This page shows the exam with twenty complaints:

![The exam of the agents in section 8](sections/08-agentic-ai/agents-exam-page.png)

It needs the data files of section 7, the README of section 8 names them. Install `sections/08-agentic-ai/completed/requirements-agents.txt`, start `parcel_service.py` in a second terminal, run `agent.py`, `agent_graph.py`, `team.py` and `safety.py`, and then `app.py`. The orders and the customers are made up.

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
- Word vectors in section 6: GloVe by J. Pennington, R. Socher and C. Manning, PDDL. Language models: all-MiniLM-L6-v2 and, in section 7, ms-marco-MiniLM-L6-v2, both Apache 2.0. Text messages of assignment 3: SMS Spam Collection by T. Almeida and J. Hidalgo, UCI Machine Learning Repository, CC BY 4.0, changed: copies, messages for adults, phone numbers and addresses were removed.
- `.env` holds your key. It is in `.gitignore` and must never be committed.
- Tested on Python 3.12 and 3.14.

© DotNet Office. All rights reserved.

Section 9 is the finished product. It runs without PyTorch, needs about 340 MB of memory, and starts in a few seconds. This is the page for customers:

![The page for customers in section 9](sections/09-production/customer-page.png)

Install `sections/09-production/completed/requirements-work.txt`, copy `.env.example` to `.env`, and run `app.py`. Or start it in a box with `docker compose up --build`. The workflow in `.github/workflows/section-09.yml` tests every change on Linux, Windows and macOS.

Section 10 turns the app into a desk for another business: write a few files, and run `python new_desk.py businesses/college` in `sections/10-portfolio/completed`. The college is made up.
