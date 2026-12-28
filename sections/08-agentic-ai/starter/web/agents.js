// New in Section 8: watch the agents, try the tools, read the memory and the exam, and say yes or no.
for (const button of document.querySelectorAll("#agent-page .tabs button")) {
  button.onclick = () => {
    openTab(find("agent-page"), button.dataset.tab);
    ({ watch: showTickets, tools: showTools, notes: showNotes, score: showScore })[button.dataset.tab]();
  };
}
document.querySelector('[data-page="agent-page"]').addEventListener("click", () => showTickets());
document.querySelector('[data-page="approval-page"]').addEventListener("click", () => showApprovals());

const stationNames = { triage: "Triage", research: "Research", resolution: "Resolution", review: "Review", act: "Act" };
const problemNames = { broken: "Broken", wrong_or_missing: "Wrong or missing", not_wanted: "Not wanted", other: "Something else" };
const actionNames = {
  answer: "answer", ask_customer: "ask the customer", pay_back: "pay back", send_new_item: "send a new item", hand_to_person: "give it to a person",
};
const exactPounds = (amount) => `£${amount.toFixed(2)}`;
const factsText = (facts) => Object.entries(facts).map(([name, value]) => `${name}: ${value}`).join(", ");

// ---------- 1. Watch them work ----------

let chosenTicket = null;

async function showTickets() {
  const tickets = await callApi("/api/tickets");
  if (!tickets.some((ticket) => ticket.number === chosenTicket)) chosenTicket = tickets.at(-1)?.number;
  find("agent-tickets").replaceChildren(...tickets.reverse().slice(0, 8).map((ticket) => {
    const button = makeBox("button", ticket.number === chosenTicket ? "active" : "", "");
    button.append(makeBox("b", "", ticket.customer + (ticket.photo ? " (photo)" : "")), makeBox("span", "", ticket.message));
    button.onclick = () => {
      chosenTicket = ticket.number;
      for (const one of find("agent-tickets").children) one.classList.toggle("active", one === button);
    };
    return button;
  }));
}

find("company").onchange = (event) => callApi(`/api/agents/company/${event.target.checked}`, "POST");

function drawStations(way, current) {
  const names = way === "team" ? Object.keys(stationNames) : ["think", "act"];
  find("stations").replaceChildren(...names.map((name) =>
    makeBox("span", name === current ? "active" : "", stationNames[way === "team" ? name : ""] || (name === "think" ? "Think" : "Use a tool"))));
}

// One event becomes one card. The text always goes in as text, so a message can never put HTML into our page.
function stepCard(event, way) {
  const card = (kind, title, text) => {
    const box = makeBox("div", `step-card ${kind}`);
    box.append(makeBox("b", "", title), makeBox("p", "", text));
    return box;
  };
  switch (event.kind) {
    case "triage": return card("plan", "Triage", `Topic: ${event.topic}, ${careful(event.chance)} sure. Order: ${event.order_id ?? "not known"}.`);
    case "call": return card("call", `Uses ${event.name}`, factsText(event.facts));
    case "result": return card(event.text.startsWith("Error") ? "result bad" : "result", "Result", event.text);
    case "text": return way === "team" ? null : card("reply", "Answer", event.text);
    case "decision": return card("plan", `Resolution: ${actionNames[event.action]}${["pay_back", "send_new_item"].includes(event.action) ? `, ${event.pieces} x` : ""}`, `${problemNames[event.about]}. ${event.reason}`);
    case "review": return card(event.ok ? "plan good" : "plan bad", `Review: ${event.ok ? "this is fine" : "please try again"}`, event.ok ? "" : event.problem);
    case "waiting": return card("wait", "Waiting for a person", `${actionNames[event.action]}, order ${event.order_id}, ${event.pieces} x. Open the page Approvals.`);
    case "person": return card("wait", "A person", event.answer === "yes" ? "said yes" : "said no");
    case "act": return card(event.text.startsWith("Error") ? "result bad" : "result", "Done", event.text.replace("Done. ", ""));
    case "stopped": return card("result bad", "Wall 1 has stopped this message", event.sentences.join(" "));
    case "customer": return card("customer", "The customer writes again", event.text);
    case "reply": return way === "team" || event.action === "hand_to_person" ? card("reply", "Reply to the customer", event.text) : null;
    case "problem": return card("result bad", "Problem", event.text);
    default: return null;
  }
}

let shownRun = null;

