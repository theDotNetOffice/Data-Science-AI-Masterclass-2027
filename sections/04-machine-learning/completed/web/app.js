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

  if (ticket.draft) {
    card.querySelector(".draft").hidden = false;
    card.querySelector(".draft p").textContent = ticket.draft;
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
}

find("message-form").onsubmit = async (event) => {
  event.preventDefault();
  find("form-error").textContent = "";
  try {
    const data = { customer: find("customer").value.trim(), message: find("message").value.trim() };
    find("tickets").prepend(drawTicket(await callApi("/api/tickets", "POST", data), true));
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
