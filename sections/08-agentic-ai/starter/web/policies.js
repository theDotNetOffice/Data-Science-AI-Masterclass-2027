// New in Section 7: the policy chat, the search lab and the exam.
for (const button of document.querySelectorAll("#policy-page .tabs button")) {
  button.onclick = () => openTab(find("policy-page"), button.dataset.tab);
}

// A link to the page of the PDF file. The rule itself shows when you move the mouse over it.
function sourceLink(source, number) {
  const link = makeBox("a", "source", `${source.heading}`);
  link.href = `/policies/${encodeURIComponent(source.file)}.pdf#page=${source.page}`;
  link.target = "_blank";
  link.title = source.text;
  link.dataset.number = number + 1;
  return link;
}

// ---------- 1. The policy chat ----------

// The backend sends one line of JSON for every step, so we can show the answer while the model writes it.
async function* linesOf(address, data) {
  const response = await fetch(address, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
  if (!response.ok) throw new Error("The backend did not like this question.");
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let rest = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) return;
    const lines = (rest + value).split("\n");
    rest = lines.pop();
    for (const line of lines) yield JSON.parse(line);
  }
}

function bubble(className, text) {
  const box = makeBox("div", `bubble ${className}`, text);
  find("chat").append(box);
  box.scrollIntoView({ block: "nearest" });
  return box;
}

find("chat-form").onsubmit = async (event) => {
  event.preventDefault();
  const question = find("chat-input").value.trim();
  const prompt = find("chat-form").elements.prompt.value;
  const button = find("chat-form").querySelector("button");
  button.disabled = true;
  find("chat").querySelector(".hint")?.remove();
  bubble("customer", question);
  const box = bubble(prompt === "no policies" ? "shop alone" : "shop", "");
  const answer = makeBox("p", "waiting", "");
  const below = makeBox("div", "sources");
  box.append(makeBox("small", "kind", prompt), answer, below);
  let text = "";
  try {
    for await (const line of linesOf("/api/policies/ask", { question, prompt })) {
      if (line.sources) below.append(...line.sources.map(sourceLink));
      if (line.text) {
        text += line.text;
        answer.textContent = text.trim();
      }
      if (line.problem) answer.textContent = line.problem;
      if (line.invented?.length) box.append(makeBox("small", "warning", `Be careful: ${line.invented.join(", ")} is not in our policies.`));
      if (line.invented) markUsed(box, text);
      box.scrollIntoView({ block: "nearest" });
    }
  } catch (error) {
    answer.textContent = explain(error);
  }
  answer.classList.remove("waiting");
  button.disabled = false;
};

// The model writes [1] at the end of its answer. We light up the source with this number.
function markUsed(box, text) {
  const used = [...text.matchAll(/\[(\d+)\]/g)].map((found) => found[1]);
  for (const link of box.querySelectorAll(".source")) link.classList.toggle("used", used.includes(link.dataset.number));
}

// ---------- 2. The search lab ----------

const wayNames = { words: "Words", meaning: "Meaning", both: "Both, mixed", "second look": "Second look" };

function showPiece(piece) {
  const box = find("search-piece");
  box.hidden = false;
  box.replaceChildren(makeBox("h2", "", piece.heading), makeBox("p", "", piece.text), sourceLink({ ...piece, heading: `${piece.file}, page ${piece.page}` }, 0));
}

find("search-form").onsubmit = async (event) => {
  event.preventDefault();
  find("search-error").textContent = "";
  try {
    const answer = await callApi("/api/policies/search", "POST", { question: find("search-input").value.trim() });
    const best = answer.lists["second look"][0];
    find("search-lists").replaceChildren(...Object.entries(answer.lists).map(([way, numbers]) => {
      const list = makeBox("div", "panel search-list");
      list.append(makeBox("h2", "", wayNames[way]));
      numbers.forEach((number, place) => {
        const button = makeBox("button", number === best ? "found" : "", `${place + 1}. ${answer.pieces[number].heading}`);
        button.style.animationDelay = `${place * 60}ms`;
        button.onclick = () => showPiece(answer.pieces[number]);
        list.append(button);
      });
      if (!numbers.length) list.append(makeBox("p", "hint", "No piece has one of these words."));
      return list;
    }));
    showPiece(answer.pieces[best]);
  } catch (error) {
    find("search-error").textContent = explain(error);
  }
};

// ---------- 3. The exam ----------

find("run-exam").onclick = async () => {
  const button = find("run-exam");
  button.disabled = true;
  button.textContent = "45 questions, eight times ...";
  find("exam-error").textContent = "";
  try {
    const { questions, rows } = await callApi("/api/policies/exam");
    find("exam-rows").replaceChildren(...rows.flatMap((row, number) => {
      const line = makeBox("div", "exam-row");
      const dots = makeBox("div", "dots");
      dots.append(...row.places.map((place, one) => {
        const dot = makeBox("i", place === 1 ? "first" : place >= 1 && place <= 3 ? "three" : "lost");
        dot.title = questions[one];
        dot.style.animationDelay = `${one * 12 + number * 80}ms`;
        return dot;
      }));
      line.append(makeBox("span", "", wayNames[row.way]), dots, makeBox("b", "", careful(row.first)), makeBox("b", "", careful(row.top_three)));
      return row.way === "words" ? [examTitle(row.pieces), line] : [line];
    }));
  } catch (error) {
    find("exam-error").textContent = explain(error);
  }
  button.disabled = false;
  button.textContent = "Run the exam";
};

function examTitle(name) {
  const line = makeBox("div", "exam-row title");
  line.append(makeBox("h2", "", name), makeBox("span", ""), makeBox("small", "", "first place"), makeBox("small", "", "top three"));
  return line;
}
