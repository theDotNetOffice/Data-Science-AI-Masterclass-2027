# Section 2: Python for AI (starter)

You build the first working help desk: messages become tickets, the AI model writes a first draft, and you see it all on a page in your browser.

## Setup

1. Extract this ZIP **inside your help-desk-bootcamp folder** from Section 1, so you get `help-desk-bootcamp/section-02-starter`.
2. Keep using the same `.venv`. For lecture 2.5, open a terminal in this folder and run `python -m pip install -r requirements-app.txt`. It adds two small packages, FastAPI and Uvicorn.
3. Your `.env` file from Section 1 is found automatically, because the code looks in the folders above it too.

## Files

| File | Lecture | What it does |
| --- | --- | --- |
| orders.py | 2.1 | Variables, a dictionary, a list and a loop |
| ticket.py | 2.2 | A function, the Ticket class and error handling |
| load_data.py | 2.3 | Reads orders.csv and messages.json, saves JSON |
| first_reply.py | 2.3 | Makes tickets and asks the AI model for one draft |
| parcel_service.py | 2.4 | Plays the delivery company. Start it, no need to read it |
| connect_api.py | 2.4 | One function that calls the delivery company and Ollama |
| app.py | 2.5 | The backend: FastAPI answers the page |
| web/ | 2.5 | The page: index.html, style.css and app.js, already finished |
| ai_model.py | Section 1 | Talks to Gemini or Ollama |
| data/ | 2.3 | Five sample orders and three sample messages, all made up |
| builds/ | Practice | Two small builds: an expense tracker and a file organiser |

## What to do

Watch a lecture, then fill in the TODO lines in its file. The files are not complete at the start, so some results are missing or wrong until you finish them.

## Expected output when you are done

`python orders.py` ends with `Shop total: 80.80`.

`python ticket.py` prints:

```
[new] Meera, order None
[ready] Meera, order 10482
Tom: no order number found
[needs a question] Tom, order None
```

`python first_reply.py` prints three tickets and a draft for Meera, then saves `outputs/tickets.json`. The words of the draft are different on every computer.

`python connect_api.py` needs a second terminal with `python parcel_service.py` running. It first prints the parcel of order 10483, `in transit` and `Tuesday`, and `404` for a parcel that does not exist. Then Ollama answers. With Gemini, part 3 says that nobody answers, because there is no Ollama on your computer. That is fine: watch this part in the video.

## Run the live app

Open `app.py` and press **Run**, or type `python app.py`. Your browser opens http://127.0.0.1:8000 with three tickets. Send a message, then press **Write a draft**. Stop the app with **Ctrl + C** in the terminal.

Only your own computer can open this address. The app has no sign-in yet, so do not put it on the internet.

## Common problems

- **ModuleNotFoundError:** choose the `.venv` Python at the bottom right of VS Code.
- **The AI model did not answer:** run `setup_check.py` from Section 1. With Ollama, start the app first.
- **Nobody answers at this address:** start `parcel_service.py` in a second terminal, and check that Ollama is running.
- **It takes long:** the first answer of a local model can take a minute or more.
- **The page does not open:** wait until the terminal says `Uvicorn running`, then open http://127.0.0.1:8000 yourself.
- **Port 8000 is in use:** another program, or a second copy of the app, uses that number. Stop it, or change both `8000` numbers at the end of `app.py` to `8010`.
- **My tickets are gone after a restart:** that is normal. This version keeps them in memory only.
