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
    element("p", "3. Review estimated fares, hotel sources, and any weather notes. Check availability and prices before booking. You can bookmark ideas and save finished plans in My trips on this browser.")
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
  for (const field of ["origin", "dates", "travelers", "budget"]) {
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
    openPanel(field === "origin" ? "Leaving from" : control.dataset.label);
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
      if (field === "budget" || field === "origin") {
        const input = field === "origin" ? form.elements.city : form.elements.amount;
        value.label = input.value.trim();
        if (!value.label) {
          input.value = "";
          return input.reportValidity();
        }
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

// MCP tools can return content blocks, plain text, or JSON inside a text block.
function asText(value) {
  if (typeof value === "string") return value.trim();
  if (Array.isArray(value)) return value.map(asText).filter(Boolean).join("\n\n");
  return typeof value?.text === "string" ? value.text.trim() : "";
}

function inline(node, text) {
  const parts = text.split("**");
  parts.forEach((part, index) => node.append(index % 2 ? element("strong", part) : part));
}

function renderText(article, value) {
  const lines = asText(value).split(/\r?\n/).map(line => line.trim());
  const cells = line => line.replace(/^\||\|$/g, "").split("|").map(cell => cell.trim());
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!line || /^[-*]{3,}$/.test(line)) continue;
    if (line.includes("|") && lines[i+1]?.includes("|") &&
        cells(lines[i+1]).every(cell => /^:?-+:?$/.test(cell))) {
      const wrapper = element("div", "", "table-wrap");
      const table = element("table");
      const addRow = (row, tag) => {
        const tr = table.insertRow();
        for (const text of cells(row)) {
          const cell = element(tag);
          inline(cell, text);
          tr.append(cell);
        }
      };
      addRow(line, "th");
      i++;
      while (lines[i+1]?.includes("|")) addRow(lines[++i], "td");
      wrapper.append(table);
      article.append(wrapper);
      continue;
    }
    const heading = /^#{1,6}\s|^(?:\d+[.)]\s*)?\*\*[^*]+\*\*:?$|^Day \d+\b/i.test(line);
    const node = element(heading ? "h3" : "p");
    inline(node, line.replace(/^#{1,6}\s+/, "").replace(/^[-*] /, "• "));
    article.append(node);
  }
}

function renderFlights(article, value) {
  const text = asText(value);
  if (!text || /^(error|AVIATIONSTACK_API_KEY|flight info unav)/i.test(text)) {
    return article.append(element("p", "Flight guidance is unavailable for this route."));
  }
  article.append(element("p", "Fares and durations are estimates. Confirm schedules and prices with the airline.", "note"));
  renderText(article, text);
}

function renderHotels(article, value) {
  function source(title, url, description) {
    const card = element("section", "", "source");
    const heading = element("h3", title || "Hotel information");
    if (typeof url === "string" && /^https?:\/\/\S+$/i.test(url.trim())) {
      const link = element("a", title || url);
      link.href = url.trim();
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      heading.replaceChildren(link);
    }
    card.append(heading);
    if (description) renderText(card, description);
    article.append(card);
  }

  function read(data) {
    if (Array.isArray(data)) return data.forEach(read);
    if (data?.results) return read(data.results);
    if (data?.url || data?.title) return source(data.title, data.url, data.content || data.snippet);
    if (data?.text) return read(data.text);
    if (typeof data !== "string" || !data.trim()) return;
    const text = data.trim();
    if (/^[\[{]/.test(text)) {
      try { return read(JSON.parse(text)); } catch { /* Fall back to formatted text. */ }
    }
    for (const block of text.split(/\r?\n\s*\n(?=\d+\. |Title:)/i)) {
      const [title, second, ...body] = block.split(/\r?\n/);
      const url = second?.trim().replace(/^URL:\s*/i, "");
      if (/^https?:\/\//i.test(url)) {
        source(title.replace(/^Title:\s*/i, ""), url, body.join("\n").replace(/^Content:\s*/i, ""));
      } else {
        renderText(article, block);
      }
    }
  }

  read(value);
  if (!article.childElementCount) article.append(element("p", "No hotel sources were returned."));
}

// Saved plans from before structured weather may only have a summary.
function weatherSummary(plan) {
  const lines = asText(plan.answer).split(/\r?\n/);
  const clean = line => line.replace(/[#*_]/g, "").trim();
  const start = lines.findIndex(line => /^(?:4[.)]\s*)?(?:local |destination |current )?weather\b/i.test(clean(line)));
  if (start < 0) return "";
  const rest = lines.slice(start + 1);
  const end = rest.findIndex(line => /^(?:[5-7][.)]\s*|day.by.day|day 1\b|itinerary|estimated budget|final recommendations)/i.test(clean(line)));
  return [lines[start], ...rest.slice(0, end < 0 ? undefined : end)].join("\n");
}

function renderWeather(article, weather) {
  if (typeof weather === "string") {
    article.append(element("p", "Weather notes from your saved plan.", "note"));
    return renderText(article, weather);
  }
  const {city, current, forecast = []} = weather;
  if (!current && !forecast.length) {
    return article.append(element("p", "Weather data was unavailable when this trip was planned. Check a local forecast before departure.", "note"));
  }
  if (current) {
    const panel = element("section", "", "conditions");
    panel.append(element("h3", city || "Current conditions"),
      element("div", Math.round(current.temperature_c) + "°C", "temperature"),
      element("p", current.condition));
    const metrics = [
      ["Feels like", current.feels_like_c, "°C"],
      ["Humidity", current.humidity, "%"],
      ["Wind", current.wind_speed, " m/s"]
    ];
    const stats = element("div", "", "metrics");
    for (const [name, value, unit] of metrics) {
      if (!Number.isFinite(value)) continue;
      const metric = element("div", name);
      metric.append(element("b", value + unit));
      stats.append(metric);
    }
    panel.append(stats);
    if (current.observed_at) {
      const observed = new Date(current.observed_at * 1000);
      panel.append(element("small", "Observed " + observed.toUTCString()));
    }
    article.append(panel);
  } else {
    article.append(element("h3", city || "Destination"), element("p", "Current conditions unavailable."));
  }
  if (forecast.length) {
    article.append(element("h3", "Short-term forecast · UTC"));
    const grid = element("div", "", "forecast");
    for (const slot of forecast) {
      const time = new Date(slot.datetime.replace(" ", "T") + "Z");
      const label = time.toLocaleString("en-GB", {
        day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", timeZone: "UTC"
      });
      const card = element("div");
      card.append(element("small", label), element("b", Math.round(slot.temperature) + "°C"),
        element("span", slot.weather));
      grid.append(card);
    }
    article.append(grid);
  } else {
    article.append(element("p", "Short-term forecast unavailable."));
  }
  article.append(element("p", "OpenWeather snapshot from when this plan was created. Check conditions again before departure.", "note"));
}

function showPlan(item) {
  openPanel("Your trip plan", true);
  const {plan, text, settings} = item;
  const summary = element("div", "", "trip-summary");
  summary.append(element("p", text));
  const details = Object.values(settings || {}).filter(Boolean).map(item => item.label);
  if (details.length) summary.append(element("small", details.join("  ·  ")));
  const actions = element("div", "", "row actions");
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
  const weather = plan.weather_results || weatherSummary(plan);
  if (weather) sections.push(["Weather", renderWeather, weather]);
  for (const [name, render, data] of sections) {
    const tab = button(name, () => {
      for (const other of tabs.children) {
        other.classList.toggle("selected", other === tab);
        other.setAttribute("aria-pressed", other === tab);
      }
      article.replaceChildren();
      article.setAttribute("aria-label", name);
      render(article, data);
    });
    tabs.append(tab);
  }
  content.append(summary, actions, tabs, article);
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
  const {origin, dates, travelers, budget} = choices;
  const message = [text, origin && `Depart from ${origin.label}.`, dates && `Travel dates: ${dates.start} to ${dates.end}.`,
    travelers?.label, budget && "Total budget: " + budget.label].filter(Boolean).join("\n");
  pending?.abort();
  const controller = new AbortController();
  pending = controller;
  openPanel("Planning your trip…");
  content.append(element("div", "", "loader"), element("p", "TripMate is gathering flight advice, hotel options, and weather information for your itinerary. This may take a minute."));
  try {
    const response = await fetch("/api/travel", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({message, thread_id: thread}), signal: controller.signal
    });
    if (!response.ok) throw new Error();
    const plan = await response.json();
    if (!plan.success || !asText(plan.answer)) throw new Error();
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
