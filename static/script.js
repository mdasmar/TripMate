"use strict";

const $ = selector => document.querySelector(selector);
const dialog = $("dialog");
const content = $("#content");
const request = $("#request");
const cards = $("#cards");
const choices = {};
let thread = null;
let pending = null;

const destinations = [
  ["Kyoto, Japan", 7, "1493976040374-85c8e12f0c0e", "temples, tea houses, and local food"],
  ["Maldives", 5, "1514282401047-d79a71a590e8", "snorkeling and quiet beaches"],
  ["Paris, France", 4, "1502602898657-3e91760cbb34", "art museums, cafés, and riverside walks"],
  ["Cinque Terre, Italy", 5, "1516483638261-f4dbaf036963", "coastal hikes and village visits"],
  ["Bali, Indonesia", 6, "1537996194471-e657df975ab4", "temples and rice terraces"],
  ["Dolomites, Italy", 7, "1470770841072-f978cf4d019e", "alpine lakes and day hikes"]
];

function element(tag, text = "", className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

function button(text, handler, className = "action") {
  const node = element("button", text, className);
  node.type = "button";
  node.onclick = handler;
  return node;
}

function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const use = document.createElementNS(svg.namespaceURI, "use");
  use.setAttribute("href", "#" + name);
  svg.setAttribute("aria-hidden", "true");
  svg.append(use);
  return svg;
}

function openPanel(title, wide = false) {
  $("#title").textContent = title;
  dialog.classList.toggle("wide", wide);
  content.replaceChildren();
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
  $("#dismiss").focus();
}

$("#dismiss").onclick = () => dialog.close();
dialog.onclose = () => {
  if (!dialog.open) pending?.abort();
};
$("#help").onclick = () => {
  openPanel("How it works");
  content.append(
    element("p", "1. Describe your trip. Include your route, like “from Mumbai to Kyoto”, and what you want to do. Pick a destination below for a starting point."),
    element("p", "2. Add dates, travelers, or a total budget if you know them. Select Plan my trip to generate your itinerary."),
    element("p", "3. Review flights and hotel sources. Check availability and prices before booking. You can bookmark ideas and save finished plans in My trips on this browser.")
  );
};

let saved = [];
try {
  const entries = JSON.parse(localStorage.getItem("tripmate.v1"));
  if (Array.isArray(entries)) saved = entries;
} catch { /* Storage may be disabled. */ }

function isSaved(id) {
  return saved.some(item => item.id === id);
}

function toggleSaved(item) {
  saved = isSaved(item.id) ? saved.filter(entry => entry.id !== item.id) : [item, ...saved];
  try {
    localStorage.setItem("tripmate.v1", JSON.stringify(saved));
  } catch {
    alert("Browser storage is unavailable or full. Changes will only last until you reload.");
  }
  document.querySelectorAll(".save").forEach(node => {
    node.setAttribute("aria-pressed", isSaved(node.dataset.id));
  });
}

function editTrip(text, id = null, settings = {}) {
  dialog.close();
  thread = id;
  request.value = text;
  request.setCustomValidity("");
  for (const field of ["dates", "travelers", "budget"]) {
    updateChoice(field, settings[field]);
  }
  request.focus();
  request.scrollIntoView({block: "center"});
}

function showSaved() {
  openPanel("My trips");
  if (!saved.length) content.append(element("p", "Bookmark a destination or save a plan to see it here on this browser."));
  for (const item of saved) {
    const row = element("div", "", "entry");
    row.append(
      button(item.label, () => item.plan ? showPlan(item) : editTrip(item.text), ""),
      button("Remove", () => { toggleSaved(item); showSaved(); }, "")
    );
    content.append(row);
  }
}
$("#saved").onclick = showSaved;

for (const [place, days, photo, interests] of destinations) {
  const city = place.split(",")[0];
  const text = `Plan a ${days}-day trip to ${city}. Include ${interests}, flights, and hotels.`;
  const item = {id: place, label: place + " · " + days + " days", text};
  const card = element("div", "", "card");
  const choose = button("", () => editTrip(text), "destination");
  const image = new Image();
  image.alt = "";
  image.src = `https://images.unsplash.com/photo-${photo}?w=500&q=80`;
  const duration = element("span", days + " days", "duration");
  duration.prepend(icon("clock"));
  choose.append(image, element("span", place), duration);
  const save = button("", () => toggleSaved(item), "save");
  save.dataset.id = place;
  save.setAttribute("aria-label", "Bookmark " + place);
  save.setAttribute("aria-pressed", isSaved(place));
  save.append(icon("bookmark"));
  card.append(choose, save);
  cards.append(card);
}

function slide(direction) {
  const step = cards.children[1].offsetLeft - cards.children[0].offsetLeft;
  const end = cards.scrollWidth - cards.clientWidth;
  let left = cards.scrollLeft + direction * step;
  if (direction > 0 && cards.scrollLeft >= end - 1) left = 0;
  if (direction < 0 && cards.scrollLeft <= 1) left = end;
  cards.scrollTo({left, behavior: "smooth"});
}
$("#prev").onclick = () => slide(-1);
$("#next").onclick = () => slide(1);

function updateChoice(field, value) {
  const control = $(`[data-field="${field}"]`);
  choices[field] = value;
  control.classList.toggle("selected", !!value);
  control.querySelector("span").textContent = value?.label || control.dataset.label;
}

