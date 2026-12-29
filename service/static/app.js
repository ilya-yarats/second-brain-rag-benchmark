"use strict";

const byId = id => document.getElementById(id);
const question = byId("question");
const examples = [
  question.defaultValue,
  "Under the current Flintmere escalation policy, how long does the primary responder have to acknowledge a critical page?",
  "How long is the normal grace period for temporary volumes in the environment used for Mossrelay recovery drills?",
  "What is the capital of Peru?",
];
const ms = value => value == null ? "—" : value.toLocaleString("en-US", {
  maximumFractionDigits: value < 1 ? 3 : 1,
}) + " ms";

function element(tag, text, className) {
  const el = document.createElement(tag);
  if (text != null) el.textContent = text;
  if (className) el.className = className;
  return el;
}

function svg(parent, tag, attributes) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) el.setAttribute(name, value);
  parent.append(el);
}

// Decorative contours stay separate from the measured latency series.
for (let i = 0; i < 19; i++) {
  svg(byId("contours"), "path", {
    d: "M 10 160 C 145 135 50 20 155 55 S 260 15 265 -20",
    transform: "translate(" + (5 * i) + " " + (3 * i) + ")",
    fill: "none", stroke: "currentColor",
  });
}

function plotLatency(values) {
  const spark = byId("spark");
  spark.replaceChildren();
  const n = values.length;
  byId("samples").textContent = n ? "Latency · last " + n + (n === 1 ? " request" : " requests")
                                  : "Waiting for requests";
  if (n < 2) return;
  const max = Math.max(...values, 0.001);
  const points = values.map((value, i) => [2 + 296 * i / (n - 1), 47 - value / max * 44]);
  svg(spark, "polygon", { points: "2,50 " + points.join(" ") + " 298,50", fill: "#edf2ff" });
  svg(spark, "polyline", {
    points: points.join(" "), fill: "none", stroke: "currentColor",
    "stroke-width": 1.8, "stroke-linejoin": "round",
  });
  const [cx, cy] = points[n - 1];
  svg(spark, "circle", { cx, cy, r: 2, fill: "currentColor" });
  byId("samples").textContent += " · peak " + ms(max);
}

let lastPoll = 0;
async function refresh() {
  const poll = ++lastPoll;
  const health = byId("health");
  try {
    const response = await fetch("/api/status", { cache: "no-store", signal: AbortSignal.timeout(4500) });
    if (!response.ok) throw new Error();
    const status = await response.json();
    if (poll !== lastPoll) return;
    health.textContent = status.ready ? "Ready" : "Starting";
    health.className = status.ready ? "ready" : "";
    byId("corpus").textContent = status.notes + " synthetic notes";
    for (const key of ["requests", "answered", "abstained", "errors", "model", "retriever"]) {
      byId(key).textContent = status[key];
    }
    byId("reader-label").textContent = status.mode === "generative" ? "Generator" : "Extractor";
    byId("p95").textContent = ms(status.p95_ms);
    plotLatency(status.recent_ms);
  } catch {
    if (poll !== lastPoll) return;
    health.textContent = "Offline";
    health.className = "failed";
    byId("samples").textContent = "Updates paused";
  }
}

function renderNote(note, rank, answer) {
  const card = element("details", null, note.cited ? "cited" : "");
  card.id = "note-" + note.id;
  card.open = note.cited;
  const title = element("summary");
  title.append(element("span", String(rank).padStart(2, "0"), "rank"),
    element("span", note.id, "id"), element("strong", note.title.replace(" | ", " / ")));
  if (note.cited) title.append(element("span", "Cited", "tag"));

  const body = element("p", note.body);
  if (note.cited && answer) {
    const start = note.body.toLowerCase().indexOf(answer.toLowerCase());
    if (start !== -1) {
      const end = start + answer.length;
      body.replaceChildren(note.body.slice(0, start), element("mark", note.body.slice(start, end)),
        note.body.slice(end));
    }
  }
  card.append(title, body);
  return card;
}

