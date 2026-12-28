// New in Section 6: the Text lab.
let tab = "steps";
let looking = null; // the tokens and the attention of the last sentence
let chosenToken = -1;
let mapWords = [];

const sendText = (address) => callApi(address, "POST", { text: find("text-input").value.trim() });

function makeBox(tag, className, text) {
  const element = document.createElement(tag);
  element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function bars(rows, best) {
  return rows.map(([name, value, words]) => {
    const row = makeBox("div", "topic-row" + (name === best ? " best" : ""));
    const line = makeBox("div", "");
    const bar = makeBox("i", "");
    bar.style.width = `${Math.max(1, value * 100)}%`;
    line.append(bar);
    row.append(makeBox("span", "", name), line, makeBox("b", "", words));
    return row;
  });
}

// ---------- 1. The steps ----------

function drawSteps(answer) {
  const chips = (words, name) => words.map((word, number) => {
    const chip = makeBox("span", `chip ${name(number)}`, word);
    chip.style.animationDelay = `${number * 40}ms`;
    return chip;
  });
  const kept = [...answer.kept];
  const stays = answer.words.map((word) => kept[0] === word && Boolean(kept.shift()));
  const changed = (words) => (number) => (words[number] === answer.kept[number] ? "" : "changed");
  const rows = [
    ["Hide", "Private data never gets saved", [makeBox("span", "", answer.safe)]],
    ["Tokenize", "Cut the text into words", chips(answer.words, () => "")],
    ["Stop words", "Small words say little", chips(answer.words, (number) => (stays[number] ? "" : "gone"))],
    ["Stemming", "Cut off the ending", chips(answer.stems, changed(answer.stems))],
    ["Lemma", "Look it up in a dictionary", chips(answer.lemmas, changed(answer.lemmas))],
    ["Order number", "Found with a regular expression",
      [makeBox("span", answer.order_id ? "chip found" : "chip gone", answer.order_id || "none")]],
  ];
  find("tab-steps").replaceChildren(...rows.map(([name, note, content]) => {
    const row = makeBox("div", "panel step");
    const title = makeBox("div", "");
    title.append(makeBox("b", "", name), makeBox("small", "", note));
    const box = makeBox("div", "chips");
    box.append(...content);
    row.append(title, box);
    return row;
  }));
}

// ---------- 2. The word weights ----------

function drawBag(answer) {
  const rows = Object.entries(answer.chances).sort((a, b) => b[1] - a[1]);
  find("bag-topics").replaceChildren(...bars(rows.map(([name, chance]) => [name, chance, careful(chance)]), answer.topic));
  find("bag-title").textContent = `Why ${answer.topic}?`;
  const most = Math.max(...answer.words.map(([, value]) => Math.abs(value)));
  find("bag-words").replaceChildren(...answer.words.map(([word, value]) => {
    const row = makeBox("div", `reason ${value > 0 ? "up" : "down"}`, word);
    const line = makeBox("div", "");
    const bar = makeBox("i", "");
    bar.style.width = `${(Math.abs(value) / most) * 48}%`;
    line.append(bar);
    row.append(line);
    return row;
  }));
}

// ---------- 3. The word map ----------

const onMap = (point) => [point.left, point.top];

// Two words on the same place are hard to read, so we push them apart a little.
function spreadWords() {
  for (const point of mapWords) Object.assign(point, { left: 60 + point.x * 1070, top: 30 + point.y * 670 });
  for (let round = 0; round < 60; round += 1) {
    for (const one of mapWords) {
      for (const two of mapWords) {
        const wide = (one.word.length + two.word.length) * 6.5 + 8;
        const [dx, dy] = [two.left - one.left, two.top - one.top];
        if (one === two || Math.abs(dx) >= wide || Math.abs(dy) >= 27) continue;
        const push = (27 - Math.abs(dy)) / 3;
        const down = dy === 0 ? one.word < two.word : dy > 0;
        one.top -= down ? push : -push;
        two.top += down ? push : -push;
      }
    }
    for (const point of mapWords) point.top = Math.min(715, Math.max(15, point.top));
  }
}

function drawWordMap(chosen, friends = []) {
  const pen = find("word-map").getContext("2d");
  pen.clearRect(0, 0, 1200, 740);
  pen.textAlign = "center";
  const start = mapWords.find((point) => point.word === chosen);
  for (const point of mapWords) {
    const [x, y] = onMap(point);
    const friend = friends.includes(point.word);
    if (friend && start) {
      pen.strokeStyle = "#f59a3c";
      pen.lineWidth = 3;
      pen.beginPath();
      pen.moveTo(...onMap(start));
      pen.lineTo(x, y);
      pen.stroke();
    }
  }
  for (const point of mapWords) {
    const [x, y] = onMap(point);
    const strong = point.word === chosen || friends.includes(point.word);
    pen.font = `${strong ? 700 : 500} ${strong ? 29 : 23}px Segoe UI, system-ui, sans-serif`;
    if (strong) {
      const wide = pen.measureText(point.word).width + 14;
      pen.fillStyle = "white";
      pen.fillRect(x - wide / 2, y - 18, wide, 34);
    }
    pen.fillStyle = point.word === chosen ? "#c14a22" : strong ? "#12234f" : "#7485a6";
    pen.fillText(point.word, x, y + 8);
  }
}

async function similarWords(word, list) {
  find("word-error").textContent = "";
  try {
    const found = await callApi(`/api/words/${list}/${encodeURIComponent(word)}`);
    find("similar-words").replaceChildren(...bars(found.map(([name, score]) => [name, score, score.toFixed(2)]), ""));
    if (list === "shop") drawWordMap(word, found.map(([name]) => name));
  } catch (error) {
    find("similar-words").replaceChildren();
    find("word-error").textContent = explain(error);
  }
}

find("word-form").onsubmit = (event) => {
  event.preventDefault();
  similarWords(find("word").value.trim().toLowerCase(), event.submitter?.dataset.list || "shop");
};

find("word-map").onclick = (event) => {
  const box = event.target.getBoundingClientRect();
  const [x, y] = [((event.clientX - box.left) / box.width) * 1200, ((event.clientY - box.top) / box.height) * 740];
  const distance = (point) => Math.hypot(onMap(point)[0] - x, (onMap(point)[1] - y) * 2);
  const nearest = mapWords.reduce((best, point) => (distance(point) < distance(best) ? point : best));
  find("word").value = nearest.word;
  similarWords(nearest.word, "shop");
};

find("sum-form").onsubmit = async (event) => {
  event.preventDefault();
  find("word-error").textContent = "";
  try {
    const [a, b, c] = ["sum-a", "sum-b", "sum-c"].map((id) => find(id).value.trim());
    const found = await callApi("/api/words/sum", "POST", { plus: [a, c], minus: [b] });
    find("sum-result").replaceChildren(...bars(found.map(([name, score]) => [name, score, score.toFixed(2)]), found[0][0]));
  } catch (error) {
    find("sum-result").replaceChildren();
    find("word-error").textContent = explain(error);
  }
};

// ---------- 4. Attention ----------

function drawAttention() {
  if (!looking) return;
  const picture = find("attention-picture");
  const { tokens } = looking;
  const weights = looking.maps[find("layer").value][find("head").value];
  const gap = 35;
  const height = tokens.length * gap + 12;
  picture.setAttribute("viewBox", `0 0 1200 ${height}`);
  const makeSvg = (tag, values, text) => {
    const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [name, value] of Object.entries(values)) element.setAttribute(name, value);
    if (text) element.textContent = text;
    return element;
  };
  const y = (number) => number * gap + 22;
  const lines = [];
  const words = [];
  tokens.forEach((from, a) => {
    const active = chosenToken < 0 || chosenToken === a;
    tokens.forEach((to, b) => {
      const weight = weights[a][b];
      if (active && weight > 0.04) {
        lines.push(makeSvg("path", { d: `M430 ${y(a)} C560 ${y(a)} 640 ${y(b)} 770 ${y(b)}`, "stroke-width": 1 + weight * 14, opacity: 0.15 + weight * 0.8 }));
      }
    });
    const small = from.startsWith("[") ? "small" : "";
    const left = makeSvg("text", { x: 410, y: y(a) + 8, "text-anchor": "end", class: `${small} ${chosenToken === a ? "chosen" : ""}` }, from);
    left.onclick = left.onmouseenter = () => {
      chosenToken = a;
      drawAttention();
    };
    const share = chosenToken < 0 ? "" : `   ${Math.round(weights[chosenToken][a] * 100)}%`;
    const strong = chosenToken >= 0 && weights[chosenToken][a] > 0.2;
    words.push(left, makeSvg("text", { x: 790, y: y(a) + 8, class: strong ? "chosen" : small }, from + share));
  });
  picture.replaceChildren(...lines, ...words);
  const best = chosenToken < 0 ? "" : tokens[weights[chosenToken].indexOf(Math.max(...weights[chosenToken]))];
  find("attention-note").textContent = chosenToken < 0
    ? "Each line is one look from a word on the left to a word on the right. A thick line means a lot of attention."
    : `In layer ${Number(find("layer").value) + 1}, head ${Number(find("head").value) + 1}, the word "${tokens[chosenToken]}" looks at "${best}" the most.`;
}

