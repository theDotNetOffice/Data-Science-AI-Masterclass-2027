// New in Section 4: the customer page, the customer map and the model lab.
const names = {
  days_since_order: "Days since the last order",
  orders: "Orders",
  recent_orders: "Orders in the last 90 days",
  total_spend: "Money spent",
  average_order: "Average order",
  products_per_order: "Products in one order",
  days_as_customer: "Days as a customer",
  returns: "Returns",
};
const money = ["total_spend", "average_order"];
const percent = (value) => Math.round(value * 100) + "%";
const nice = (name, value) => (money.includes(name) ? pounds(value) : Math.round(value).toLocaleString("en-GB"));
const count = (number, word) => `${number.toLocaleString("en-GB")} ${word}${number === 1 ? "" : "s"}`;
const groupColour = { Champions: "#f59a3c", "Quiet regulars": "#2f9e73", "New friends": "#2456c7", Sleeping: "#a34fc0" };
const colours = ["#f59a3c", "#2f9e73", "#2456c7", "#a34fc0", "#c9364f", "#7a869e"];

// ---------- One customer ----------

let facts = null; // the eight facts that the sliders change

function drawPrediction(answer) {
  find("chance").textContent = percent(answer.chance);
  find("gauge").style.strokeDashoffset = 100 - answer.chance * 100;
  find("gauge").style.stroke = answer.chance >= 0.5 ? "#2f9e73" : "#e0633a";
  find("chance-text").textContent = answer.chance >= 0.5 ? "will probably buy again" : "will probably stay away";
  find("forecast").textContent = answer.forecast === null
    ? "Too big for our simple forecast line."
    : `Rough forecast for the next 90 days: ${pounds(answer.forecast)}`;
  const biggest = Math.max(...answer.reasons.map((reason) => Math.abs(reason.push)), 0.01);
  find("reasons").replaceChildren(
    ...answer.reasons.slice(0, 5).map((reason) => {
      const row = make("div", undefined, reason.push >= 0 ? "reason up" : "reason down");
      const box = make("div");
      const colour = make("i");
      colour.style.width = `${(Math.abs(reason.push) / biggest) * 50}%`;
      box.append(colour);
      row.append(make("span", `${names[reason.name]}: ${nice(reason.name, facts[reason.name])}`), box);
      return row;
    }),
  );
}

function drawFacts() {
  find("facts").replaceChildren(
    ...Object.keys(names).map((name) => {
      const tile = make("div");
      tile.append(make("small", names[name]), make("b", nice(name, facts[name])));
      return tile;
    }),
  );
  for (const slider of document.querySelectorAll("#sliders input")) {
    const value = facts[slider.name];
    slider.value = slider.name === "total_spend" ? Math.sqrt(value) : value;
    find("value-" + slider.name).textContent = nice(slider.name, value);
  }
}

async function showCustomer(number) {
  find("customer-error").textContent = "";
  try {
    const answer = await callApi("/api/customers/" + encodeURIComponent(number));
    facts = answer.facts;
    find("customer-number").value = answer.customer;
    find("customer-title").textContent = "Customer " + answer.customer;
    find("customer-group").textContent = answer.group;
    find("customer-group").style.background = groupColour[answer.group];
    find("customer-card").hidden = false;
    drawFacts();
    drawPrediction(answer);
  } catch (error) {
    find("customer-error").textContent = explain(error);
  }
}

async function drawCalls() {
  if (find("calls").children.length) return;
  try {
    const customers = await callApi("/api/customers/worth-a-call");
    find("calls").replaceChildren(
      ...customers.map((row) => {
        const button = make("button");
        button.append(make("span", "Customer " + row.customer), make("span", pounds(row.spend)), make("b", percent(row.chance)));
        button.onclick = () => showCustomer(row.customer);
        return button;
      }),
    );
  } catch (error) {
    find("customer-error").textContent = explain(error);
  }
}

