// New in Section 7: the AI lab.
for (const button of document.querySelectorAll("#ai-page .tabs button")) {
  button.onclick = () => openTab(find("ai-page"), button.dataset.tab);
}

// ---------- 1. The next word ----------

let story = "";       // the text so far
let candidates = [];  // the words that could come next, with their chances

// The same three lines as in next_word.py: cold makes the favourite stronger, hot helps the others.
function heatUp(chances, temperature) {
  if (temperature === 0) return chances.map((chance, place) => (place === 0 ? 1 : 0));
  const powered = chances.map((chance) => chance ** (1 / temperature));
  const sum = powered.reduce((a, b) => a + b, 0);
  return powered.map((value) => value / sum);
}

function throwDice(shares) {
  let dice = Math.random();
  for (const [place, share] of shares.entries()) {
    dice -= share;
    if (dice <= 0) return place;
  }
  return 0;
}

// Here, 0% and 100% are really possible, because we calculate with the list ourselves.
const exact = (share) => (share > 0 && share < 0.005 ? "<1%" : Math.round(share * 100) + "%");
const visible = (word) => word.replaceAll("\n", "⏎").trim() || "(space)";

function drawNext() {
  const temperature = Number(find("heat").value);
  const shares = heatUp(candidates.map(([, chance]) => chance), temperature);
  find("heat-value").textContent = temperature.toFixed(1);
  find("heat-note").textContent = temperature === 0 ? "Always the favourite. The same text every time."
    : temperature <= 0.7 ? "Careful. Mostly the favourites."
      : temperature <= 1.2 ? "As the model learned it." : "Wild. Rare words get a real chance.";
  const rows = bars(candidates.slice(0, 10).map(([word], place) => [visible(word), shares[place], exact(shares[place])]), visible(candidates[0]?.[0] || ""));
  rows.forEach((row, place) => {
    row.classList.add("choice");
    row.title = "Click to add this word";
    row.onclick = () => addWord(place);
  });
  find("next-words").replaceChildren(...rows);
  return shares;
}

async function loadNext() {
  find("next-error").textContent = "";
  find("story-text").textContent = story;
  find("next-note").textContent = "The model is reading ...";
  const answer = await callApi("/api/ai/next", "POST", { text: story });
  candidates = answer.words;
  find("next-note").textContent = answer.saved ? "A saved answer of the model qwen3.5:4b." : "Fresh from your model.";
  find("next-note").textContent += " The best 20 words share the 100%. Click a word to add it.";
  drawNext();
}

async function addWord(place) {
  const word = candidates[place][0];
  story += word;
  await loadNext();
}

// While the model works, the buttons wait.
async function busy(work) {
  const buttons = [find("one-word"), find("ten-words")];
  for (const button of buttons) button.disabled = true;
  try {
    await work();
  } catch (error) {
    find("next-note").textContent = "";
    find("next-error").textContent = explain(error);
  }
  for (const button of buttons) button.disabled = false;
}

const addRandom = () => addWord(throwDice(drawNext()));
find("one-word").onclick = () => busy(addRandom);
find("ten-words").onclick = () => busy(async () => {
  for (let count = 0; count < 10; count += 1) await addRandom();
});
find("heat").oninput = drawNext;
find("next-form").onsubmit = (event) => {
  event.preventDefault();
  story = find("next-input").value.trimEnd();
  busy(loadNext);
};

// ---------- 2. Three prompts, one message ----------

const ways = [
  ["nothing", "Only the message", "Answer this customer: ..."],
  ["rules", "With rules", "Short, warm, never promise, never invent"],
  ["form", "Rules, examples and a form", "topic, feeling, order_id, reply"],
];

function drawForm(form) {
  return Object.entries(form).map(([name, value]) => {
    const row = makeBox("div", `field field-${name}`);
    row.append(makeBox("small", "", name), makeBox("span", name === "topic" ? `topic ${value}` : "", value === null ? "none" : String(value)));
    return row;
  });
}

find("prompt-form").onsubmit = async (event) => {
  event.preventDefault();
  const button = find("prompt-form").querySelector("button");
  button.disabled = true;
  const data = { customer: find("prompt-customer").value.trim(), message: find("prompt-message").value.trim() };
  const cards = ways.map(([way, name, note]) => {
    const card = makeBox("div", "panel prompt-card");
    const box = makeBox("div", "answer", "waiting");
    card.append(makeBox("h2", "", name), makeBox("p", "hint", note), box);
    return [way, card, box];
  });
  find("prompt-cards").replaceChildren(...cards.map(([, card]) => card));
  for (const [way, card, box] of cards) { // one after the other, because one computer has one model
    box.textContent = "The model is writing ...";
    card.classList.add("working");
    try {
      const answer = await callApi("/api/ai/reply", "POST", { ...data, way });
      box.replaceChildren(...(answer.form ? drawForm(answer.form) : [answer.text]));
    } catch (error) {
      box.textContent = explain(error);
    }
    card.classList.remove("working");
  }
  button.disabled = false;
};

document.querySelector('[data-page="ai-page"]').addEventListener("click", () => {
  if (!story) find("next-form").requestSubmit();
});
