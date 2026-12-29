/* Small helpers for building the page. Text is always added as text, never as HTML. */
const NS = "http://www.w3.org/2000/svg";
const isSvg = new Set(["svg", "path", "line", "rect", "circle", "g", "text", "polygon"]);

/** h("button", {class: "btn", onclick: fn}, "Save"). Null and false children are skipped. */
export function h(tag, props = {}, ...kids) {
  const node = isSvg.has(tag) ? document.createElementNS(NS, tag) : document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v === true ? "" : v);
  }
  node.append(...kids.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

const PATHS = {
  overview: "M4 13h6V4H4zM14 20h6v-9h-6zM4 20h6v-3H4zM14 7h6V4h-6z", fleet: "M4 6h16M4 12h11M4 18h7",
  planner: "M5 5h14v15H5zM5 10h14M9 3v4M15 3v4", check: "M12 15V4M8 8l4-4 4 4M5 14v5h14v-5",
  proof: "M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6zM9 12l2 2 4-4", bell: "M6 16V11a6 6 0 0112 0v5l2 2H4zM10 21h4",
  theme: "M20 14A8 8 0 1110 4a6.5 6.5 0 0010 10z", search: "M11 18a7 7 0 100-14 7 7 0 000 14zM20 20l-4-4",
  right: "M9 5l7 7-7 7", left: "M15 5l-7 7 7 7", down: "M12 4v11M8 12l4 4 4-4M5 20h14", up: "M12 19V5M6 11l6-6 6 6",
  fall: "M12 5v14M6 13l6 6 6-6", close: "M6 6l12 12M18 6L6 18", side: "M4 5h16v14H4zM9 5v14", warn: "M12 4l9 16H3zM12 10v4M12 17v.5", out: "M14 4h6v6M20 4l-9 9M18 14v6H4V6h6",
};
export const icon = (name) => h("svg", { class: "icon", viewBox: "0 0 24 24", "aria-hidden": "true" }, h("path", { d: PATHS[name] }));

const MARKS = { book: "M7 1 13.5 13H.5Z", plan: "M7 .5 13.5 7 7 13.5.5 7Z", run: "M7 1a6 6 0 1 0 0 12A6 6 0 0 0 7 1Z" };
export const mark = (status) => h("svg", { viewBox: "0 0 14 14", "aria-hidden": "true" }, h("path", { d: MARKS[status] }));

export const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

/* One tooltip for the whole page. */
let tip;
export function showTip(x, y, title, ...lines) {
  tip ??= document.body.appendChild(h("div", { id: "tip", "aria-hidden": "true" }));
  tip.replaceChildren(h("b", {}, title), ...lines.map((l) => h("div", {}, l)));
  const { offsetWidth: w, offsetHeight: t } = tip;
  const left = Math.max(8, Math.min(x + 14, innerWidth - w - 8)), top = y - t - 14 < 8 ? y + 20 : y - t - 14;
  tip.style.transform = `translate(${left}px, ${top}px)`;
  tip.classList.add("on");
}
export const hideTip = () => tip?.classList.remove("on");

/** Save text as a file on the reader's computer. */
export function download(name, text, type = "text/csv") {
  const url = URL.createObjectURL(new Blob([text], { type }));
  h("a", { href: url, download: name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** Count a number up or down to its new value. */
export function tween(node, to, from = Number(node.textContent) || 0) {
  if (reduced() || from === to) { node.textContent = String(to); return; }
  const start = performance.now(), id = (node.tween = Symbol("tween"));
  const step = (now) => {
    if (node.tween !== id) return;
    const t = Math.min(1, (now - start) / 420);
    node.textContent = String(Math.round(from + (to - from) * (1 - (1 - t) ** 3)));
    if (t < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