find("customer-form").onsubmit = (event) => {
  event.preventDefault();
  showCustomer(find("customer-number").value.trim());
};

let question = 0;
for (const slider of document.querySelectorAll("#sliders input")) {
  slider.oninput = async () => {
    facts[slider.name] = slider.name === "total_spend" ? Math.round(slider.value ** 2) : Number(slider.value);
    facts.recent_orders = Math.min(facts.recent_orders, facts.orders);
    facts.average_order = Math.round(facts.total_spend / facts.orders);
    facts.days_as_customer = Math.max(facts.days_as_customer, facts.days_since_order);
    find("customer-title").textContent = "What if ...";
    drawFacts();
    const mine = ++question; // if a newer answer is on its way, forget this one
    try {
      const answer = await callApi("/api/predict", "POST", facts);
      if (mine === question) drawPrediction(answer);
    } catch (error) {
      find("customer-error").textContent = explain(error);
    }
  };
}

// ---------- The customer map ----------

let map = null;
let place = null;

function drawMap() {
  const canvas = find("map");
  const pen = canvas.getContext("2d");
  const [xs, ys] = [map.points.map((point) => point[1]), map.points.map((point) => point[2])];
  const [left, right, low, high] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  place = (point) => [
    24 + ((point[1] - left) / (right - left)) * (canvas.width - 48),
    canvas.height - 24 - ((point[2] - low) / (high - low)) * (canvas.height - 48),
  ];
  pen.clearRect(0, 0, canvas.width, canvas.height);
  pen.globalAlpha = 0.6;
  for (const point of map.points) {
    const [x, y] = place(point);
    pen.fillStyle = colours[point[3]];
    pen.beginPath();
    pen.arc(x, y, 5, 0, 7);
    pen.fill();
  }
  find("map-note").textContent = `Each dot is one customer. ${percent(map.kept)} of the picture is left on this flat map.`;
  find("group-cards").replaceChildren(
    ...map.groups.map((group, number) => {
      const card = make("div", undefined, "group");
      card.style.borderColor = colours[number];
      card.append(
        make("b", group.name),
        make("span", `${group.customers.toLocaleString("en-GB")} customers, ${percent(group.money)} of the money`),
        make("small", `typical: ${count(Math.round(group.orders), "order")}, ${pounds(group.total_spend)}, last one ${Math.round(group.days_since_order)} days ago`),
      );
      return card;
    }),
  );
}

async function loadMap() {
  find("map-error").textContent = "";
  try {
    map = await callApi("/api/map?groups=" + find("group-count").value);
    find("group-value").textContent = find("group-count").value;
    drawMap();
  } catch (error) {
    find("map-error").textContent = explain(error);
  }
}
find("group-count").oninput = loadMap;

function nearest(event) {
  const canvas = find("map");
  const box = canvas.getBoundingClientRect();
  const x = ((event.clientX - box.left) / box.width) * canvas.width;
  const y = ((event.clientY - box.top) / box.height) * canvas.height;
  let best = null;
  let distance = 15;
  for (const point of map ? map.points : []) {
    const [px, py] = place(point);
    const now = Math.hypot(px - x, py - y);
    if (now < distance) [best, distance] = [point, now];
  }
  return best;
}
find("map").onmousemove = (event) => {
  const point = nearest(event);
  find("map").style.cursor = point ? "pointer" : "default";
  find("map-hover").textContent = point ? `Customer ${point[0]}, ${map.groups[point[3]].name}` : "Move over a dot, or click it.";
};
find("map").onclick = (event) => {
  const point = nearest(event);
  if (!point) return;
  document.querySelector('[data-page="customers-page"]').click();
  showCustomer(point[0]);
};

// ---------- The model lab ----------

const tries = []; // every try of this visit
const kindOf = () => find("model-name").value;

