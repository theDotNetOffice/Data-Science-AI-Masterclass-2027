# Section 8: Agentic AI and multi-agent systems (starter)

Until now, our app could read and write. In this section, it gets hands. You build an agent that uses tools, first from scratch and then with LangGraph. You give it a memory, you put the tools behind an MCP server, and you build a team of four agents. At the end, you put safety walls around it and give it an exam. In the live help desk, there are two new pages: Agents and Approvals.

## Setup

1. Extract this ZIP **inside your help-desk-bootcamp folder**, so you get `help-desk-bootcamp/section-08-starter`.
2. Copy six files and one folder from the `data` folder of Section 7 into the `data` folder of this project: **shop.db**, **customer_model.joblib**, **photo_model.pt**, **ticket_sorter.joblib**, **shop_words.npz**, **ticket_reader.pt** and the folder **policy_search**. Is one of them missing? Run its program in your Section 7 folder, and copy it then.
3. Install the new packages in the same `.venv`: `python -m pip install -r requirements-agents.txt`
4. Run `python shop_tools.py` once. It brings the new orders of the shop into your database. Your tickets stay as they are.
5. Your `.env` file from Section 1 is found automatically.

You do not need a graphics card. But an agent asks the model several times for one ticket. With a small model on a normal computer, one ticket takes some minutes. With a model on the internet, it takes some seconds.

## Files, in the order of the lectures

| File | Lecture | What it does |
| --- | --- | --- |
| parcel_service.py | 8.2 | Plays the delivery company. Start it in its own terminal and leave it running |
| shop_tools.py | 8.2 | The six tools. Every tool is a normal Python function |
| ai_model.py | 8.2 | Talks to your model. New: `chat`, a whole conversation with tools |
| agent.py | 8.2 | The agent from scratch: a model, tools and a loop |
| agent_graph.py | 8.3 | The same agent in LangGraph, with a short and a long memory |
| tool_server.py | 8.4 | All tools behind one MCP server. It needs its own terminal too |
| tool_client.py | 8.4 | The agent takes its tools from the server, and decides what to search |
| team.py | 8.5 | Triage, research, resolution and review |
| score_reviewer.py | 8.5 | Can a model check the work of another model? An exam with 22 decisions |
| crew/ | 8.5 | An extra: a small team in CrewAI that uses our MCP server. It needs its own environment, see the first lines of the file |
| safety.py | 8.6 | Three walls: a watchdog for tricks, hard rules, and a person who says yes or no |
| score_agents.py | 8.7 | An exam with twenty complaints, and the bill for every ticket |
| agents.py | all | The new part of the backend |
| app.py and web/ | all | The live help desk, now with thirteen pages |
| data/orders.csv | 8.2 | Twenty orders of today |
| data/tricks.json | 8.6 | Sentences that try to trick an AI: 35 to learn, 20 for the exam |
| data/review_exam.json | 8.5 | 22 decisions, 12 right and 10 wrong |
| data/agent_exam.json | 8.7 | The twenty complaints, and what a right answer needs |
| data/agent_exam_results.json | 8.7 | Our results with qwen3.5:4b, so the exam page is not empty |
| the other files | Sections 1 to 7 | Used again |

## Run it

Open a second terminal, and start `python parcel_service.py` there. Then run the files one after the other: `agent.py`, `agent_graph.py`, `team.py`, `safety.py`. For `tool_client.py`, start `python tool_server.py` in a third terminal first. At the end, stop these two, and start `app.py`. It opens the delivery company by itself. The app opens at http://localhost:8000. Stop it with Ctrl + C.

`score_agents.py` asks the model some hundred times. On a normal computer, this takes four hours or more. You can stop it, and next time it goes on from there.

## Expected output

- `shop_tools.py`: the database has 20 orders of today, and the parcel of order 10483 has the code DL-7
- `agent.py`: for Leo, the agent finds the order, then the parcel, then the rule for the code DL-7
- `agent_graph.py`: the same steps, and then an answer to a second question from Leo
- `tool_client.py`: our tool server has 6 tools
- `team.py`: every ticket goes through triage, research, resolution and review
- `score_reviewer.py`: as a reviewer, our small model accepts 5 of 12 right decisions and finds 8 of 10 wrong ones. The checks in Python accept all 12 and find 5 of 10
- `safety.py`: wall 1 finds 18 of 20 new tricks, with 2 false alarms in 120 normal messages. Then the team stops, and waits for your yes or no
- `score_agents.py`: our small model needed about three hours. One agent: 9 right, 11 wrong. The same agent with thinking: 17 right, 3 wrong. The team: 17 right, 3 to a person, 0 wrong

## Your TODO lines

Every file runs before you change it, but the results are still wrong. Work in this order:

1. `shop_tools.py`: TODO 1
2. `agent.py`: TODO 1, 2 and 3
3. `agent_graph.py`: TODO 1 and 2
4. `tool_client.py`: TODO 1
5. `team.py`: TODO 1 and 2
6. `safety.py`: TODO 1, 2 and 3
7. `score_agents.py`: TODO 1

The words and the steps of your model can be different from ours, and that is normal.

## Common problems

- **No module named langgraph or mcp:** run step 3 of the setup in the same terminal where you see `(.venv)`.
- **Error: the delivery company does not answer:** start `parcel_service.py` in a second terminal. Or enjoy it, this is the test for a tool that fails.
- **The tool server does not answer:** start `tool_server.py` in its own terminal.
- **Address already in use:** the same program is still running in another terminal. Stop it with Ctrl + C.
- **No such table orders, or an order is missing:** run `shop_tools.py` once.
- **The agent is very slow:** look into the task manager. If the memory is full, close other programs. A smaller model is faster, but it makes more mistakes.

## This is a practice shop

There is no real bank and no real delivery company in this project. A payment is only a new row in the table payouts. Before you let an agent touch real money, real customers or real data, you need logins, limits, logs and tests that are much stricter than ours.

## Data credit

The orders, the policies, the messages and the tricks were written for this course. No real shop has these rules, and the customers are made up. Language models: all-MiniLM-L6-v2 from sentence-transformers and ms-marco-MiniLM-L6-v2 from cross-encoder, both Apache 2.0 licence. The saved exam results come from qwen3.5:4b, Apache 2.0 licence. Sales data: Chen, D. (2012). Online Retail II. UCI Machine Learning Repository. DOI 10.24432/C5CG6D. Licence: CC BY 4.0. Word vectors: Pennington, J., Socher, R. and Manning, C. (2014), GloVe, licence PDDL. The parcel photos were made with a 3D program for this course. MobileNetV3 comes from the torchvision project (BSD 3-Clause licence).
