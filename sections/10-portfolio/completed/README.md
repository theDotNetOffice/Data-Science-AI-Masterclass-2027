# The finished help desk, and your own version of it

This is the last project of the course. It is the help desk of Section 9 with the better ticket reader from the pipeline, and with one new idea: everything that belongs to one business stands in a few files. So you can build a desk for another business without changing the program.

## New in Section 10

| File | Lecture | What it does |
| --- | --- | --- |
| three_walls.py | 10.1 | What happens if a trick gets past the watchdog? Needs no language model |
| desk.json, desk.py | 10.2 | The name, the topics and the examples of our gift shop |
| new_desk.py | 10.2 | Builds a desk for another business, and tests it |
| exam_new_desk.py | 10.2 | The exam for the new ticket reader. new_desk.py starts it |
| businesses/college | 10.2 | A complete example: the desk of a made-up college |
| businesses/my-business | 10.2 | Four small files for your own business. Start here |

## Your own business, in five steps

1. Open `businesses/my-business`. Write your rules into the folder `rules`. Two hash signs start a new rule, and a rule has at most 120 words.
2. Change `desk.json`: the name, the topics, and three examples. `first_rule` is optional. Without it, the search finds the best rule.
3. Write `messages.csv`. Every topic needs at least 10 messages with the set `learn`, and 3 with the set `exam`. Write the exam first, and use other words. More messages make a better reader.
4. Write a few made-up records into `records.csv`. Every number has five or six digits.
5. Type `python new_desk.py businesses/my-business`. If something does not fit, it says STOP and tells you what to repair. Then go to the new folder `help-desk-my-business`, copy `.env.example` to `.env`, choose a password, and type `python app.py`.

Your README and your video: the templates are in Capstone-Template.zip.

Try the example first: `python new_desk.py businesses/college`

The team of agents is switched off in a new desk, because our agents only know tea cups. When you have changed the instructions in `team.py` and the tools in `shop_tools.py`, write `"team": true` into `desk.json`. The watchdog and the photo check have learned from the gift shop, too. Give them an exam before you trust them.

## Setup

1. Extract this ZIP **inside your help-desk-bootcamp folder**, so you get `help-desk-bootcamp/section-10`.
2. Install the packages in the same `.venv`: `python -m pip install -r requirements-work.txt`
3. Copy `.env.example`, name the copy `.env`, and choose your own staff password in it.
4. Type `python app.py`. The page for customers is http://localhost:8000, the page for the staff is http://localhost:8000/staff.

You can start at once, because our small models are already in the folder `models`. Do you want to pack your own? Your folder `section-08` with your trained models has to lie beside this one. Then type `python pack_models.py`. It also makes the full models, and it needs about one minute.

No language model? Write `AI_PROVIDER=none` into your `.env` file. Then you write the answers yourself on the staff page, and everything else still works.

## The other files, in the order of the lectures

| File | Lecture | What it does |
| --- | --- | --- |
| pack_models.py | 9.1 | Turns the trained models into small files, tests them again, and writes the card |
| light_models.py | 9.1 | Runs these files without PyTorch and without scikit-learn |
| policy_search.py | 9.1 | The search of Section 7, without a database |
| exam.py | 9.1 | The exam for the packed models. It needs no language model |
| app.py | 9.1 | The API and the two pages |
| web/ | 9.1 | The page for customers and the page for the staff |
| start_mlflow.py | 9.2 | Starts MLflow at http://localhost:5000 |
| find_best_sorter.py | 9.2 | Fifteen experiments with the fast ticket reader |
| tracking.py | 9.2 | Writes down what the agents do, with tokens, time and cost |
| runs.py | 9.2 | The team at work, station by station |
| Dockerfile, .dockerignore | 9.3 | The recipe for the box, and what stays outside |
| compose.yaml | 9.3 | Starts everything with one command |
| pipeline.py | 9.3 | Check the data, train, give the exam, compare, save |
| make_sorter.py | 9.3 | The recipe for the fast reader. The experiments and the pipeline use the same one |
| tests/test_desk.py | 9.3 | Fifteen small tests, without a language model |
| .github/workflows/check.yml | 9.3 | The robot: it runs the tests and builds the box after every change |
| render.yaml | 9.4 | The settings for the free plan of Render |
| watch.py | 9.4 | New words, tickets for a person, right topics, and the numbers of the agents |
| try_new_tickets.py | 9.4 | Does it help to train again? |
| data/spoiled.csv | 9.3 | The tickets after an accident in Excel |
| agent_graph.py, team.py, safety.py, shop_tools.py, ai_model.py, database.py, parcel_service.py, load_data.py, text_steps.py | Section 8 | The same as before, only without PyTorch and without the workshop |

