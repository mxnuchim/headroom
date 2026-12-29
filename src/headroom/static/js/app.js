/* The app's frame: navigation, addresses and what to show for each one. */
import { fleet } from "./data.js";
import { h, hideTip, icon, reduced } from "./dom.js";
import { status } from "./format.js";
import { STATUS } from "./rules.js";
import { empty, link, loading, toast } from "./ui.js";
import { check } from "./views/check.js";
import { proof } from "./views/evidence.js";
import { fleetList } from "./views/fleet.js";
import { overview } from "./views/overview.js";
import { planner } from "./views/planner.js";
import { unitDetail } from "./views/unit.js";

const $ = (id) => document.getElementById(id);
const NAV = [["/app", "Overview", "overview", overview], ["/app/fleet", "Fleet", "fleet", fleetList], ["/app/planner", "Planner", "planner", planner], ["/app/check", "Check a unit", "check", check], ["/app/evidence", "Evidence", "proof", proof]];

function match(path) {
  const clean = path.replace(/\/+$/, "") || "/app", id = clean.match(/^\/app\/units\/(\d+)$/)?.[1];
  if (id) return { view: unitDetail, title: `Unit ${Number(id)}`, nav: "/app/fleet", id: Number(id), trail: [["/app/fleet", "Fleet"]] };
  const n = NAV.find(([p]) => p === clean);
  return n ? { view: n[3], title: n[1], nav: n[0], trail: [] } : { view: () => empty("Page not found", "This address does not match a page in Headroom.", link("/app", "Go to the overview")), title: "Page not found", nav: null, trail: [] };
}

let turn = 0;
async function show(first) {
  const mine = ++turn, m = match(location.pathname), view = $("view");
  hideTip();
  document.title = `${m.title} | Headroom`;
  document.querySelectorAll("#nav a").forEach((a) => (a.getAttribute("href") === m.nav ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
  $("crumbs").replaceChildren(h("ol", {}, ...(m.nav === "/app" ? [] : [h("li", {}, h("a", { href: "/app" }, "Overview"))]), ...m.trail.map(([p, t]) => h("li", {}, h("a", { href: p }, t))), h("li", { "aria-current": "page" }, m.title)));
  const wait = setTimeout(() => { if (mine === turn) view.replaceChildren(loading()); }, first ? 0 : 150);
  let node;
  try {
    node = await m.view({ go, id: m.id, query: new URLSearchParams(location.search), replace: (url) => { if (mine === turn) history.replaceState(history.state, "", url); } });
  } catch (e) {
    console.warn("Could not load this page:", e.message);
    node = empty("This page could not load", "Check your connection, then try again.", h("button", { type: "button", class: "btn primary", onclick: () => show() }, "Try again"));
  }
  clearTimeout(wait);
  if (mine !== turn) return;
  const swap = () => { view.replaceChildren(node); if (!first) { scrollTo(0, history.state?.y ?? 0); view.focus({ preventScroll: true }); } };
  if (document.startViewTransition && !reduced() && !first) document.startViewTransition(swap); else swap();
}

/** Go to another screen without reloading. Remembers how far down the last one was. */
function go(url) {
  history.replaceState({ y: scrollY }, "");
  history.pushState(null, "", url);
  show();
}
addEventListener("popstate", () => show());
document.addEventListener("click", (e) => {
  const a = e.target.closest("a[href^='/app']");
  if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  e.preventDefault();
  if ($("changes").matches(":popover-open")) $("changes").hidePopover();
  go(a.getAttribute("href"));
});

$("nav").append(h("ul", {}, ...NAV.map(([p, t, i]) => h("li", {}, h("a", { href: p, title: t }, icon(i), h("span", {}, t))))));

const fold = (shut) => {
  $("shell").classList.toggle("shut", shut);
  $("fold").setAttribute("aria-expanded", String(!shut));
  $("fold").replaceChildren(icon("side"), h("span", {}, shut ? "Expand menu" : "Collapse menu"));
  try { localStorage.setItem("headroom-menu", shut ? "shut" : "open"); } catch { /* lasts for this visit only */ }
};
let shut = false;
try { shut = localStorage.getItem("headroom-menu") === "shut"; } catch { /* use the open menu */ }
fold(shut);
$("fold").addEventListener("click", () => fold(!$("shell").classList.contains("shut")));

const themeLabel = () => { const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark"; $("theme").setAttribute("aria-label", `Switch to ${next} colours`); $("theme").title = `Switch to ${next} colours`; };
$("theme").append(icon("theme"));
$("theme").addEventListener("click", () => { window.switchTheme(); themeLabel(); });
themeLabel();

$("find").querySelector("button").append(icon("search"));
$("find").addEventListener("submit", async (e) => {
  e.preventDefault();
  const typed = $("find-unit").value.match(/\d+/)?.[0], units = await fleet().then((f) => f.units).catch(() => null);
  if (!units) return toast("The fleet could not load. Try again.");
  if (!units.some((u) => u.unit === Number(typed))) return toast(`No such unit. The demo fleet has units 1 to ${units.length}.`);
  $("find-unit").value = "";
  $("find-unit").blur();
  go(`/app/units/${Number(typed)}`);
});

/* Changes since the latest cycle, from the fleet itself. */
$("bell").append(icon("bell"));
$("bell").setAttribute("aria-label", "Recent status changes");
fleet().then((f) => {
  const fresh = f.units.filter((u) => u.was && u.since === 1);
  if (fresh.length) $("bell").append(h("span", { class: "badge", "aria-hidden": "true" }, String(fresh.length)));
  $("bell").setAttribute("aria-label", `Recent status changes: ${fresh.length} in the latest cycle`);
  $("changes").replaceChildren(h("h2", {}, "Changed in the latest cycle"), fresh.length ? h("ul", { class: "moves" }, ...fresh.map((u) => h("li", {}, h("a", { href: `/app/units/${u.unit}` }, h("b", {}, `Unit ${u.unit}`), h("span", {}, status(u.action), h("small", {}, `was ${STATUS[u.was].label.toLowerCase()}`)))))) : h("p", { class: "note" }, "Nothing changed."));
}).catch(() => { $("changes").replaceChildren(h("p", {}, "Changes could not load.")); });

show(true);