for (const [id, count] of [["layer", 6], ["head", 12]]) {
  for (let number = 0; number < count; number += 1) find(id).append(new Option(number + 1, number));
  find(id).onchange = drawAttention;
}
find("layer").value = 5;
find("head").value = 7;

// ---------- 5. The readers ----------

function readerCard(reader) {
  const card = makeBox("div", "panel reader");
  const time = reader.ms >= 1000 ? `${(reader.ms / 1000).toFixed(1)} seconds` : `${reader.ms.toFixed(reader.ms < 1 ? 2 : 0)} ms`;
  card.append(makeBox("h2", "", reader.name), makeBox("span", `topic ${reader.topic}`, reader.topic),
    makeBox("small", "", reader.chance === null ? "does not say how sure it is" : `${careful(reader.chance)} sure`), makeBox("small", "", time));
  return card;
}

function drawReaders(answer) {
  const big = makeBox("div", "panel reader");
  const ask = makeBox("button", "", "Ask it");
  big.append(makeBox("h2", "", "Big language model"), makeBox("small", "", "Your AI model from the .env file"), ask);
  ask.onclick = async () => {
    ask.disabled = true;
    ask.textContent = "It is reading ...";
    try {
      big.replaceWith(readerCard(await sendText("/api/text/big")));
    } catch (error) {
      ask.disabled = false;
      ask.textContent = "Try again";
      find("text-error").textContent = explain(error);
    }
  };
  find("reader-cards").replaceChildren(...answer.readers.map(readerCard), big);
  const { topic, chance, decided } = answer.team;
  const note = decided === "a person" ? `Nobody is sure enough (${careful(chance)}). A person decides.` : `Decided by the ${decided}, ${careful(chance)} sure.`;
  find("team-card").replaceChildren(makeBox("b", "", "Our team says:"), makeBox("span", `topic ${topic}`, topic), note);
}

