import { h, hideTip, showTip } from "./dom.js";
import { LIMIT, plural, range, round, upTo } from "./format.js";
import { STATUS } from "./rules.js";

/** Redraw when the space for a chart changes width. */
function sized(box, draw) {
  let last = 0;
  new ResizeObserver(([entry]) => {
    const w = Math.round(entry.contentRect.width);
    if (w && w !== last) { const first = !last; last = w; draw(w, first); }
  }).observe(box);
}

/**
 * Every unit as a vertical bar: the likely range, with the estimate marked on it, shortest life first.
 * The dashed line is the notice a job needs. A bar that reaches below it has run out of headroom.
 */
export function headroomChart(units, { need, height = 320, onpick, statusOf = (u) => u.action, name = "Headroom by unit", axis = true }) {
  const list = [...units].sort((a, b) => a.low - b.low || a.rul - b.rul);
  const say = h("p", { class: "sr", "aria-live": "polite" });
  const box = h("div", { class: "chart headroom", tabindex: "0", role: "group", "aria-label": `${name}. ${list.length} units, shortest life first. Use the left and right arrow keys to read each unit${onpick ? " and Enter to open it" : ""}.` });
  let bars = [], line, y, at = -1, only = null, slot = 1, left = 0;
  const pad = { l: axis ? 44 : 0, r: 4, t: 12, b: axis ? 28 : 4 };

  const paint = () => bars.forEach((g, i) => {
    const s = statusOf(list[i]);
    g.setAttribute("class", `u ${s}${only && only !== s ? " dim" : ""}${i === at ? " on" : ""}`);
  });
  const read = (i, x, top, ...more) => {
    if (i !== at) { at = i; paint(); }
    const u = list[i];
    showTip(x, top, `Unit ${u.unit}: ${STATUS[statusOf(u)].label}`, `About ${upTo(u.rul)} cycles left`, `Likely ${range(u)}`, ...more);
  };
  const clear = () => { at = -1; paint(); hideTip(); };

  function draw(width, first) {
    slot = (width - pad.l - pad.r) / list.length; left = pad.l;
    y = (v) => pad.t + (1 - v / LIMIT) * (height - pad.t - pad.b);
    const w = Math.max(1.6, slot * 0.62), svg = h("svg", { class: "plot", viewBox: `0 0 ${width} ${height}`, height, "aria-hidden": "true" });
    if (axis) for (const v of [0, 50, 100]) svg.append(h("line", { class: "grid", x1: pad.l, x2: width - pad.r, y1: y(v), y2: y(v) }), h("text", { x: pad.l - 8, y: y(v) + 4, "text-anchor": "end" }, String(v)));
    bars = list.map((u, i) => {
      const x = pad.l + slot * i + (slot - w) / 2, tall = Math.max(2, y(u.low) - y(u.high));
      return h("g", {}, h("rect", { class: "span", x, width: w, y: y(u.high), height: tall, rx: Math.min(3, w / 2) }),
        h("rect", { class: "mid", x, width: w, y: y(u.rul) - 1.75, height: 3.5, rx: 1 }));
    });
    line = h("g", { class: "needline" }, h("line", { class: "need", x1: pad.l, x2: width - pad.r, y1: 0, y2: 0 }));
    svg.append(h("g", { class: first ? "reveal" : "" }, ...bars), line);
    if (axis) svg.append(h("text", { x: pad.l + 6, y: pad.t + 4 }, "Cycles left"), h("text", { x: pad.l, y: height - 6 }, "Shortest life"), h("text", { x: width - pad.r, y: height - 6, "text-anchor": "end" }, "Longest life"));
    box.replaceChildren(svg, say);
    paint(); place();
  }
  const place = () => { if (line) line.style.transform = `translateY(${y(need)}px)`; };
  const nearest = (e) => {
    const r = box.getBoundingClientRect();
    return Math.max(0, Math.min(list.length - 1, Math.floor((e.clientX - r.left - left) / slot)));
  };
  box.addEventListener("pointermove", (e) => read(nearest(e), e.clientX, e.clientY));
  box.addEventListener("pointerleave", clear);
  box.addEventListener("blur", clear);
  /* A fingertip covers several bars, so the first tap names a unit and a second tap opens it. */
  let tapped = -1;
  if (onpick) box.addEventListener("click", (e) => {
    const i = nearest(e);
    if (e.pointerType === "touch" && i !== tapped) { tapped = i; read(i, e.clientX, e.clientY, "Tap again to open"); return; }
    hideTip(); onpick(list[i]);
  });
  box.addEventListener("keydown", (e) => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (step) {
      e.preventDefault();
      const i = Math.max(0, Math.min(list.length - 1, at + step)), r = box.getBoundingClientRect(), u = list[i];
      read(i, r.left + left + slot * i, r.top + y(u.high));
      say.textContent = `Unit ${u.unit}, ${STATUS[statusOf(u)].label}, about ${upTo(u.rul)} cycles left, likely ${range(u)}`;
    } else if (e.key === "Enter" && at >= 0 && onpick) { hideTip(); onpick(list[at]); }
  });
  sized(box, draw);
  return {
    node: box,
    /** Move the line and recolour; the bars themselves stay put. */
    update(next) { need = next.need ?? need; statusOf = next.statusOf ?? statusOf; if ("only" in next) only = next.only; if (line) { paint(); place(); } },
  };
}