## Run it

- **Lecture 9.2:** start `python start_mlflow.py` in a second terminal. Then run `python find_best_sorter.py`. For the agents, take the `#` away in front of `MLFLOW_TRACKING_URI` in your `.env` file, and start the app again.
- **Lecture 9.3:** `python pipeline.py --data data/spoiled.csv`, then `python pipeline.py`. The tests: `python -m pytest`. The box: `docker compose up --build`, and `docker compose down` to stop it.
- **Lecture 9.4:** `python watch.py --play` and `python try_new_tickets.py`, or the page Watch.

Docker Desktop is optional. On Windows, it wants 8 GB of memory. Everything else works without it.

## Expected output

- `pack_models.py`: the full models have the same results as in PyTorch. The small ones have a quarter of the size
- `exam.py`: readers together 82.5%, photos 89.5%, search in the first three places 91.1% with the small models and 95.6% with the full ones
- `find_best_sorter.py`: words and pairs win with 79.2% in the small exams and 68.3% in the real exam
- `pipeline.py` with the spoiled file: 17.5%, and STOP
- `pipeline.py`: 68.3% now, 68.3% before. The model from Section 9 is already in this folder
- `three_walls.py`: three times no, and three times [removed]
- `new_desk.py businesses/college`: 73.3% right, 46.7% without help, and 100.0% right when it is sure
- `python -m pytest`: 15 passed
- `watch.py --play`: ok in weeks 1 to 4, ALARM from week 5
- `try_new_tickets.py`: 30%, 30% and 67%

These are the numbers of the full models, like in the video. Are only the small ones in your folder? Then the last number of `try_new_tickets.py` is 63%, and from week 5 a few more tickets go to a person. The alarms are the same.


## Common problems

- **There is no STAFF_PASSWORD in your .env file:** the app makes one for today and prints it. Write your own into `.env`.
- **models/... is not the file that we have tested:** a file in the folder `models` has changed. Extract it again, or run `pack_models.py`.
- **I do not find your trained models:** give the path: `python pack_models.py C:/course/section-08`.
- **MLflow does not open:** wait half a minute, the first start is slow. Is the port 5000 already used? On a Mac, AirPlay uses it. Switch the AirPlay receiver off, or take another port.
- **The box does not reach Ollama:** Ollama has to run on your computer. On Linux, it also has to listen to the box: start it with `OLLAMA_HOST=0.0.0.0`.
- **Address already in use:** the app is still running in another terminal, or in Docker. Stop it first.
- **The team stops with a problem:** does your language model answer? Try `ollama list`.

## Before you go online

This is a practice shop. There is no real bank and no real delivery company in it. For real customers, you need accounts, a real database with backups, a lawyer for the privacy rules, and much more. Read the file Deployment-Checklist.pdf. If you use a model with a key, read the rules of its provider: who may use it, in which countries, and what happens to the texts.

## Data credit

The orders, the policies, the messages and the tricks were written for this course. No real shop has these rules, and the customers are made up. The parcel photos were made with a 3D program for this course. Models: all-MiniLM-L6-v2 from sentence-transformers and ms-marco-MiniLM-L6-v2 from cross-encoder, both Apache 2.0 licence, changed: our ticket reader has learned from our tickets, and all three were turned into ONNX files. MobileNetV3 comes from the torchvision project (BSD 3-Clause licence).