// ---------- The page ----------

async function readText() {
  find("text-error").textContent = "";
  try {
    if (tab === "steps") drawSteps(await sendText("/api/text/steps"));
    if (tab === "bag") drawBag(await sendText("/api/text/bag"));
    if (tab === "attention") {
      looking = await sendText("/api/text/attention");
      chosenToken = looking.tokens.indexOf("it");
      drawAttention();
    }
    if (tab === "readers") drawReaders(await sendText("/api/text/readers"));
    if (tab === "words" && !mapWords.length) {
      mapWords = await callApi("/api/words/map");
      spreadWords();
      drawWordMap();
    }
  } catch (error) {
    find("text-error").textContent = explain(error);
  }
}

// Every page with tabs uses this. Only the tabs of the same page change.
function openTab(page, name) {
  for (const button of page.querySelectorAll(".tabs button")) button.classList.toggle("active", button.dataset.tab === name);
  for (const part of page.querySelectorAll(".tab")) part.hidden = part.id !== `tab-${name}`;
}

for (const button of document.querySelectorAll("#text-page .tabs button")) {
  button.onclick = () => {
    tab = button.dataset.tab;
    openTab(find("text-page"), tab);
    find("text-form").hidden = tab === "words";
    readText();
  };
}
find("text-form").onsubmit = (event) => {
  event.preventDefault();
  readText();
};
document.querySelector('[data-page="text-page"]').addEventListener("click", readText);