/** A line over cycles, with an optional likely range, notice line, or running average drawn over faint raw values. */
export function lineChart({ x, y: values, low, high, min, max, ticks, height = 280, need, average, format = (v) => String(round(v)), name }) {
  const box = h("div", { class: "chart", tabindex: "0", role: "group", "aria-label": `${name}. Use the left and right arrow keys to read each cycle.` });
  const say = h("p", { class: "sr", "aria-live": "polite" }), last = values.length - 1;
  let at = last, px, py, cross, dot, band = true, draw;
  const smooth = average && values.map((_, i) => { const part = values.slice(Math.max(0, i - average + 1), i + 1); return part.reduce((a, b) => a + b, 0) / part.length; });
  const words = (i) => [`${format(values[i])}${low ? " cycles left" : ""}`, low && band ? `Likely ${round(low[i])} to ${upTo(high[i])}` : null].filter(Boolean);
  const move = (i, cx, cy) => {
    at = i;
    for (const k of ["x1", "x2"]) cross.setAttribute(k, px(i));
    cross.setAttribute("visibility", "visible"); dot.setAttribute("cx", px(i)); dot.setAttribute("cy", py(values[i]));
    showTip(cx, cy, `Cycle ${x[i]}`, ...words(i));
  };
  const rest = () => { at = last; hideTip(); if (cross) { cross.setAttribute("visibility", "hidden"); dot.setAttribute("cx", px(last)); dot.setAttribute("cy", py(values[last])); } };
  let width = 0;
  draw = (w, first) => {
    width = w;
    const pad = { l: 48, r: 10, t: 12, b: 28 };
    px = (i) => pad.l + (i / Math.max(1, last)) * (w - pad.l - pad.r);
    py = (v) => pad.t + (1 - (v - min) / (max - min)) * (height - pad.t - pad.b);
    const svg = h("svg", { class: "plot", viewBox: `0 0 ${w} ${height}`, height, "aria-hidden": "true" });
    for (const v of ticks) svg.append(h("line", { class: "grid", x1: pad.l, x2: w - pad.r, y1: py(v), y2: py(v) }), h("text", { x: pad.l - 8, y: py(v) + 4, "text-anchor": "end" }, format(v)));
    const path = (list) => list.map((v, i) => `${i ? "L" : "M"}${px(i).toFixed(1)} ${py(v).toFixed(1)}`).join("");
    const marks = h("g", { class: first ? "reveal" : "" });
    if (low && band) marks.append(h("path", { class: "area", d: `${path(high)}${low.map((_, i) => last - i).map((i) => `L${px(i).toFixed(1)} ${py(low[i]).toFixed(1)}`).join("")}Z` }));
    marks.append(h("path", { class: smooth ? "line raw" : "line", d: path(values) }));
    if (smooth) marks.append(h("path", { class: "line", d: path(smooth) }));
    svg.append(marks);
    if (need) svg.append(h("line", { class: "need", x1: pad.l, x2: w - pad.r, y1: py(need), y2: py(need) }), h("text", { class: "strong", x: pad.l + 6, y: py(need) - 7 }, `Notice needed: ${need}`));
    svg.append(h("text", { x: pad.l, y: height - 6 }, `Cycle ${x[0]}`), h("text", { x: w - pad.r, y: height - 6, "text-anchor": "end" }, `Cycle ${x[last]}`));
    cross = h("line", { class: "cross", y1: pad.t, y2: height - pad.b, visibility: "hidden" });
    dot = h("circle", { class: "dot", r: 5.5, cx: px(last), cy: py(values[last]) });
    svg.append(cross, dot);
    box.replaceChildren(svg, say);
    box.onpointermove = (e) => {
      const r = box.getBoundingClientRect();
      move(Math.round(Math.max(0, Math.min(1, (e.clientX - r.left - pad.l) / (w - pad.l - pad.r))) * last), e.clientX, e.clientY);
    };
  };
  box.addEventListener("pointerleave", rest);
  box.addEventListener("blur", rest);
  box.addEventListener("keydown", (e) => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!step) return;
    e.preventDefault();
    const i = Math.max(0, Math.min(last, at + step)), r = box.getBoundingClientRect();
    move(i, r.left + px(i), r.top + py(values[i]));
    say.textContent = `Cycle ${x[i]}: ${words(i).join(", ")}`;
  });
  sized(box, draw);
  return { node: box, showRange(on) { band = on; if (width) draw(width, false); } };
}