async function watchRun(number) {
  shownRun = number;
  find("agent-steps").replaceChildren();
  find("again-form").hidden = true;
  const working = makeBox("p", "thinking", "The model is thinking");
  let shown = 0;
  while (shownRun === number) {
    const run = await callApi(`/api/agents/runs/${number}`);
    for (const event of run.events.slice(shown)) {
      const card = stepCard(event, run.way);
      if (card) find("agent-steps").append(card);
    }
    shown = run.events.length;
    const last = run.events.findLast((event) => event.station)?.station;
    drawStations(run.way, run.status === "working" ? (run.way === "team" ? last || "triage" : "think") : "");
    if (run.status === "working") {
      find("agent-steps").append(working);
    } else {
      working.remove();
      drawBill(run.events);
      find("again-form").hidden = !(run.way === "one agent" && run.status === "done");
      find("start-agent").disabled = false;
      showWaiting();
      return;
    }
    working.scrollIntoView({ block: "nearest" });
    await new Promise((resolve) => setTimeout(resolve, 700));
  }
}

function drawBill(events) {
  const sum = (kind, name) => events.filter((event) => event.kind === kind).reduce((total, event) => total + event[name], 0);
  const calls = events.filter((event) => event.kind === "call").length;
  find("agent-steps").querySelector(".bill")?.remove();
  find("agent-steps").append(makeBox("p", "bill hint",
    `${calls} tool calls, ${sum("tokens", "read").toLocaleString("en")} tokens read, ${sum("tokens", "written").toLocaleString("en")} written, ${Math.round(sum("time", "seconds"))} seconds`));
}

find("start-agent").onclick = async () => {
  find("agent-error").textContent = "";
  find("start-agent").disabled = true;
  find("agent-steps").replaceChildren();
  find("again-form").hidden = true;
  const way = document.querySelector('input[name="way"]:checked').value;
  try {
    const { number } = await callApi("/api/agents/runs", "POST", { ticket: chosenTicket, way, walls: find("walls").checked });
    await watchRun(number);
  } catch (error) {
    find("agent-error").textContent = explain(error);
    find("start-agent").disabled = false;
  }
};

find("again-form").onsubmit = async (event) => {
  event.preventDefault();
  try {
    await callApi(`/api/agents/runs/${shownRun}/message`, "POST", { text: find("again-text").value.trim() });
    find("again-form").reset();
    await watchRun(shownRun);
  } catch (error) {
    find("agent-error").textContent = explain(error);
  }
};

// ---------- 2. The tools ----------

async function showTools() {
  const { tools } = await callApi("/api/agents/tools");
  find("tool-cards").replaceChildren(...tools.map((tool) => {
    const button = makeBox("button", "tool-card", "");
    button.append(makeBox("b", "", tool.name), makeBox("span", "", tool.description),
      makeBox("small", "", Object.entries(tool.parameters.properties).map(([name, field]) => `${name} (${field.type})`).join(", ")));
    button.onclick = () => openTool(tool, button);
    return button;
  }));
}

function openTool(tool, button) {
  for (const one of find("tool-cards").children) one.classList.toggle("active", one === button);
  find("tool-title").textContent = tool.name;
  find("tool-form").hidden = false;
  find("tool-answer").hidden = true;
  find("tool-error").textContent = "";
  const inputs = Object.entries(tool.parameters.properties).map(([name, field]) => {
    const label = makeBox("label", "", field.description);
    const input = document.createElement("input");
    input.name = name;
    input.value = { order_id: "10483", pieces: "1", question: "What does DL-7 mean?" }[name] || "";
    label.append(input);
    return label;
  });
  find("tool-fields").replaceChildren(...inputs);
  find("tool-form").onsubmit = async (event) => {
    event.preventDefault();
    find("tool-error").textContent = "";
    const facts = Object.fromEntries([...new FormData(find("tool-form"))].map(([name, value]) =>
      [name, tool.parameters.properties[name].type === "integer" && /^\d+$/.test(value) ? Number(value) : value]));
    try {
      const answer = await callApi("/api/agents/tools", "POST", { name: tool.name, facts });
      find("tool-message").textContent = JSON.stringify(answer.message, null, 2);
      find("tool-result").textContent = answer.result;
      find("tool-answer").hidden = false;
    } catch (error) {
      find("tool-error").textContent = explain(error);
    }
  };
}

// ---------- 3. The memory ----------

function drawNotes(notes) {
  find("note-rows").replaceChildren(...notes.map((note) => {
    const row = makeBox("div", "note-row");
    const button = makeBox("button", "", "Delete");
    button.onclick = async () => drawNotes(await callApi(`/api/agents/notes/${note.number}`, "DELETE"));
    row.append(makeBox("b", "", note.customer), makeBox("span", "", note.note), button);
    return row;
  }));
  if (!notes.length) find("note-rows").append(makeBox("p", "hint", "Nothing yet. Let the agents work on a ticket first."));
}

const showNotes = async () => drawNotes(await callApi("/api/agents/notes"));

// ---------- 4. The exam ----------

const gradeNames = { right: "first", "to a person": "person", wrong: "lost" };

