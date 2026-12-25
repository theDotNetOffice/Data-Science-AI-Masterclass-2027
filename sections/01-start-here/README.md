# Help desk bootcamp: setup check

This small project proves that your laptop is ready for the course. The full steps are in Setup-Guide.pdf.

## Files

| File | What it is for |
| --- | --- |
| setup_check.py | Checks Python, the packages, your computer, the data and the AI model |
| ai_model.py | The one function that talks to the AI model you chose |
| first_notebook.ipynb | Your first Jupyter notebook, with five sample orders |
| requirements.txt | The packages for sections 1 to 4, with fixed versions |
| .env.example | A template for your private settings |
| data/sample_orders.csv | Five made-up orders from our practice shop |

## Quick start in VS Code

1. Open this folder in VS Code.
2. Open the Command Palette (Ctrl+Shift+P, or Cmd+Shift+P on a Mac) and run **Python: Create Environment**. Choose **Venv**, then Python 3.14, then tick **requirements.txt**.
3. Copy `.env.example`, name the copy `.env`, and choose Gemini or Ollama in it.
4. Open `setup_check.py` and press the Run button.

## Quick start in a terminal

Windows:

```
py -V:3.14 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\python setup_check.py
```

Mac or Linux:

```
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
.venv/bin/python setup_check.py
```

## What you should see

Five lines that start with `[OK ]`, then `You are ready for Section 2.` The version numbers, memory and the model's greeting will differ on your computer. The same report is saved in `outputs/setup_report.txt`.

## Keep your key private

Your `.env` file holds your key. Do not share it, and do not include it when you zip or send this folder. The report file never contains the key.