let lastQuestion = "";
function renderResult(data) {
  lastQuestion = question.value.trim();
  const answered = data.status === "answered";
  const cited = data.sources.filter(note => note.cited);
  const text = byId("answer-text");
  byId("outcome").textContent = answered ? "Answer" : "Abstained";
  text.textContent = answered ? data.answer : "No supported answer";
  byId("explanation").textContent = answered
    ? "Check the cited " + (cited.length === 1 ? "note" : "notes") + " below for context."
    : data.reason;
  byId("notes").replaceChildren(...data.sources.map((note, i) => renderNote(note, i + 1, data.answer)));
  for (const source of cited) {
    const link = element("a", "[" + source.id + "]");
    const note = byId("note-" + source.id);
    link.href = "#" + encodeURIComponent(note.id);
    link.addEventListener("click", () => { note.open = true; });
    text.append(link);
  }
  byId("hint").hidden = true;
  byId("count").textContent = data.sources.length + " retrieved · " + cited.length + " cited";
  byId("evidence").hidden = !data.sources.length;

  byId("total").textContent = ms(data.latency_ms);
  byId("stages").replaceChildren();
  for (const [label, duration] of [
    ["Retrieval", data.retrieval_ms],
    ["Reader", data.generation_ms],
    ["Verification", data.verification_ms],
  ]) {
    const row = element("div");
    const bar = element("meter");
    bar.max = Math.max(data.latency_ms, duration, 0.001);
    bar.value = duration;
    bar.setAttribute("aria-label", label + " in milliseconds");
    row.append(element("dt", label), element("dd", ms(duration)), bar);
    byId("stages").append(row);
  }
  byId("trace-id").textContent = data.trace_id;
  byId("copy").textContent = "Copy";
  byId("waiting").hidden = true;
  byId("trace").hidden = false;
}

const form = byId("ask-form");
const exampleButtons = document.querySelectorAll("#examples button");
exampleButtons.forEach((button, index) => button.addEventListener("click", () => {
  question.value = examples[index];
  question.setCustomValidity("");
  form.requestSubmit();
}));
question.addEventListener("input", () => {
  question.setCustomValidity("");
  const changed = lastQuestion && question.value.trim() !== lastQuestion;
  byId("previous").hidden = !changed;
  byId("previous").textContent = changed ? lastQuestion : "";
  byId("explanation").hidden = Boolean(changed);
});
question.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    form.requestSubmit();
  }
});

form.addEventListener("submit", async event => {
  event.preventDefault();
  if (question.readOnly) return;
  if (!question.value.trim()) {
    question.setCustomValidity("Enter a question.");
    question.reportValidity();
    return;
  }
  const alert = byId("error");
  alert.hidden = true;
  question.readOnly = true;
  lastQuestion = "";
  byId("previous").hidden = true;
  byId("explanation").hidden = false;
  for (const button of [byId("ask"), ...exampleButtons]) button.disabled = true;
  for (const id of ["hint", "evidence", "trace"]) byId(id).hidden = true;
  byId("waiting").hidden = false;
  byId("total").textContent = "";
  byId("outcome").textContent = "In progress";
  byId("answer-text").textContent = "Reading the notebook…";
  byId("explanation").textContent = "";
  try {
    const response = await fetch("/api/ask", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: question.value.trim() }), signal: AbortSignal.timeout(90000),
    });
    const data = await response.json();
    if (response.ok) {
      renderResult(data);
    } else {
      alert.textContent = typeof data.detail === "string" ? data.detail : "Request failed. Please try again.";
      alert.hidden = false;
    }
  } catch {
    alert.textContent = "Could not get a response. Check the service and try again.";
    alert.hidden = false;
  } finally {
    if (!alert.hidden) {
      byId("outcome").textContent = "Request failed";
      byId("answer-text").textContent = "No result available";
    }
    question.readOnly = false;
    for (const button of [byId("ask"), ...exampleButtons]) button.disabled = false;
    refresh();
  }
});

byId("copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(byId("trace-id").textContent);
    byId("copy").textContent = "Copied";
  } catch {
    const range = document.createRange();
    range.selectNodeContents(byId("trace-id"));
    window.getSelection().removeAllRanges();
    window.getSelection().addRange(range);
    byId("copy").textContent = "Selected";
  }
});

refresh();
setInterval(() => { if (!document.hidden) refresh(); }, 5000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });
