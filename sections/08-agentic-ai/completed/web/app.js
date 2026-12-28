// The page talks to the backend with fetch. All text goes in with textContent,
// so a message can never put its own HTML into our page.
const examples = [
  { customer: "Meera", message: "Order 10482 arrived with a broken cup. I want my money back." },
  { customer: "Leo", message: "Hello, where is order #10483?" },
  { customer: "Tom", message: "My clock is too loud. Can I return it?" },
];
const find = (id) => document.getElementById(id);

async function callApi(address, method = "GET", data) {
  const response = await fetch(address, {
    method,
    headers: { "Content-Type": "application/json" },
    body: data ? JSON.stringify(data) : undefined,
  });
  const answer = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(typeof answer.detail === "string" ? answer.detail : "Please check your name and message.");
  }
  return answer;
}

// A network is never completely sure, so we never write 0% or 100%.
const careful = (chance) => Math.min(99, Math.max(1, Math.round(chance * 100))) + "%";

// A photo is not JSON. We send the file as it is.
async function sendPhoto(address, method, file) {
  const response = await fetch(address, { method, body: file });
  const answer = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof answer.detail === "string" ? answer.detail : "The photo did not work.");
  return answer;
}

function explain(error) {
  return error instanceof TypeError ? "The backend does not answer. Is app.py still running?" : error.message;
}

function drawTicket(ticket, isNew) {
  const card = find("ticket-template").content.cloneNode(true).querySelector("article");
  card.classList.toggle("new", isNew);
  card.querySelector(".name").textContent = ticket.customer;
  card.querySelector(".message").textContent = ticket.message;

  const status = card.querySelector(".status");
  status.textContent = ticket.status;
  status.classList.toggle("ready", ticket.status === "ready");

  drawMeaning(card, ticket);

  const order = card.querySelector(".order");
  if (ticket.order) {
    order.textContent = `Order ${ticket.order_id}: ${ticket.order.summary}`;
  } else {
    order.textContent = ticket.order_id ? `Order ${ticket.order_id} is not in our database` : "No order number in the message";
  }

  if (ticket.buyer) {
    const buyer = card.querySelector(".buyer");
    buyer.hidden = false;
    buyer.textContent = `Customer ${ticket.buyer.number}: ${Math.round(ticket.buyer.chance * 100)}% chance to buy again`;
    buyer.classList.toggle("low", ticket.buyer.chance < 0.5);
    buyer.onclick = () => {
      document.querySelector('[data-page="customers-page"]').click();
      showCustomer(ticket.buyer.number);
    };
  }

  if (ticket.photo) {
    const photo = card.querySelector(".photo");
    photo.hidden = false;
    photo.querySelector("img").src = ticket.photo;
    photo.querySelector("span").textContent = `${careful(ticket.damaged)} chance of damage. A person decides.`;
    photo.classList.toggle("low", ticket.damaged >= 0.5);
    photo.onclick = () => {
      document.querySelector('[data-page="photo-page"]').click();
      checkAddress(ticket.photo);
    };
  }

  if (ticket.draft) {
    card.querySelector(".draft").hidden = false;
    card.querySelector(".draft p").textContent = ticket.draft;
    card.querySelector(".sources").replaceChildren(...JSON.parse(ticket.sources || "[]").map(sourceLink));
    card.querySelector(".warning").textContent = ticket.warning ? `Check this: ${ticket.warning} is not in our policies.` : "";
  }

  const button = card.querySelector(".write");
  button.textContent = ticket.draft ? "Write a new draft" : "Write a draft";
  button.onclick = async () => {
    button.disabled = true;
    button.textContent = "The AI model is writing...";
    try {
      card.replaceWith(drawTicket(await callApi(`/api/tickets/${ticket.number}/draft`, "POST"), false));
    } catch (error) {
      card.querySelector(".error").textContent = explain(error);
      button.disabled = false;
      button.textContent = "Try again";
    }
  };
  return card;
}

function drawCounts() {
  const ready = document.querySelectorAll(".status.ready").length;
  const all = document.querySelectorAll(".ticket").length;
  find("count-all").textContent = all;
  find("count-ready").textContent = ready;
  find("count-ask").textContent = all - ready;
  drawFilter();
}

// ---------- New in Section 6: the topic of a ticket ----------

const feelings = { upset: "upset", happy: "happy" };

function drawMeaning(card, ticket) {
  card.dataset.topic = ticket.topic;
  const topic = card.querySelector(".topic");
  topic.textContent = ticket.topic;
  topic.classList.add(ticket.topic);
  const unsure = ticket.decided === "a person";
  card.querySelector(".sure").textContent = unsure
    ? `not sure (${careful(ticket.topic_chance)}), a person decides`
    : `${careful(ticket.topic_chance)} sure, ${ticket.decided}`;
  card.querySelector(".sure").classList.toggle("unsure", unsure);
  const feeling = card.querySelector(".feeling");
  feeling.hidden = !feelings[ticket.feeling];
  feeling.textContent = feelings[ticket.feeling] || "";
  feeling.classList.add(ticket.feeling);
}

let chosenTopic = "";

function drawFilter() {
  const cards = [...document.querySelectorAll(".ticket")];
  const count = {};
  for (const card of cards) count[card.dataset.topic] = (count[card.dataset.topic] || 0) + 1;
  if (!count[chosenTopic]) chosenTopic = "";
  const buttons = [["", "all", cards.length], ...Object.keys(count).sort().map((topic) => [topic, topic, count[topic]])];
  find("topic-filter").replaceChildren(...buttons.map(([topic, name, number]) => {
    const button = document.createElement("button");
    button.textContent = `${name} ${number}`;
    button.className = `topic ${topic}`;
    button.classList.toggle("active", topic === chosenTopic);
    button.onclick = () => {
      chosenTopic = topic;
      drawFilter();
    };
    return button;
  }));
  for (const card of cards) card.hidden = chosenTopic !== "" && card.dataset.topic !== chosenTopic;
}

find("message-form").onsubmit = async (event) => {
  event.preventDefault();
  find("form-error").textContent = "";
  try {
    const data = { customer: find("customer").value.trim(), message: find("message").value.trim() };
    const ticket = await callApi("/api/tickets", "POST", data);
    const photo = find("photo").files[0];
    if (photo) Object.assign(ticket, await sendPhoto(`/api/tickets/${ticket.number}/photo`, "PUT", photo));
    find("tickets").prepend(drawTicket(ticket, true));
    find("message-form").reset();
    drawCounts();
  } catch (error) {
    find("form-error").textContent = explain(error);
  }
};

for (const example of examples) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = `${example.customer}: ${example.message}`;
  button.onclick = () => {
    find("customer").value = example.customer;
    find("message").value = example.message;
  };
  find("examples").append(button);
}

callApi("/api/tickets")
  .then((tickets) => {
    for (const ticket of tickets) find("tickets").prepend(drawTicket(ticket, false));
    drawCounts();
  })
  .catch((error) => (find("form-error").textContent = explain(error)));
