// The page for our staff. Every question to the API carries the password.
const find = (name) => document.getElementById(name);
const statusNames = { new: "new", working: "the team works", waiting: "waits for you", answered: "answered", person: "needs a person" };
const actionNames = { answer: "answer", ask_customer: "ask the customer", pay_back: "pay back", send_new_item: "send a new item", hand_to_person: "give it to a person" };
const percent = (part) => part === null ? "-" : `${Math.round(part * 100)}%`;
let password = sessionStorage.getItem("password") || "";
let chosen = null;
let shown = "";

async function callApi(address, method = "GET", body) {
  const response = await fetch(`/api/staff/${address}`, {
    method, headers: { Authorization: `Bearer ${password}`, "Content-Type": "application/json" }, body: body && JSON.stringify(body),
  });
  const answer = await response.json();
  if (response.status === 401) logOut();
  if (!response.ok) throw new Error(answer.detail);
  return answer;
}

function makeBox(tag, kind, text = "") {
  const box = document.createElement(tag);
  box.className = kind;
  box.textContent = text; // always as text, never as HTML
  return box;
}

// ---------- Log in ----------

function logOut() {
  sessionStorage.removeItem("password");
  for (const name of ["menu", "inbox", "watch"]) find(name).hidden = true;
  find("login").hidden = false;
}