/** Estimate against what really happened, one dot per unit. On the line means exactly right. */
export function truthChart(points, { height = 380, onpick }) {
  const box = h("div", { class: "chart truth", role: "img", "aria-label": `Estimate against actual cycles left for ${points.length} units. Dots near the diagonal line were estimated well.` });
  let only = false, px, py, dots = [];
  const paint = () => dots.forEach((d, i) => d.setAttribute("class", `p${points[i].inside ? "" : " miss"}${only && points[i].inside ? " dim" : ""}`));
  sized(box, (w, first) => {
    const pad = { l: 48, r: 12, t: 12, b: 48 };
    px = (v) => pad.l + (v / LIMIT) * (w - pad.l - pad.r); py = (v) => pad.t + (1 - v / LIMIT) * (height - pad.t - pad.b);
    const svg = h("svg", { class: "plot", viewBox: `0 0 ${w} ${height}`, height });
    for (const v of [0, 25, 50, 75, 100, 125]) svg.append(h("line", { class: "grid", x1: px(0), x2: px(LIMIT), y1: py(v), y2: py(v) }), h("text", { x: pad.l - 8, y: py(v) + 4, "text-anchor": "end" }, String(v)), h("text", { x: px(v), y: height - 28, "text-anchor": "middle" }, String(v)));
    svg.append(h("line", { class: "need", x1: px(0), y1: py(0), x2: px(LIMIT), y2: py(LIMIT) }), h("text", { x: px(LIMIT / 2), y: height - 6, "text-anchor": "middle" }, "Cycles the unit really had left"), h("text", { x: pad.l + 6, y: pad.t + 16 }, "Estimated cycles left"));
    dots = points.map((p) => h("circle", { cx: px(p.truth), cy: py(p.rul), r: 6 }));
    svg.append(h("g", { class: first ? "reveal" : "" }, ...dots));
    box.replaceChildren(svg); paint();
  });
  const near = (e) => {
    const r = box.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    let best = null, d = 22;
    for (const p of points) { const q = Math.hypot(px(p.truth) - x, py(p.rul) - y); if (q < d && !(only && p.inside)) { d = q; best = p; } }
    return best;
  };
  box.addEventListener("pointermove", (e) => {
    const p = near(e);
    box.classList.toggle("hit", Boolean(p));
    if (!p) return hideTip();
    const gap = round(p.rul) - p.truth;
    showTip(e.clientX, e.clientY, `Unit ${p.unit}`, `Estimated ${upTo(p.rul)}, likely ${range(p)}`, `Really had ${upTo(p.truth)}`, gap ? `${plural(Math.abs(gap), "cycle")} too ${gap > 0 ? "long" : "short"}` : "Exactly right");
  });
  box.addEventListener("pointerleave", hideTip);
  box.addEventListener("click", (e) => { const p = near(e); if (p) { hideTip(); onpick(p); } });
  return { node: box, missesOnly(on) { only = on; paint(); } };
}
