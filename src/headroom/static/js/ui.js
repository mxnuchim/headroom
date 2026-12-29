/* Parts shared by the app's screens. */
import { h, icon } from "./dom.js";
import { LIMIT, round, upTo } from "./format.js";

export const head = (title, lead, ...actions) => h("header", { class: "head" }, h("div", {}, h("h1", {}, title), lead && h("p", { class: "lead" }, lead)), actions.length > 0 && h("div", { class: "actions" }, ...actions));
export const panel = (title, note, ...body) => h("section", { class: "panel" }, title && h("div", { class: "ptitle" }, h("h2", {}, title), note && h("p", { class: "note" }, note)), ...body);
export const link = (href, text, cls = "btn", ic) => h("a", { class: cls, href }, ic && icon(ic), text);

/** A row of choices where one is always on. */
export function segment(name, options, value, onpick) {
  const box = h("div", { class: "seg", role: "group", "aria-label": name });
  const paint = (v) => [...box.children].forEach((b, i) => b.setAttribute("aria-pressed", String(options[i][0] === v)));
  box.append(...options.map(([v, text]) => h("button", { type: "button", onclick: () => { paint(v); onpick(v); } }, text)));
  paint(value);
  return box;
}

/** The likely range as a small bar, with the estimate and the notice line. */
export function strip(u, need) {
  const at = (v) => `${(Math.min(v, LIMIT) / LIMIT) * 100}%`;
  const span = h("span", { class: "sspan" }), mid = h("span", { class: "smid" }), line = h("span", { class: "sneed" });
  span.style.left = at(u.low); span.style.width = `calc(${at(u.high)} - ${at(u.low)})`; mid.style.left = at(u.rul); line.style.left = at(need);
  return h("span", { class: `strip ${u.action}`, "aria-hidden": "true" }, span, mid, line);
}

/** Ranked horizontal bars. Each row is [label, value, text]. */
export function bars(rows, max = Math.max(...rows.map((r) => r[1]))) {
  return h("ul", { class: "bars" }, ...rows.map(([label, value, text, cls]) => {
    const fill = h("span", { class: `fill ${cls || ""}` });
    fill.style.width = `${Math.max(0.6, (value / max) * 100)}%`;
    return h("li", {}, h("span", { class: "bl" }, label), h("span", { class: "bv" }, text ?? String(value)), h("span", { class: "track" }, fill));
  }));
}

export const loading = () => h("div", { class: "loading", role: "status" }, h("span", { class: "sr" }, "Loading"), ...["w1", "w2", "w3", "w4"].map((c) => h("div", { class: `sk ${c}` })));
export const empty = (title, text, action) => h("div", { class: "empty" }, h("h2", {}, title), h("p", {}, text), action);

let timer;
export function toast(text) {
  const t = document.getElementById("toast");
  t.textContent = text; t.classList.add("on");
  clearTimeout(timer); timer = setTimeout(() => t.classList.remove("on"), 3600);
}
export const estimateLine = (now) => `${upTo(now.rul)} (${round(now.low)} to ${upTo(now.high)})`;