for (const control of document.querySelectorAll("[data-field]")) {
  const field = control.dataset.field;
  control.dataset.label = control.textContent;
  control.onclick = () => {
    openPanel(control.dataset.label);
    const form = $("#options").content.firstElementChild.cloneNode(true);
    for (const group of form.querySelectorAll(":scope > [id]")) {
      if (group.id !== field) group.remove();
    }
    content.append(form);
    for (const input of form.querySelectorAll("input")) {
      input.value = choices[field]?.[input.name] || input.value;
    }
    if (field === "dates") {
      const {start, end} = form.elements;
      const now = new Date();
      start.min = new Date(now - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
      start.oninput = () => { end.min = start.value || start.min; };
      start.oninput();
    }
    form.querySelector("button").onclick = () => {
      updateChoice(field);
      dialog.close();
    };
    form.onsubmit = event => {
      event.preventDefault();
      const value = Object.fromEntries(new FormData(form));
      if (field === "budget") {
        value.label = value.amount.trim();
        if (!value.label) return form.elements.amount.focus();
      } else if (field === "travelers") {
        value.label = value.count + (value.count === "1" ? " traveler" : " travelers");
      } else {
        const format = date => new Date(date + "T12:00").toLocaleDateString("en-GB", {day:"numeric", month:"short"});
        value.label = format(value.start) + " – " + format(value.end);
      }
      updateChoice(field, value);
      dialog.close();
    };
  };
}

// Keep model output as text, with a small subset of Markdown formatting.
function renderText(article, text) {
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line || /^[-*]{3,}$/.test(line)) continue;
    const heading = /^#{1,6}\s|^\*\*[^*]+\*\*$/.test(line);
    const node = element(heading ? "h3" : "p");
    const parts = line.replace(/^#{1,6}\s+/, "").replace(/^[-*] /, "• ").split("**");
    parts.forEach((part, index) => node.append(index % 2 ? element("strong", part) : part));
    article.append(node);
  }
}

function renderFlights(article, text) {
  if (!text || /^(error|AVIATIONSTACK_API_KEY)/i.test(text)) {
    return article.append(element("p", "Live flight data is unavailable."));
  }
  const [route, ...flights] = text.split(/\nAirline:/);
  article.append(element("p", route.trim()));
  for (const flight of flights) {
    const [info, departure, arrival] = flight.split(/\n(?:Departure|Arrival):/);
    const status = info.match(/\nStatus:(.*)/)?.[1];
    article.append(element("h3", info.split("\n")[0] + (status ? " · " + status : "")));
    for (const leg of [departure, arrival]) {
      if (!leg) continue;
      const fields = leg.split("\n").filter(row => /^-\w+:/.test(row) && !/:(None|N\/A)$/.test(row));
      article.append(element("p", fields.map(row => row.slice(1).replace(":", ": ")).join(" · ")));
    }
  }
}

function renderHotels(article, text) {
  if (!text) return article.append(element("p", "No hotel sources were returned."));
  for (const block of text.split(/\n\n(?=\d+\. )/)) {
    const [title, url, ...description] = block.split("\n");
    const heading = element("h3", title);
    if (/^https?:\/\//i.test(url?.trim())) {
      const link = element("a", title);
      link.href = url.trim();
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      heading.replaceChildren(link);
    }
    article.append(heading, element("p", description.join(" ").trim()));
  }
}

function showPlan(item) {
  openPanel("Your trip plan", true);
  const {plan, text, settings} = item;
  const actions = element("div", "", "row");
  const save = button("", () => { toggleSaved(item); refresh(); });
  function refresh() {
    save.textContent = isSaved(item.id) ? "Remove from My trips" : "Save trip";
  }
  refresh();
  actions.append(save, button("Edit request", () => editTrip(text, plan.thread_id, settings)),
    button("New trip", () => editTrip("")));
  const tabs = element("div", "", "tabs");
  const article = element("article");
  const sections = [
    ["Overview", renderText, plan.answer],
    ["Itinerary", renderText, plan.itinerary || plan.answer],
    ["Flights", renderFlights, plan.flight_results],
    ["Hotels", renderHotels, plan.hotel_results]
  ];
  for (const [name, render, data] of sections) {
    const tab = button(name, () => {
      for (const other of tabs.children) {
        other.classList.toggle("selected", other === tab);
        other.setAttribute("aria-pressed", other === tab);
      }
      article.replaceChildren();
      render(article, data);
    });
    tabs.append(tab);
  }
  content.append(actions, tabs, article);
  tabs.firstChild.click();
}

request.oninput = () => request.setCustomValidity("");
$("#planner").onsubmit = async event => {
  event.preventDefault();
  const text = request.value.trim();
  if (!text) {
    request.setCustomValidity("Describe where you want to go.");
    return request.reportValidity();
  }
  const {dates, travelers, budget} = choices;
  const message = [text, dates && `Travel dates: ${dates.start} to ${dates.end}.`,
    travelers?.label, budget && "Total budget: " + budget.label].filter(Boolean).join("\n");
  pending?.abort();
  const controller = new AbortController();
  pending = controller;
  openPanel("Planning your trip…");
  content.append(element("div", "", "loader"), element("p", "TripMate is checking flights and stays and building your itinerary. This may take a minute."));
  try {
    const response = await fetch("/api/travel", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({message, thread_id: thread}), signal: controller.signal
    });
    if (!response.ok) throw new Error();
    const plan = await response.json();
    if (!plan.success || !plan.answer) throw new Error();
    // The flight tool includes a raw provider record that the UI doesn't need to store.
    if (typeof plan.flight_results === "string") {
      plan.flight_results = plan.flight_results.replace(/^Flight:\{.*\}\r?$/gm, "");
    }
    thread = null;
    showPlan({id: String(Date.now()), label: message, text, settings: {...choices}, plan});
  } catch {
    if (controller.signal.aborted) return;
    openPanel("Couldn’t create your plan");
    content.append(element("p", "Your request is still here. Check your connection or try again later."),
      button("Try again", () => $("#planner").requestSubmit(), "primary"));
  } finally {
    if (pending === controller) pending = null;
  }
};