function showSettings() {
  find("depth-box").hidden = !["Decision tree", "Random forest", "XGBoost"].includes(kindOf());
  find("neighbours-box").hidden = kindOf() !== "KNN";
  find("depth-value").textContent = find("depth").value;
  find("neighbours-value").textContent = find("neighbours").value;
}

function svg(tag, attributes, text) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  if (text !== undefined) element.textContent = text;
  return element;
}

function drawTries() {
  const now = tries.at(-1);
  const [x, y] = [(depth) => 64 + ((depth - 1) / 19) * 516, (score) => 290 - ((score - 0.5) / 0.5) * 265];
  const shown = [svg("line", { x1: 64, x2: 580, y1: y(now.always_no), y2: y(now.always_no), stroke: "#8a96ad", "stroke-dasharray": "6 6" })];
  for (const score of [0.5, 0.75, 1]) shown.push(svg("text", { x: 54, y: y(score) + 7, "text-anchor": "end" }, percent(score)));
  for (const depth of [1, 5, 10, 15, 20]) shown.push(svg("text", { x: x(depth), y: 322, "text-anchor": "middle" }, depth));
  const mine = new Map(tries.filter((one) => one.name === now.name).map((one) => [one.depth, one]));
  const line = [...mine.values()].sort((a, b) => a.depth - b.depth);
  for (const [kind, colour] of [["training", "#2456c7"], ["exam", "#f59a3c"]]) {
    shown.push(svg("polyline", { points: line.map((one) => `${x(one.depth)},${y(one[kind])}`).join(" "), fill: "none", stroke: colour, "stroke-width": 4 }));
    for (const one of line) shown.push(svg("circle", { cx: x(one.depth), cy: y(one[kind]), r: one === mine.get(now.depth) ? 9 : 5, fill: colour }));
  }
  find("depth-chart").replaceChildren(...shown);
  find("depth-panel").hidden = find("depth-box").hidden;
}

function drawTable() {
  const best = new Map();
  for (const one of tries) if (!best.has(one.name) || one.exam > best.get(one.name).exam) best.set(one.name, one);
  find("best-tries").replaceChildren(
    ...[...best.values()].sort((a, b) => b.exam - a.exam).map((one) => bar(one.name + one.setting, (one.exam * 100).toFixed(1) + "%", one.exam)),
  );
}

let training = 0;
async function train() {
  const mine = ++training;
  showSettings();
  find("lab-error").textContent = "";
  find("train").textContent = "Learning ...";
  const setting = { name: kindOf(), depth: Number(find("depth").value), neighbours: Number(find("neighbours").value) };
  try {
    const result = await callApi("/api/lab", "POST", setting);
    if (mine !== training) return;
    const note = !find("depth-box").hidden ? `, depth ${setting.depth}` : setting.name === "KNN" ? `, ${setting.neighbours} neighbours` : "";
    tries.push({ ...setting, ...result, setting: note });
    for (const kind of ["training", "exam"]) {
      find(kind + "-score").textContent = (result[kind] * 100).toFixed(1) + "%";
      find(kind + "-bar").style.width = percent(result[kind]);
    }
    find("lab-title").textContent = setting.name + note;
    find("lab-note").textContent = `Learned from ${result.learned_from.toLocaleString("en-GB")} customers in ${result.seconds.toFixed(2)} seconds. Always say no: ${(result.always_no * 100).toFixed(1)}%.`;
    for (const name of ["true_no", "false_no", "false_yes", "true_yes"]) find(name).textContent = result[name];
    find("lab-result").hidden = false;
    drawTries();
    drawTable();
  } catch (error) {
    find("lab-error").textContent = explain(error);
  }
  find("train").textContent = "Train the model";
}
find("train").onclick = train;
find("model-name").onchange = showSettings;
find("depth").oninput = train;
find("neighbours").oninput = train;
showSettings();

document.querySelector('[data-page="customers-page"]').addEventListener("click", drawCalls);
document.querySelector('[data-page="map-page"]').addEventListener("click", () => map || loadMap());
