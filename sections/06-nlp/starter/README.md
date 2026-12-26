# Section 6: NLP, from rules to transformers (starter)

You teach your app to read. It starts with a list of words, and it ends with your own transformer. In the live help desk, every ticket gets a topic, private numbers are hidden, and there is a new page, Text lab.

## Setup

1. Extract this ZIP **inside your help-desk-bootcamp folder**, so you get `help-desk-bootcamp/section-06-starter`.
2. Copy four files from the `data` folder of Section 5 into the `data` folder of this project: **shop.db**, **customer_model.joblib**, **photo_model.pt** and **Online-Retail-Dataset.zip**. Do not extract the ZIP. Is one of the first three missing? Run `make_database.py`, `choose_model.py` or `photo_check.py` here once.
3. Install the three new packages in the same `.venv`: `python -m pip install -r requirements-nlp.txt`
4. Your `.env` file from Section 1 is found automatically.

You do not need a graphics card.

## Files, in the order of the lectures

| File | Lecture | What it does |
| --- | --- | --- |
| meaning.py | 6.1 | NLU with word lists, and NLG with a template |
| text_steps.py | 6.2 | Tokens, stop words, stems, lemmas, and regular expressions |
| ticket.py | 6.2 | Finds the order number, now with a better pattern |
| bag_of_words.py | 6.3 | Bag of words and TF-IDF by hand |
| ticket_sorter.py | 6.3 | TF-IDF and logistic regression. Saves the fast reader |
| word_vectors.py | 6.4 | Word2Vec with our product names, and GloVe for English |
| memory_networks.py | 6.4 | How long can RNN, LSTM and GRU remember? |
| attention.py | 6.5 | Attention by hand, and a look inside a real transformer |
| ticket_reader.py | 6.6 | Fine-tuning. Saves the modern reader |
| compare_readers.py | 6.6 | The exam for all readers, and the team of readers |
| texts.py | all | The new part of the backend: topics and the Text lab |
| app.py and web/ | all | The live help desk, now with nine pages |
| data/tickets.csv | 6.3 and 6.6 | 240 tickets for learning and 120 for the exam |
| data/word_vectors.npz | 6.4 | GloVe, the 20,000 most important English words |
| the other files | Sections 1 to 5 | Used again |

## Run it

Run the files one after the other: `meaning.py`, `text_steps.py`, `bag_of_words.py`, `ticket_sorter.py`, `word_vectors.py`, `memory_networks.py`, `attention.py`, `ticket_reader.py`, `compare_readers.py`. Then start `app.py`. The app opens at http://localhost:8000. Stop it with Ctrl + C.

`memory_networks.py` and `ticket_reader.py` need a minute or two. The first run of `attention.py` downloads the small language model, about 90 MB. After that, it works offline. `compare_readers.py --big` also asks your AI model from the `.env` file. That is 120 questions, so on a normal computer it takes a while. You can stop it, and next time it goes on from there.

## Expected output

- `meaning.py`: Meera is damaged and calm, Leo is delivery and upset, and Ben is happy. Of course he is not
- `text_steps.py`: stems like arriv, lemmas like arrive, order numbers 10483 and 10482
- `ticket_sorter.py`: 500 words, 65.8% in the exam
- `word_vectors.py`: blue is close to pink, green and red. king - man + woman = queen
- `memory_networks.py`: with 100 words, the RNN only guesses
- `attention.py`: the word it looks at cup with 78%
- `ticket_reader.py`: about 78% after step 1, about 83% after fine-tuning
- `compare_readers.py`: rules 47.5%, TF-IDF 65.8%, transformer about 83%

## Your TODO lines

Every file runs before you change it, but the results are still wrong. Work in this order:

1. `meaning.py`: TODO 1
2. `text_steps.py`: TODO 1 and 2
3. `bag_of_words.py`: TODO 1
4. `ticket_sorter.py`: TODO 1
5. `word_vectors.py`: TODO 1
6. `attention.py`: TODO 1
7. `ticket_reader.py`: TODO 1
8. `compare_readers.py`: TODO 1

There is nothing to repair in `memory_networks.py`. Just run it.

Computers round a little differently, so the results of a network can change by a few points. That is normal.

## Common problems

- **No module named transformers, nltk or simplemma:** run step 3 of the setup in the same terminal where you see `(.venv)`.
- **The download of the language model fails:** check your internet connection and run `attention.py` again.
- **A warning about symlinks on Windows:** you can ignore it. The model works.
- **The app says that a file is missing:** the message tells you which program to run first.
- **The big model gives no answer:** start Ollama, or check your `.env` file. The first three readers do not need it.

## Be careful with the topics

Our exam says that about one ticket in six gets the wrong topic. So the app shows how sure it is, and it sends the hard tickets to a person. Card numbers and e-mail addresses are hidden with a pattern. A pattern can miss something, so never ask customers for a card number in a message.

## Data credit

The 360 tickets were written for this course, they are not from real customers. Word vectors: Pennington, J., Socher, R. and Manning, C. (2014), GloVe: Global Vectors for Word Representation, 50 numbers for each word, licence PDDL. Only the 20,000 most used words are included, without website names and without the rudest words. Language model: all-MiniLM-L6-v2 from sentence-transformers, Apache 2.0 licence. Sales data: Chen, D. (2012). Online Retail II. UCI Machine Learning Repository. DOI 10.24432/C5CG6D. Licence: CC BY 4.0. It was changed from Excel to CSV, no value was changed. The parcel photos were made with a 3D program for this course. MobileNetV3 comes from the torchvision project (BSD 3-Clause licence).
