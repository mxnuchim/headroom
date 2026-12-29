import { headroomChart } from "./charts.js";
import { h, reduced } from "./dom.js";
import { needed } from "./rules.js";

const $ = (s) => document.querySelector(s);
const get = async (url) => { const r = await fetch(url); if (!r.ok) throw new Error(String(r.status)); return r.json(); };

/* The opening chart is the real demo fleet, not a picture of it. */
get("/api/fleet").then((f) => {
  const need = needed(f.notice, f.window), small = innerWidth < 700;
  const chart = headroomChart(f.units, { need, height: small ? 220 : 300, axis: false, onpick: (u) => { location.href = `/app/units/${u.unit}`; } });
  $("#hero-chart").replaceChildren(chart.node);
  const now = f.units.filter((u) => u.action === "book").length;
  $("#flsum").textContent = `Each bar is one unit's likely range of cycles left. The dashed line is the ${need} cycles a job can take to arrange. ${now} units reach below it, so they need booking now.`;
}).catch(() => { $("#hero-chart").replaceChildren(h("p", { class: "flerr" }, "The live chart could not load. The demo is still available from the button above.")); });

const SAY = {
  guess: ["Best guess: 37 cycles. Looks safe, so you wait.", "It had 28. The job could have come too late."],
  low: ["Low end: 27 cycles. Book it now.", "It had 28. You started arranging the job while there was still time."],
};
const choose = (by) => {
  $("#case").dataset.by = by;
  document.querySelectorAll("#case [data-by]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.by === by)));
  $("#verdict").replaceChildren(h("b", {}, SAY[by][0]), " ", SAY[by][1]);
};
document.querySelectorAll("#case button").forEach((b) => b.addEventListener("click", () => choose(b.dataset.by)));
choose("low");

/* Sections rise in once as they are reached. Without this script they are simply visible. */
if (!reduced()) {
  const seen = new IntersectionObserver((list) => list.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("in"); seen.unobserve(e.target); } }), { rootMargin: "0px 0px -8% 0px" });
  document.querySelectorAll(".rise").forEach((n) => { if (n.getBoundingClientRect().top > innerHeight) { n.classList.add("wait"); seen.observe(n); } });
}
