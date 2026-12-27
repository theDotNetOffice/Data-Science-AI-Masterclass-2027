# Section 7: Generative AI and RAG (starter)

A language model writes well, but it does not know the rules of our shop. In this section, you see how it writes, you give it clear orders, and you let it read our policies. In the live help desk, every draft shows its sources, and there are two new pages: AI lab and Policies.

## Setup

1. Extract this ZIP **inside your help-desk-bootcamp folder**, so you get `help-desk-bootcamp/section-07-starter`.
2. Copy six files from the `data` folder of Section 6 into the `data` folder of this project: **shop.db**, **customer_model.joblib**, **photo_model.pt**, **ticket_sorter.joblib**, **shop_words.npz** and **ticket_reader.pt**. Is one of them missing? Run `make_database.py`, `choose_model.py`, `photo_check.py`, `ticket_sorter.py`, `word_vectors.py` or `ticket_reader.py` in your Section 6 folder, and copy it then.
3. Install the new packages in the same `.venv`: `python -m pip install -r requirements-rag.txt`
4. Your `.env` file from Section 1 is found automatically.

You do not need a graphics card. The programs work with Ollama and with Gemini. Only the list of next words needs Ollama, because Gemini does not show it. Some lists are saved for you.

## Files, in the order of the lectures

| File | Lecture | What it does |
| --- | --- | --- |
| next_word.py | 7.1 | The list of next words, the temperature, and the tokens |
| ai_model.py | 7.2 | Talks to your model. New: rules, a fixed form, the temperature, and answers word by word |
| reply_writer.py | 7.2 | Rules, examples and a form. With `--exam`, it also tests who understands the feeling |
| policy_search.py | 7.3 | Reads the PDFs, cuts them into pieces, saves them in the vector database Chroma, and answers |
| better_search.py | 7.4 | Cuts at the headings, searches by words and by meaning, and looks a second time |
| score_answers.py | 7.5 | The exam for the search. With `--answers`, also for the answers of your model with three different prompts, with `--fresh`, ten new questions, and with `--ask`, one question with two searches and two prompts |
| lora_reader.py | 7.6 | LoRA by hand, and the same with 4 and with 2 bits |
| ai_lab.py, policies.py | all | The new part of the backend: AI lab, policy chat, search lab, exam, and better drafts |
| app.py and web/ | all | The live help desk, now with eleven pages |
| data/policies/ | 7.3 | Eight PDFs with the rules of our shop. We made them up |
| data/policy_exam.json | 7.5 | 45 questions with a rule, and five without one. It also says what a right answer needs |
| data/feelings.json | 7.2 | Twelve messages for the feeling exam |
| data/next_words.json | 7.1 | Saved lists of the model qwen3.5:4b |
| the other files | Sections 1 to 6 | Used again |

## Run it

Run the files one after the other: `next_word.py`, `reply_writer.py`, `policy_search.py`, `better_search.py`, `score_answers.py`, `lora_reader.py`. Then start `app.py`. The app opens at http://localhost:8000. Stop it with Ctrl + C.

The first run of `better_search.py` downloads the small model for the second look, about 90 MB. After that, it works offline. `lora_reader.py` needs a minute. `reply_writer.py --exam` and `score_answers.py --answers` ask your model many questions, so on a normal computer they take 10 to 30 minutes. You can stop `score_answers.py`, and next time it goes on from there.

## Expected output

- `next_word.py`: after "The cup arrived broken, and I want my", the best word is money with 54%
- `reply_writer.py`: three answers to Meera. The last one is a form with a topic, a feeling and the order number 10482
- `policy_search.py`: 9 pages, 47 pieces. The best piece for the mug is about 45 days
- `better_search.py`: 46 pieces, and the second look puts the right piece about Germany on the first place
- `score_answers.py`: the right rule is on place 1 for 87% of the questions, and in the top three for 96%
- `score_answers.py --answers`: with qwen3.5:4b, we got 4 of 20 without the policies, and 15 of 20 with each of the two prompts. The policies help a lot, but a small model still makes mistakes. A bigger model may be better, so give it the same exam
- `lora_reader.py`: only 76,038 of 22.8 million weights learn, and the exam goes from 13% to about 81%

## Your TODO lines

Every file runs before you change it, but the results are still wrong. Work in this order:

1. `next_word.py`: TODO 1
2. `reply_writer.py`: TODO 1 and 2
3. `policy_search.py`: TODO 1 and 2
4. `better_search.py`: TODO 1 and 2
5. `score_answers.py`: TODO 1
6. `lora_reader.py`: TODO 1

After a change in `policy_search.py`, run `better_search.py` and `score_answers.py` again too.

The words of your model will be different from ours, and that is normal. The numbers of LoRA can change by a few points.

## Common problems

- **No module named langchain_chroma, pypdf or rank_bm25:** run step 3 of the setup in the same terminal where you see `(.venv)`.
- **The AI model did not answer:** start Ollama, or check your `.env` file.
- **There is no policy search yet:** run `policy_search.py` and `better_search.py` once.
- **You changed a PDF, but the answers are still old:** run `policy_search.py` and `better_search.py` again. The database only knows what you put in.
- **The app says that a file is missing:** the message tells you which program to run first.

## Be careful with the answers

The app shows the source of every answer, and it warns you about a number that is not in our policies. But the model can take the wrong number from our policies, a sentence without a number can be wrong too, and a correct calculation can get a warning. So a person reads every draft before it goes out. If you use Gemini, your text goes to Google. Do not use private documents there.

## Data credit

The policies, the questions and the messages were written for this course. No real shop has these rules. Language models: all-MiniLM-L6-v2 from sentence-transformers and ms-marco-MiniLM-L6-v2 from cross-encoder, both Apache 2.0 licence. The saved word lists come from qwen3.5:4b, Apache 2.0 licence. Sales data: Chen, D. (2012). Online Retail II. UCI Machine Learning Repository. DOI 10.24432/C5CG6D. Licence: CC BY 4.0. Word vectors: Pennington, J., Socher, R. and Manning, C. (2014), GloVe, licence PDDL. The parcel photos were made with a 3D program for this course. MobileNetV3 comes from the torchvision project (BSD 3-Clause licence).
