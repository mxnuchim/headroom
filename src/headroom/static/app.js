"use strict";
const $ = (id) => document.getElementById(id);
const NS = "http://www.w3.org/2000/svg";
const ACTIONS = {
  book: { label: "Book now", icon: "M7 1 13.5 13H.5Z", colour: "--book" },
  plan: { label: "Plan ahead", icon: "M7 .5 13.5 7 7 13.5.5 7Z", colour: "--plan" },
  run: { label: "Keep running", icon: "M7 1a6 6 0 1 0 0 12A6 6 0 0 0 7 1Z", colour: "--run" },
};
let fleet, filter = "all", chosen = null, request = 0;

function el(tag, attrs = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) k === "class" ? (node.className = v) : node.setAttribute(k, v);
  node.append(...kids);
  return node;
}
function svg(tag, attrs = {}, text) {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
}
function tag(action) {
  const a = ACTIONS[action];
  const icon = svg("svg", { viewBox: "0 0 14 14", "aria-hidden": "true" });
  const mark = svg("path", { d: a.icon });
  mark.style.fill = `var(${a.colour})`;
  icon.append(mark);
  return el("span", { class: "tag" }, icon, a.label);
}
const round = (v) => Math.round(v);
const upTo = (v) => (v >= fleet.limit - 0.05 ? `${fleet.limit} or more` : String(round(v)));
const range = (u) => (round(u.low) >= fleet.limit ? `${fleet.limit} or more` : `${round(u.low)} to ${upTo(u.high)}`);
const need = () => fleet.notice + fleet.window;

function showTip(event, text) {
  const tip = $("tip");
  tip.textContent = text;
  tip.hidden = false;
  const x = Math.min(event.clientX + 14, innerWidth - tip.offsetWidth - 8);
  tip.style.left = `${Math.max(8, x)}px`;
  tip.style.top = `${Math.max(8, event.clientY - tip.offsetHeight - 12)}px`;
}
const hideTip = () => { $("tip").hidden = true; };

/* The strip in each row: likely range as a bar, estimate as a dot, windows as thin lines. */
function strip(u, width, height, axis) {
  const x = (v) => 8 + (v / fleet.limit) * (width - 16);
  const s = svg("svg", { viewBox: `0 0 ${width} ${height}`, height, "aria-hidden": "true" });
  if (axis) {
    s.append(svg("text", { x: x(0), y: 14 }, "Now"));
    s.append(svg("text", { x: x(need()), y: 14, "text-anchor": "middle" }, `${need()}`));
    s.append(svg("text", { x: x(fleet.limit), y: 14, "text-anchor": "end" }, `${fleet.limit}+ cycles`));
    s.append(svg("line", { x1: x(need()), x2: x(need()), y1: 19, y2: height, class: "ref" }));
    return s;
  }
  for (let w = fleet.window; w < fleet.limit; w += fleet.window)
    s.append(svg("line", { x1: x(w), x2: x(w), y1: 0, y2: height, class: "window" }));
  s.append(svg("line", { x1: x(need()), x2: x(need()), y1: 0, y2: height, class: "ref" }));
  s.append(svg("rect", { x: x(u.low), y: height / 2 - 6, width: Math.max(3, x(u.high) - x(u.low)), height: 12, rx: 4, class: "bar" }));
  s.append(svg("circle", { cx: x(u.rul), cy: height / 2, r: 5, class: "dot" }));
  return s;
}

function drawFleet() {
  const count = (a) => fleet.units.filter((u) => u.action === a).length;
  $("lead").textContent = `${count("book")} of ${fleet.units.length} units may not last past the next shutdown you can still book. ` +
    `A job needs ${fleet.notice} cycles' notice and shutdowns come every ${fleet.window}, so ${need()} cycles is the dashed line. ` +
    "Bars show the likely range of cycles left; dots show the estimate.";
  $("filters").replaceChildren(...["all", "book", "plan", "run"].map((f) => {
    const b = el("button", { type: "button", "aria-pressed": String(filter === f) },
      f === "all" ? "All" : tag(f), el("span", {}, String(f === "all" ? fleet.units.length : count(f))));
    b.onclick = () => { filter = f; drawFleet(); };
    return b;
  }));
  const wide = $("rows").clientWidth;
  const width = Math.max(90, wide - (innerWidth <= 480 ? 170 : 218));
  $("scale").replaceChildren(el("span", {}, "Unit"), strip(null, width, 26, true), el("span", {}, "Action"));
  $("rows").replaceChildren(...fleet.units.filter((u) => filter === "all" || u.action === filter).map((u) => {
    const text = `Unit ${u.unit}: about ${upTo(u.rul)} cycles left, likely ${range(u)}`;
    const b = el("button", { type: "button", class: "row", "aria-pressed": String(chosen === u.unit),
      "aria-label": `${text}. ${ACTIONS[u.action].label}.` },
      el("b", {}, `Unit ${u.unit}`), strip(u, width, 44), tag(u.action));
    b.onclick = () => choose(u.unit, true);
    b.onpointermove = (e) => { if (e.pointerType === "mouse") showTip(e, text); };
    b.onpointerleave = hideTip;
    return el("li", {}, b);
  }));
}

