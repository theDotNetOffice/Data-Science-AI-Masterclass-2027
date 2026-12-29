// The page for customers. It only talks to three addresses of our REST API.
const find = (name) => document.getElementById(name);
const topicNames = {
  change: "a change of your order", damaged: "something that is broken or wrong", delivery: "your delivery",
  payment: "a payment", question: "a question about our shop", refund: "sending something back",
};
const examples = [
  { customer: "Meera", message: "Order 10482 arrived with one broken cup. I want my money back.", photo: "/examples/meera.jpg" },
  { customer: "Leo", message: "Hello, where is order #10483?" },
  { customer: "Lucy", message: "My name on the mug from order 10488 looks ugly. I want to send it back." },
];
let photoFile = null;

async function callApi(address, method = "GET", body) {
  const isFile = body instanceof Blob;
  const response = await fetch(address, {
    method,
    headers: body && !isFile ? { "Content-Type": "application/json" } : {},
    body: isFile ? body : body && JSON.stringify(body),
  });
  const answer = await response.json();
  if (!response.ok) throw new Error(typeof answer.detail === "string" ? answer.detail : "Please check your message.");
  return answer;
}

// Every text goes in as text, never as HTML. So nobody can hide a program in a message.
function bubble(kind, ...texts) {
  const box = document.createElement("div");
  box.className = `bubble ${kind}`;
  for (const text of texts) {
    const line = document.createElement("p");
    line.textContent = text;
    box.append(line);
  }
  find("chat").append(box);
  box.scrollIntoView({ block: "nearest", behavior: "smooth" });
  return box;
}

function showRule(box, rule) {
  const part = document.createElement("div");
  part.className = "rule";
  const link = document.createElement("a");
  link.href = `/policies/${rule.file}.pdf#page=${rule.page}`;
  link.target = "_blank";
  link.textContent = `${rule.file.replaceAll("-", " ")}, page ${rule.page}`;
  const title = document.createElement("b");
  title.textContent = rule.heading;
  part.append(title, document.createElement("br"), `${rule.text} `, link);
  box.append(part);
}

find("form").onsubmit = async (event) => {
  event.preventDefault();
  const button = find("form").querySelector("button");
  const [customer, message, photo] = [find("customer").value, find("message").value, photoFile || find("photo").files[0]];
  find("error").textContent = "";
  button.disabled = true;
  try {
    const answer = await callApi("/api/messages", "POST", { customer, message });
    const mine = bubble("me", message);
    if (photo) {
      const { photo: address } = await callApi(`/api/messages/${answer.code}/photo`, "PUT", photo);
      const picture = document.createElement("img");
      picture.src = address;
      picture.alt = "Your photo";
      mine.append(picture);
    }
    const first = [`Thank you, ${customer}.${answer.topic ? ` This is about ${topicNames[answer.topic]}.` : ""}`];
    if (answer.order) first.push(`I found your order: ${answer.order}.`);
    if (answer.rule) first.push("This is the rule of our shop:");
    const box = bubble("", ...first);
    if (answer.rule) showRule(box, answer.rule);
    find("form").reset();
    photoFile = null;
    waitForAnswer(answer.code);
  } catch (error) {
    find("error").textContent = error.message;
  }
  button.disabled = false;
};

async function waitForAnswer(code) {
  const waiting = document.createElement("div");
  waiting.className = "wait";
  waiting.textContent = "Our team looks at it";
  find("chat").append(waiting);
  let told = false;
  while (true) {
    await new Promise((resolve) => setTimeout(resolve, 2000));
    const ticket = await callApi(`/api/messages/${code}`).catch(() => null);
    if (!ticket) continue; // the internet is gone for a moment, so we simply ask again
    if (ticket.reply) {
      waiting.remove();
      bubble("final", ticket.reply);
      return;
    }
    if (ticket.status === "person" && !told) {
      waiting.textContent = "A colleague takes over and writes to you today";
      told = true;
    }
  }
}

find("examples").append(...examples.map((example) => {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = `${example.customer}: ${example.message}`;
  button.onclick = async () => {
    find("customer").value = example.customer;
    find("message").value = example.message;
    photoFile = example.photo ? await (await fetch(example.photo)).blob() : null;
  };
  return button;
}));
find("photo").onchange = () => { photoFile = null; };

// When the chat grows, for example because a photo arrives, the newest message stays in view.
new ResizeObserver(() => {
  const bubbles = find("chat").children;
  if (bubbles.length > 1) bubbles[bubbles.length - 1].scrollIntoView({ block: "nearest", behavior: "smooth" });
}).observe(find("chat"));
