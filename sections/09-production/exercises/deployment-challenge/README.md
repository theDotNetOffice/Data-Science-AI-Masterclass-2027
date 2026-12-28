# Challenge: repair a broken deployment

A colleague has packed a small help desk into a box. On their own computer, everything worked. In the box, nothing works, and then they went on holiday.

There are **five mistakes**. All of them happen in real life. There is no mistake in `app.py`, and none in `data/rules.json`. Look at `requirements.txt`, `Dockerfile`, `.dockerignore` and `compose.yaml`.

1. Read the four files, and think about each line: who needs it, and what happens without it?
2. Change something, and run `python check.py`. It needs no Docker. It only says which of the five points are still wrong.
3. When it says **The box is ready**, and you have Docker: `docker compose up --build`. Then open http://localhost:8080/health. You should see `{"status":"ok","rules":3}`.

You need the packages of Section 9. If you get stuck, wait one day, and then look into the solution.