function lineChart({ x, y, low, high, min, max, height, width, reference, format, label, ticks }) {
  const pad = { l: 46, r: 12, t: 10, b: 22 };
  const px = (i) => pad.l + ((x[i] - x[0]) / Math.max(1, x[x.length - 1] - x[0])) * (width - pad.l - pad.r);
  const py = (v) => pad.t + (1 - (v - min) / (max - min)) * (height - pad.t - pad.b);
  const s = svg("svg", { class: "chart", viewBox: `0 0 ${width} ${height}`, height, role: "img", "aria-label": label });
  for (const v of ticks || [min, (min + max) / 2, max]) {
    s.append(svg("line", { x1: pad.l, x2: width - pad.r, y1: py(v), y2: py(v), class: "grid" }));
    s.append(svg("text", { x: pad.l - 6, y: py(v) + 4, "text-anchor": "end" }, format(v)));
  }
  s.append(svg("text", { x: pad.l, y: height - 4 }, `Cycle ${x[0]}`));
  s.append(svg("text", { x: width - pad.r, y: height - 4, "text-anchor": "end" }, `Cycle ${x[x.length - 1]}`));
  const path = (v) => v.map((d, i) => `${i ? "L" : "M"}${px(i).toFixed(1)} ${py(d).toFixed(1)}`).join("");
  if (low) {
    const back = low.map((_, i) => low.length - 1 - i).map((i) => `L${px(i).toFixed(1)} ${py(low[i]).toFixed(1)}`).join("");
    s.append(svg("path", { d: `${path(high)}${back}Z`, class: "area" }));
  }
  if (reference) {
    s.append(svg("line", { x1: pad.l, x2: width - pad.r, y1: py(reference), y2: py(reference), class: "ref" }));
    s.append(svg("text", { x: pad.l + 4, y: py(reference) - 5 }, `Notice needed: ${reference}`));
  }
  s.append(svg("path", { d: path(y), class: "line" }));
  const last = y.length - 1;
  const cross = svg("line", { y1: pad.t, y2: height - pad.b, class: "cross", visibility: "hidden" });
  const dot = svg("circle", { cx: px(last), cy: py(y[last]), r: 5, class: "dot" });
  s.append(cross, dot);
  s.onpointermove = (e) => {
    const box = s.getBoundingClientRect();
    const at = ((e.clientX - box.left) / box.width) * width;
    const share = Math.min(1, Math.max(0, (at - pad.l) / (width - pad.l - pad.r)));
    const i = Math.round(share * last);
    cross.setAttribute("x1", px(i)); cross.setAttribute("x2", px(i)); cross.setAttribute("visibility", "visible");
    dot.setAttribute("cx", px(i)); dot.setAttribute("cy", py(y[i]));
    showTip(e, `Cycle ${x[i]}: ${format(y[i])}${low ? `, likely ${round(low[i])} to ${upTo(high[i])}` : ""}`);
  };
  s.onpointerleave = () => {
    cross.setAttribute("visibility", "hidden");
    dot.setAttribute("cx", px(last)); dot.setAttribute("cy", py(y[last]));
    hideTip();
  };
  return s;
}

function advice(now) {
  if (now.action === "book") return `Book this unit now. ${round(now.low) < 1 ? "It could fail at any time" : `It may last only ${round(now.low)} more cycles`}, and a job can take up to ${need()} cycles to arrange.`;
  if (now.action === "plan") return `Reserve spares and crew. It may last only ${round(now.low)} more cycles, which leaves little slack after the ${need()} a job can take.`;
  return `No booking needed yet. It should last at least ${round(now.low)} more cycles.`;
}

