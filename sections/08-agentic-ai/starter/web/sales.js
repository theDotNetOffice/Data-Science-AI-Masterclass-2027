// New in Section 3: the three pages, the Sales page and the order lookup.
const pounds = (value) => "£" + Math.round(value).toLocaleString("en-GB");

function make(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
}

for (const button of document.querySelectorAll("nav button")) {
  button.onclick = () => {
    for (const page of document.querySelectorAll(".page")) page.hidden = page.id !== button.dataset.page;
    for (const other of document.querySelectorAll("nav button")) other.classList.toggle("active", other === button);
    if (button.dataset.page === "sales-page" && find("revenue").textContent === "...") drawSales();
  };
}

function bar(name, value, share) {
  const box = make("div", undefined, "bar");
  const line = make("div");
  line.append(make("span", name), make("b", value));
  const colour = make("i");
  colour.style.width = `${Math.max(2, share * 100)}%`;
  box.append(line, colour);
  return box;
}

async function drawSales() {
  find("sales-error").textContent = "";
  try {
    if (find("country").options.length === 1) {
      for (const name of await callApi("/api/countries")) find("country").append(new Option(name, name));
    }
    const sales = await callApi("/api/sales?country=" + encodeURIComponent(find("country").value));
    find("revenue").textContent = pounds(sales.revenue);
    find("orders").textContent = sales.orders.toLocaleString("en-GB");
    find("median").textContent = pounds(sales.median);
    find("mean").textContent = pounds(sales.mean);

    const highest = Math.max(...sales.months.map((row) => row.revenue));
    find("months").replaceChildren(
      ...sales.months.map((row) => {
        const column = make("div", undefined, row.revenue === highest ? "month top" : "month");
        const colour = make("i");
        colour.style.height = `${Math.max(1, (row.revenue / highest) * 78)}%`;
        const amount = row.revenue >= 1000 ? Math.round(row.revenue / 1000) + "k" : row.revenue;
        column.append(make("b", amount), colour, make("small", row.month.slice(2).replace("-", "/")));
        if (row.month === sales.last_day.slice(0, 7)) column.classList.add("part"); // this month is not complete
        column.title = `${row.month}: ${pounds(row.revenue)}`;
        return column;
      }),
    );
    find("months-note").textContent = `The pale last bar is not a full month: the data ends on ${sales.last_day}.`;
    const most = sales.products[0].pieces;
    find("top-products").replaceChildren(
      ...sales.products.map((row) => bar(row.product, row.pieces.toLocaleString("en-GB"), row.pieces / most)),
    );
  } catch (error) {
    find("sales-error").textContent = explain(error);
  }
}
find("country").onchange = drawSales;

async function showSimilar(line) {
  find("similar").hidden = false;
  find("similar-name").textContent = line.product;
  find("similar-list").replaceChildren(make("p", "Comparing ...", "hint"));
  try {
    const products = await callApi(`/api/products/${encodeURIComponent(line.stock_code)}/similar`);
    find("similar-list").replaceChildren(...products.map((row) => bar(row.product, row.score.toFixed(2), row.score)));
  } catch (error) {
    find("similar-list").replaceChildren(make("p", explain(error), "error"));
  }
}

find("lookup-form").onsubmit = async (event) => {
  event.preventDefault();
  find("lookup-error").textContent = "";
  try {
    const answer = await callApi("/api/orders/" + encodeURIComponent(find("number").value.trim()));
    find("order-title").textContent = "Order " + answer.number;
    find("order-summary").textContent = answer.order.summary;
    find("order-lines").hidden = false;
    find("order-lines").querySelector("tbody").replaceChildren(
      ...answer.lines.map((line) => {
        const row = make("tr");
        const button = make("button", "Similar");
        button.onclick = () => showSimilar(line);
        const last = make("td");
        last.append(button);
        row.append(make("td", line.product), make("td", line.quantity), make("td", "£" + line.price.toFixed(2)), last);
        return row;
      }),
    );
  } catch (error) {
    find("lookup-error").textContent = explain(error);
  }
};