async function showScore() {
  const { messages, results } = await callApi("/api/agents/exam");
  const rows = Object.entries(results).map(([name, answers]) => {
    const row = makeBox("div", "score-row");
    const dots = makeBox("div", "dots");
    dots.append(...answers.map((answer, number) => {
      const dot = makeBox("button", gradeNames[answer.grade], "");
      dot.title = `${messages[number].customer}: ${answer.grade}`;
      dot.setAttribute("aria-label", dot.title);
      dot.style.animationDelay = `${number * 30}ms`;
      dot.onclick = () => showAnswer(name, messages[number], answer);
      return dot;
    }));
    const count = (grade) => answers.filter((answer) => answer.grade === grade).length;
    const total = (value) => answers.reduce((sum, answer) => sum + value(answer), 0);
    const numbers = makeBox("div", "score-numbers");
    for (const [value, text] of [[count("right"), "right"], [count("to a person"), "to a person"], [count("wrong"), "wrong"],
      [total((answer) => answer.wrong_tools), "wrong tool calls"], [Math.round(total((answer) => answer.read + answer.written) / answers.length), "tokens per ticket"]]) {
      const box = makeBox("span", "", text);
      box.prepend(makeBox("b", "", value.toLocaleString("en")));
      numbers.append(box);
    }
    row.append(makeBox("h2", "", name), dots, numbers);
    return row;
  });
  find("score-rows").replaceChildren(...(rows.length ? rows : [makeBox("p", "hint", "There are no results yet. Run score_agents.py first.")]));
}

function showAnswer(name, message, answer) {
  const box = find("score-answer");
  box.hidden = false;
  box.replaceChildren(makeBox("small", "", `${name}, ${answer.grade}, tools: ${answer.tools.join(", ") || "none"}`),
    makeBox("p", "bubble customer", `${message.customer}: ${message.message}`), makeBox("p", "bubble shop", answer.reply),
    ...answer.payouts.map((one) => makeBox("p", "hint", one.kind === "pay back" ? `Paid back: £${one.amount.toFixed(2)} for ${one.pieces} x` : `Sent for free: ${one.pieces} x`)));
}

// ---------- Approvals ----------

async function showWaiting() {
  const { waiting } = await callApi("/api/approvals");
  find("count-waiting").hidden = !waiting.length;
  find("count-waiting").textContent = waiting.length;
  return waiting;
}

async function showApprovals() {
  const { payouts } = await callApi("/api/approvals");
  const waiting = await showWaiting();
  find("approval-cards").replaceChildren(...waiting.map((run) => {
    const card = makeBox("article", "panel approval");
    const title = run.wish.action === "pay_back" ? `Pay back ${exactPounds(run.amount)}` : "Send a new item";
    const facts = makeBox("details", "");
    facts.append(makeBox("summary", "", "The facts"), ...run.facts.map((fact) => makeBox("p", "", fact)));
    const buttons = makeBox("div", "yes-no");
    for (const answer of ["yes", "no"]) {
      const button = makeBox("button", answer, answer === "yes" ? "Yes, do it" : "No");
      button.onclick = () => decide(run.number, answer, card);
      buttons.append(button);
    }
    card.append(makeBox("h2", "", title), makeBox("p", "what", `${run.wish.pieces} of ${run.quantity} x ${run.item}, order ${run.wish.order_id}`),
      makeBox("p", "message", `${run.customer}: ${run.message}`), ...(run.reason ? [makeBox("p", "why", `Why: ${run.reason}`)] : []), facts, buttons);
    if (run.photo) {
      const photo = makeBox("img", "");
      photo.src = run.photo;
      photo.alt = "Photo from the customer";
      card.prepend(photo);
    }
    return card;
  }));
  if (!waiting.length) find("approval-cards").append(makeBox("p", "panel hint", "Nothing is waiting for you."));
  find("payouts").replaceChildren(...payouts.map((one) =>
    makeBox("p", "", `${one.customer}, order ${one.order_id}: ${one.pieces} x ${one.item}, ${one.kind === "pay back" ? `paid back ${exactPounds(one.amount)}` : "new item"}`)));
  if (!payouts.length) find("payouts").append(makeBox("p", "hint", "Nothing yet."));
}

async function decide(number, answer, card) {
  for (const button of card.querySelectorAll("button")) button.disabled = true;
  try {
    await callApi(`/api/approvals/${number}`, "POST", { answer });
    while ((await callApi(`/api/agents/runs/${number}`)).status === "working") await new Promise((resolve) => setTimeout(resolve, 500));
    await showApprovals();
    if (shownRun === number) watchRun(number);
  } catch (error) {
    find("approval-error").textContent = explain(error);
  }
}

showWaiting().catch(() => {});