async function open() {
  await callApi("tickets");
  sessionStorage.setItem("password", password);
  find("login").hidden = true;
  find("menu").hidden = find("inbox").hidden = false;
  const health = await (await fetch("/health")).json();
  find("model").textContent = `Language model: ${health.language_model}`;
  while (sessionStorage.getItem("password")) {
    await refresh().catch(() => {});
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
}

find("login").onsubmit = async (event) => {
  event.preventDefault();
  password = find("password").value;
  await open().catch((error) => { find("login-error").textContent = error.message; });
};

for (const button of document.querySelectorAll("nav button")) {
  button.onclick = () => {
    for (const other of document.querySelectorAll("nav button")) {
      other.classList.toggle("active", other === button);
      find(other.dataset.page).hidden = other !== button;
    }
    if (button.dataset.page === "watch") showWatch(false);
  };
}

// ---------- The tickets ----------

async function refresh() {
  const { tickets, can_think, topics } = await callApi("tickets");
  const now = JSON.stringify([tickets, chosen]);
  if (now === shown) return; // nothing new, so we do not touch the page
  shown = now;
  if (find("right-topic").options.length === 1) find("right-topic").append(...topics.map((topic) => new Option(topic)));
  find("tickets").replaceChildren(...tickets.map((ticket) => {
    const button = makeBox("button", `ticket ${ticket.number === chosen ? "active" : ""}`);
    const top = makeBox("div", "");
    top.append(makeBox("b", "", `${ticket.number}. ${ticket.customer}`), makeBox("span", `sign ${ticket.status}`, statusNames[ticket.status]));
    button.append(top, makeBox("p", "", ticket.message));
    button.onclick = () => {
      chosen = ticket.number;
      find("reply").value = "";
      find("error").textContent = "";
      refresh();
    };
    return button;
  }));
  const ticket = tickets.find((one) => one.number === chosen);
  find("ticket").hidden = !ticket;
  if (ticket) showTicket(ticket, can_think);
}

function showTicket(ticket, canThink) {
  const run = ticket.run;
  find("title").textContent = `Ticket ${ticket.number}, ${ticket.customer}`;
  find("status").textContent = statusNames[ticket.status];
  find("status").className = `sign ${ticket.status}`;
  find("message").textContent = ticket.message;
  find("photo").hidden = find("damage").hidden = !ticket.photo;
  if (ticket.photo) find("photo").src = ticket.photo;
  find("damaged").textContent = `${percent(Math.min(0.99, Math.max(0.01, ticket.damaged)))} damaged`;
  find("topic").textContent = `${ticket.right_topic || ticket.topic}, ${ticket.right_topic ? "corrected by us" : `${percent(ticket.chance)} sure`}`;
  find("decided").textContent = ticket.decided;
  find("right-topic").value = ticket.right_topic || "";
  find("start").hidden = !canThink || ["working", "waiting"].includes(ticket.status);
  find("start").textContent = run ? "Start the team again" : "Start the team";
  find("steps").replaceChildren(...(run?.events || []).map(stepCard).filter(Boolean));
  find("money").hidden = run?.status !== "waiting";
  if (run?.status === "waiting") {
    const pieces = run.wish.pieces === 1 ? "1 piece" : `${run.wish.pieces} pieces`;
    find("wish").textContent = run.wish.action === "pay_back"
      ? `Pay back £${run.amount.toFixed(2)} for ${pieces}, order ${run.wish.order_id}?`
      : `Send ${pieces} again, order ${run.wish.order_id}, free of charge?`;
    find("reason").textContent = run.events.findLast((event) => event.kind === "decision")?.reason || "";
  }
  find("bill").textContent = run?.written ? `${run.read.toLocaleString("en")} tokens read, ${run.written} written, ${Math.round(run.seconds)} seconds` : "";
  find("reply-form").hidden = ["working", "waiting"].includes(ticket.status);
  if (!find("reply").value && ticket.reply) find("reply").value = ticket.reply;
}

function stepCard(event) {
  const card = (kind, title, text) => {
    const box = makeBox("div", `step ${kind}`);
    box.append(makeBox("b", "", title), makeBox("p", "", text));
    return box;
  };
  const bad = event.text?.startsWith("Error") ? "bad" : "";
  switch (event.kind) {
    case "triage": return card("", "Triage", `Topic: ${event.topic}. Order: ${event.order_id ?? "not known"}.`);
    case "call": return card("", `Research uses ${event.name}`, Object.values(event.facts).join(", "));
    case "result": return card(`result ${bad}`, "Result", event.text);
    case "decision": return card("", `Resolution: ${actionNames[event.action]}`, event.reason);
    case "review": return card(event.ok ? "" : "bad", `Review: ${event.ok ? "this is fine" : "please try again"}`, event.problem);
    case "waiting": return card("stop", "The team waits for you", "Money only moves after your yes.");
    case "person": return card("stop", `You said ${event.answer}`, "");
    case "act": return card(`result ${bad}`, "Done", event.text.replace("Done. ", ""));
    case "stopped": return card("bad", "Wall 1 has stopped this message", event.sentences.join(" "));
    case "reply": return card("reply", event.action === "hand_to_person" ? "A person has to answer" : "Sent to the customer", event.action === "hand_to_person" ? "" : event.text);
    case "problem": return card("bad", "Problem", event.text);
    default: return null;
  }
}

async function press(address, method, body) {
  find("error").textContent = "";
  await callApi(`tickets/${chosen}/${address}`, method, body).catch((error) => { find("error").textContent = error.message; });
  await refresh();
}
find("start").onclick = () => press("start", "POST");
find("yes").onclick = () => press("decide", "POST", { answer: "yes" });
find("no").onclick = () => press("decide", "POST", { answer: "no" });
find("right-topic").onchange = (event) => event.target.value && press("topic", "PUT", { topic: event.target.value });
find("reply-form").onsubmit = (event) => {
  event.preventDefault();
  press("reply", "POST", { text: find("reply").value });
};

// ---------- Watch: the words, the readers and the agents ----------

function drawBars(place, periods, name, limit, isBad, highest = 1) {
  const bars = makeBox("div", "bars");
  const names = makeBox("div", "names");
  for (const period of periods) {
    const column = makeBox("span", "");
    const bar = makeBox("i", period[name] !== null && isBad(period[name]) ? "bad" : "");
    bar.style.height = `${(period[name] ?? 0) * 85 / highest}%`;
    column.append(makeBox("b", "", percent(period[name])), bar);
    bars.append(column);
    names.append(makeBox("span", "", period.name.replace("Week ", "week ")));
  }
  const line = makeBox("u", "");
  line.style.bottom = `${limit * 85 / highest}%`;
  line.title = `Our limit: ${percent(limit)}`;
  bars.append(line);
  place.replaceChildren(bars, names);
}

async function showWatch(practice) {
  find("our-days").classList.toggle("primary", !practice);
  find("practice").classList.toggle("primary", practice);
  const { periods, agents, limits } = await callApi(`watch?practice=${practice}`);
  const last = periods.at(-1);
  find("alarm").className = `alarm ${last?.alarms.length ? "" : "ok"}`;
  find("alarm").replaceChildren(...(last?.alarms.length ? last.alarms : [last ? "Everything looks like on the first day." : "There are no tickets yet."])
    .map((text) => makeBox("p", "", text)));
  drawBars(find("chart-unknown"), periods, "unknown", limits.unknown, (part) => part > limits.unknown, 0.5);
  drawBars(find("chart-person"), periods, "person", limits.person, (part) => part > limits.person, 0.6);
  drawBars(find("chart-right"), periods, "right", limits.right, (part) => part < limits.right);
  const tiles = agents ? [["Tickets of the team", agents.tickets], ["Given to a person", percent(agents.person)], ["You said no", percent(agents.said_no)],
    ["Seconds for one ticket", Math.round(agents.seconds)], ["1,000 tickets on the internet", `$${agents.dollars.toFixed(2)}`]] : [["Tickets of the team", 0]];
  find("agents").replaceChildren(...tiles.map(([name, value]) => {
    const tile = makeBox("div", "panel");
    tile.append(makeBox("small", "", name), makeBox("b", "", value));
    return tile;
  }));
}
find("our-days").onclick = () => showWatch(false);
find("practice").onclick = () => showWatch(true);

if (password) open().catch(() => {});
