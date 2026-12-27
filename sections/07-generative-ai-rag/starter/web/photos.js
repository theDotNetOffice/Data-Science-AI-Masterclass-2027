// New in Section 5: the network lab and the photo check.

// ---------- The network lab ----------

let lesson = null; // everything that the network showed us while it learned
let playing = 0;
let startWeights = 1;

function drawNetwork(number) {
  const frame = lesson.frames[number];
  const canvas = find("network-map");
  const pen = canvas.getContext("2d");
  const side = canvas.width;
  const place = (value) => ((value + 1) / 2) * side;

  // The background: green where the network says "arrives well", orange where it says "no".
  const size = Math.sqrt(frame.map.length);
  const small = make("canvas");
  small.width = small.height = size;
  const colours = small.getContext("2d").createImageData(size, size);
  frame.map.forEach((chance, spot) => {
    const good = chance >= 50;
    const strong = Math.abs(chance - 50) / 50;
    const [red, green, blue] = good ? [47, 158, 115] : [245, 154, 60];
    colours.data.set([red, green, blue, 40 + 150 * strong], spot * 4);
  });
  small.getContext("2d").putImageData(colours, 0, 0);
  pen.clearRect(0, 0, side, side);
  pen.drawImage(small, 0, 0, side, side);

  // Every hidden neuron is one straight line: weight * temperature + weight * humidity + bias = 0.
  pen.strokeStyle = "#12234f";
  pen.lineWidth = 3;
  pen.setLineDash([14, 10]);
  for (const [a, b, c] of frame.neurons) {
    const long = Math.hypot(a, b) || 1;
    const [x, y] = [(-a * c) / long ** 2, (-b * c) / long ** 2];
    pen.beginPath();
    pen.moveTo(place(x - (b / long) * 4), side - place(y + (a / long) * 4));
    pen.lineTo(place(x + (b / long) * 4), side - place(y - (a / long) * 4));
    pen.stroke();
  }
  pen.setLineDash([]);

  for (const [temperature, humidity, good] of lesson.parcels) {
    pen.beginPath();
    pen.arc(place(temperature), side - place(humidity), 7, 0, 7);
    pen.fillStyle = good ? "#14734f" : "#d9772b";
    pen.fill();
    pen.lineWidth = 2;
    pen.strokeStyle = "white";
    pen.stroke();
  }
  pen.font = "600 26px Segoe UI, system-ui, sans-serif";
  for (const [words, x, y] of [["temperature \u2192", side - 216, side - 42], ["\u2191 humidity", 0, 0]]) {
    pen.fillStyle = "white";
    pen.fillRect(x, y, x ? 216 : 166, 42);
    pen.fillStyle = "#17213a";
    pen.fillText(words, x + 12, y + 30);
  }

  find("network-round").textContent = frame.round.toLocaleString("en-GB");
  find("network-loss").textContent = frame.loss.toFixed(3);
  find("network-exam").textContent = (frame.exam * 100).toFixed(1) + "%";
  find("network-time").value = number;
  const points = lesson.frames.slice(0, number + 1).map((one, step) => {
    return `${(step / (lesson.frames.length - 1)) * 296 + 2},${118 - Math.min(one.loss, 0.8) * 145}`;
  });
  find("loss-chart").innerHTML = `<polyline points="${points.join(" ")}" fill="none" stroke="#2456c7" stroke-width="4"/>`;
}

function play(number) {
  drawNetwork(number);
  if (number + 1 < lesson.frames.length) playing = setTimeout(play, 110, number + 1);
}

async function trainNetwork() {
  clearTimeout(playing);
  const button = find("train-network");
  button.disabled = true;
  button.textContent = "Learning ...";
  find("network-error").textContent = "";
  try {
    lesson = await callApi("/api/network", "POST", {
      neurons: Number(find("neurons").value),
      activation: find("activation").value,
      optimizer: find("optimizer").value,
      start: startWeights,
    });
    find("network-result").hidden = false;
    find("network-time").max = lesson.frames.length - 1;
    play(0);
  } catch (error) {
    find("network-error").textContent = explain(error);
  }
  button.disabled = false;
  button.textContent = "Train the network";
}

const showNeurons = () => (find("neurons-value").textContent = find("neurons").value);
find("neurons").oninput = showNeurons;
find("neurons").onchange = trainNetwork;
find("activation").onchange = trainNetwork;
find("optimizer").onchange = trainNetwork;
find("train-network").onclick = trainNetwork;
find("restart-network").onclick = () => {
  startWeights += 1;
  trainNetwork();
};
find("network-time").oninput = (event) => {
  clearTimeout(playing);
  drawNetwork(Number(event.target.value));
};
showNeurons();

// ---------- The photo check ----------

function drawPlaces(places, chance) {
  const pen = find("photo-places").getContext("2d");
  const colours = pen.createImageData(7, 7);
  places.flat().forEach((value, spot) => colours.data.set([224, 58, 40, 190 * value * Math.min(1, chance * 1.4)], spot * 4));
  pen.putImageData(colours, 0, 0);
}

async function checkPhoto(file) {
  find("photo-error").textContent = "";
  try {
    const answer = await sendPhoto("/api/photo-check", "POST", file);
    URL.revokeObjectURL(find("photo-shown").src);
    find("photo-shown").src = URL.createObjectURL(file);
    find("photo-result").hidden = false;
    drawPlaces(answer.places, answer.damaged);
    find("photo-chance").textContent = careful(answer.damaged);
    find("photo-gauge").style.strokeDashoffset = 100 - answer.damaged * 100;
    find("photo-gauge").style.stroke = answer.damaged >= 0.5 ? "#e0633a" : "#2f9e73";
    find("photo-text").textContent = answer.damaged >= 0.5 ? "looks damaged" : "looks fine";
  } catch (error) {
    find("photo-error").textContent = explain(error);
  }
}

async function checkAddress(address) {
  checkPhoto(await (await fetch(address)).blob());
}

let examplePage = 0;

async function drawExamples() {
  try {
    const addresses = await callApi("/api/photo-examples?page=" + examplePage);
    find("photo-examples").replaceChildren(
      ...addresses.map((address, number) => {
        const button = make("button");
        const picture = make("img");
        picture.src = address;
        picture.alt = `Exam photo ${examplePage * 6 + number + 1}`;
        button.append(picture);
        button.onclick = () => checkAddress(address);
        return button;
      }),
    );
  } catch (error) {
    find("photo-error").textContent = explain(error);
  }
}

find("photo-file").onchange = (event) => event.target.files[0] && checkPhoto(event.target.files[0]);
find("more-photos").onclick = () => {
  examplePage += 1;
  drawExamples();
};
find("show-places").onchange = (event) => (find("photo-places").hidden = !event.target.checked);
document.querySelector('[data-page="photo-page"]').addEventListener("click", () => find("photo-examples").children.length || drawExamples());