function drawUnit(d) {
  const now = d.now, box = $("unit"), width = Math.max(280, box.clientWidth - (innerWidth <= 1000 ? 32 : 48));
  const small = innerWidth <= 480 ? width : (width - 20) / 2;
  const effects = now.contributors.map((c) => el("li", {}, el("span", {}, c.name),
    el("span", {}, `${c.effect_cycles < 0 ? "Shortens" : "Extends"} it by ${Math.abs(c.effect_cycles).toFixed(1)}`)));
  const trends = d.sensors.map((s) => {
    const lo = Math.min(...s.values), hi = Math.max(...s.values), gap = (hi - lo || 1) * 0.08;
    const digits = hi - lo < 1 ? 2 : hi - lo < 20 ? 1 : 0;
    return el("figure", {}, el("figcaption", {}, s.unit ? `${s.name} (${s.unit})` : s.name),
      lineChart({ x: d.history.cycle, y: s.values, min: lo - gap, max: hi + gap, height: 130, width: small,
        format: (v) => v.toFixed(digits), label: `${s.name} from cycle 1 to ${d.history.cycle.length}` }));
  });
  const rows = d.history.cycle.map((c, i) => el("tr", {}, ...[c, round(d.history.estimate[i]), round(d.history.low[i]), upTo(d.history.high[i])]
    .map((v) => el("td", {}, String(v))))).reverse();
  box.replaceChildren(
    el("div", { class: "unit-head" }, el("h2", { id: "unit-title" }, `Unit ${d.unit}`), tag(now.action)),
    el("p", { class: "big" }, upTo(now.rul), " ", el("small", {}, "cycles left, estimated")),
    el("p", { class: "range" }, `Likely range: ${range(now)} cycles`),
    el("p", { class: "advice" }, advice(now)),
    ...now.warnings.map((w) => el("p", { class: "warn" }, w)),
    el("h3", {}, "How the estimate has changed"),
    el("p", { class: "hint" }, `The shaded band is the likely range. This tool does not look further than ${fleet.limit} cycles ahead.`),
    lineChart({ x: d.history.cycle, y: d.history.estimate, low: d.history.low, high: d.history.high, min: 0, max: fleet.limit,
      height: 210, width, reference: need(), ticks: [0, 50, 100], format: (v) => String(round(v)), label: `Estimated cycles left for unit ${d.unit}` }),
    el("h3", {}, "Readings behind this estimate"),
    el("p", { class: "hint" }, "How much each reading moves the estimate compared with a healthy unit, in cycles. This is a pointer for inspection, not a diagnosis."),
    effects.length ? el("ul", { class: "behind" }, ...effects) : el("p", {}, "All readings look like those of a healthy unit."),
    el("h3", {}, "Sensor trends"),
    el("div", { class: "trends" }, ...trends),
    el("details", {}, el("summary", {}, "Show the estimates as a table"), el("div", { class: "table", tabindex: "0" }, el("table", {},
      el("thead", {}, el("tr", {}, ...["Cycle", "Estimate", "Low", "High"].map((h) => el("th", { scope: "col" }, h)))),
      el("tbody", {}, ...rows)))),
  );
}

async function get(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json();
}
let detail;
async function choose(unit, move) {
  chosen = unit;
  document.querySelectorAll(".row").forEach((r) => r.setAttribute("aria-pressed", String(r.querySelector("b").textContent === `Unit ${unit}`)));
  const mine = ++request;
  try {
    const d = await get(`/api/units/${unit}`);
    if (mine !== request) return;
    detail = d;
    drawUnit(d);
    if (move) { $("unit").scrollTop = 0; if (innerWidth <= 1000) $("unit").scrollIntoView(); $("unit").focus({ preventScroll: true }); }
  } catch {
    if (mine === request) $("unit").replaceChildren(el("h2", { id: "unit-title" }, `Unit ${unit}`), el("p", {}, "Could not load this unit. Check your connection, then select it again."));
  }
}
let timer, lastWidth = innerWidth;
addEventListener("resize", () => {
  if (innerWidth === lastWidth) return;
  lastWidth = innerWidth;
  clearTimeout(timer);
  timer = setTimeout(() => { if (fleet) drawFleet(); if (detail) drawUnit(detail); }, 120);
});
get("/api/fleet").then((f) => { fleet = f; chosen = f.units[0].unit; drawFleet(); return choose(chosen, false); })
  .catch(() => { $("lead").textContent = "Could not load the fleet. Reload the page to try again."; });
