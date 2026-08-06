const CATEGORY_LABELS = {
  studio: "Studio",
  association: "Associazione",
  gym: "Palestra",
  masseria: "Masseria",
  beach_club: "Beach club / spiaggia",
  park: "Parco",
};

const DISCIPLINE_LABELS = {
  yoga: "Yoga",
  pilates: "Pilates",
  both: "Yoga & Pilates",
};

const DAY_ORDER = ["Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato", "Domenica"];

const state = {
  discipline: "",
  category: "",
  days: new Set(),
};

let sourcesData = [];

async function init() {
  const res = await fetch("data/events.json");
  const data = await res.json();
  sourcesData = data.sources || [];

  document.getElementById("lastUpdated").textContent = data.generated_at
    ? `Ultimo aggiornamento: ${formatDateTime(data.generated_at)}`
    : "";

  buildFilterChips(sourcesData);
  render();
}

function formatDateTime(iso) {
  try {
    return new Date(iso).toLocaleString("it-IT", {
      day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

function buildFilterChips(sources) {
  const disciplines = [...new Set(sources.map((s) => s.discipline))];
  const categories = [...new Set(sources.map((s) => s.category))];

  fillSelect("disciplineSelect", disciplines, DISCIPLINE_LABELS, "Tutte", (value) => {
    state.discipline = value;
    render();
  });
  fillSelect("categorySelect", categories, CATEGORY_LABELS, "Tutti", (value) => {
    state.category = value;
    render();
  });

  const dayWrap = document.getElementById("dayFilters");
  DAY_ORDER.forEach((day) => dayWrap.appendChild(makeChip(day.slice(0, 3), () => toggle(state.days, day))));
}

function fillSelect(id, values, labels, allLabel, onChange) {
  const select = document.getElementById(id);
  const allOption = document.createElement("option");
  allOption.value = "";
  allOption.textContent = allLabel;
  select.appendChild(allOption);
  values.forEach((v) => {
    const option = document.createElement("option");
    option.value = v;
    option.textContent = labels[v] || v;
    select.appendChild(option);
  });
  select.addEventListener("change", (e) => onChange(e.target.value));
}

function makeChip(label, onToggle) {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "chip";
  btn.textContent = label;
  btn.addEventListener("click", () => {
    btn.classList.toggle("active");
    onToggle();
    render();
  });
  return btn;
}

function toggle(set, value) {
  if (set.has(value)) set.delete(value);
  else set.add(value);
}

function sourceMatchesFilters(source) {
  if (state.discipline && source.discipline !== state.discipline) return false;
  if (state.category && source.category !== state.category) return false;
  return true;
}

function entryMatchesFilters(entry) {
  if (state.days.size) {
    const entryDays = entry.days || [];
    const overlaps = entryDays.some((d) => state.days.has(d));
    if (!overlaps) return false;
  }
  return true;
}

function dayIndex(day) {
  const i = DAY_ORDER.indexOf(day);
  return i === -1 ? 99 : i;
}

function formatDaysOrDate(entry) {
  if (entry.type === "event") {
    const start = formatDate(entry.date);
    const end = entry.date_end ? formatDate(entry.date_end) : null;
    return end && end !== start ? `${start} – ${end}` : start;
  }
  return entry.days && entry.days.length
    ? [...entry.days].sort((a, b) => dayIndex(a) - dayIndex(b)).join(", ")
    : "";
}

function formatTimes(entry) {
  return entry.times && entry.times.length ? entry.times.join(", ") : "";
}

const CLOCK_ICON_SVG =
  '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 3"/></svg>';

function formatDate(iso) {
  try {
    return new Date(iso + "T00:00:00").toLocaleDateString("it-IT", { day: "2-digit", month: "short", year: "numeric" });
  } catch {
    return iso;
  }
}

function render() {
  const list = document.getElementById("eventList");
  list.innerHTML = "";

  const okSources = sourcesData.filter((s) => s.status === "ok" && s.entries && s.entries.length);
  const filteredSources = okSources.filter(sourceMatchesFilters);

  const cards = filteredSources
    .flatMap((source) => source.entries.filter(entryMatchesFilters).map((entry) => ({ source, entry })))
    .sort((a, b) => {
      if (a.entry.type !== b.entry.type) return a.entry.type === "event" ? -1 : 1;
      if (a.entry.type === "recurring") return dayIndex((a.entry.days || [])[0]) - dayIndex((b.entry.days || [])[0]);
      return (a.entry.date || "").localeCompare(b.entry.date || "");
    });

  cards.forEach(({ source, entry }) => list.appendChild(renderEventCard(source, entry)));

  // Venues with no auto-detected schedule still get a tile, minus the day filter
  // (there's no day data to match against, so a day filter can't confirm they belong).
  let noScheduleVenues = [];
  if (!state.days.size) {
    noScheduleVenues = sourcesData
      .filter((s) => s.status !== "ok" || !s.entries || !s.entries.length)
      .filter(sourceMatchesFilters);
    noScheduleVenues.forEach((source) => list.appendChild(renderNoScheduleCard(source)));
  }

  const total = cards.length + noScheduleVenues.length;
  document.getElementById("resultsCount").textContent = total
    ? `${cards.length} eventi · ${noScheduleVenues.length} altri luoghi`
    : "";

  if (!total) {
    const empty = document.createElement("p");
    empty.className = "no-results";
    empty.textContent = "Nessun corso trovato con questi filtri. Prova a rimuoverne qualcuno.";
    list.appendChild(empty);
  }
}

function renderEventCard(source, entry) {
  const card = document.createElement("article");
  card.className = "event-card";

  const content = document.createElement("div");
  content.className = "event-card-content";

  const title = document.createElement("h3");
  title.className = "event-title";
  const titleLink = document.createElement("a");
  titleLink.href = source.source_url;
  titleLink.target = "_blank";
  titleLink.rel = "noopener noreferrer";
  titleLink.textContent = entry.title;
  title.appendChild(titleLink);
  content.appendChild(title);

  const when = document.createElement("div");
  when.className = "event-when" + (entry.type === "event" ? " event" : "");

  const daysLabel = document.createElement("span");
  daysLabel.className = "event-days";
  daysLabel.textContent = formatDaysOrDate(entry);
  when.appendChild(daysLabel);

  const times = formatTimes(entry);
  if (times) {
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "time-toggle";
    toggle.innerHTML = CLOCK_ICON_SVG;
    toggle.setAttribute("aria-label", "Mostra orari");
    toggle.setAttribute("aria-expanded", "false");

    const timesEl = document.createElement("span");
    timesEl.className = "event-times";
    timesEl.textContent = times;
    timesEl.hidden = true;

    toggle.addEventListener("click", () => {
      const expanded = toggle.getAttribute("aria-expanded") === "true";
      toggle.setAttribute("aria-expanded", String(!expanded));
      timesEl.hidden = expanded;
    });

    when.appendChild(toggle);
    when.appendChild(timesEl);
  }
  content.appendChild(when);

  const meta = document.createElement("div");
  meta.className = "event-meta";
  meta.appendChild(makeTag(DISCIPLINE_LABELS[source.discipline] || source.discipline, "tag-discipline"));
  meta.appendChild(makeTag(CATEGORY_LABELS[source.category] || source.category, "tag-category"));
  content.appendChild(meta);

  card.appendChild(content);
  card.appendChild(makeCardImage());

  return card;
}

function makeTag(text, cls) {
  const span = document.createElement("span");
  span.className = `tag ${cls}`;
  span.textContent = text;
  return span;
}

function makeCardImage() {
  const img = document.createElement("img");
  img.className = "event-card-image";
  img.src = "assets/card-illustration.svg";
  img.alt = "";
  img.loading = "lazy";
  return img;
}

function renderNoScheduleCard(source) {
  const card = document.createElement("article");
  card.className = "event-card event-card-no-schedule";

  const content = document.createElement("div");
  content.className = "event-card-content";

  const title = document.createElement("h3");
  title.className = "event-title";
  const titleLink = document.createElement("a");
  titleLink.href = source.source_url;
  titleLink.target = "_blank";
  titleLink.rel = "noopener noreferrer";
  titleLink.textContent = source.source_name;
  title.appendChild(titleLink);
  content.appendChild(title);

  const note = document.createElement("div");
  note.className = "event-no-schedule-note";
  note.textContent = `Orari non disponibili · ${source.city} · visita il sito`;
  content.appendChild(note);

  const meta = document.createElement("div");
  meta.className = "event-meta";
  meta.appendChild(makeTag(DISCIPLINE_LABELS[source.discipline] || source.discipline, "tag-discipline"));
  meta.appendChild(makeTag(CATEGORY_LABELS[source.category] || source.category, "tag-category"));
  content.appendChild(meta);

  card.appendChild(content);
  card.appendChild(makeCardImage());

  return card;
}

init();
