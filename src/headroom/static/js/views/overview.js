import { headroomChart } from "../charts.js";
import { h, icon, tween } from "../dom.js";
import { evidence, fleet } from "../data.js";
import { plural, range, round, status } from "../format.js";
import { STATUS, countBy, dueBands, needed } from "../rules.js";
import { head, link, panel, strip, bars } from "../ui.js";

const card = (href, top, number, unit, text, cls = "") => {
  const n = h("span", { class: "n" }, "0");
  tween(n, number, 0);
  return h("a", { class: `kpi ${cls}`, href }, top, h("span", { class: "nrow" }, n, h("span", {}, unit)), h("span", { class: "ktext" }, text), icon("right"));
};

export async function overview({ go }) {
  const f = await fleet();
  evidence().catch(() => {}); // Warms the next screen; nothing here depends on it.
  const need = needed(f.notice, f.window), n = countBy(f.units), first = f.units[0];
  const chart = headroomChart(f.units, { need, height: 330, onpick: (u) => go(`/app/units/${u.unit}`) });

  let only = null;
  const keys = h("div", { class: "legend", role: "group", "aria-label": "Highlight units by status" }, ...Object.keys(STATUS).map((s) => h("button", { type: "button", class: "chip", "aria-pressed": "false", onclick: (e) => {
    only = only === s ? null : s;
    [...e.currentTarget.parentNode.children].forEach((b) => b.setAttribute("aria-pressed", String(only !== null && b === e.currentTarget)));
    chart.update({ only });
  } }, status(s))));

  const bands = dueBands(f.units, f.window), most = Math.max(...bands.map((b) => b.total));
  const due = h("div", { class: "due" }, ...bands.map((b) => {
    const stack = h("span", { class: "stack" }, ...["run", "plan", "book"].filter((s) => b[s]).map((s) => { const p = h("span", { class: s }); p.style.flexGrow = b[s]; return p; }));
    stack.style.height = `${(b.total / most) * 174}px`;
    return h("a", { href: `/app/fleet?due=${b.index}`, "aria-label": `${plural(b.total, "unit")} may run out ${b.from} to ${b.to} cycles from now` }, h("span", { class: "dcol" }, h("b", {}, String(b.total)), stack), h("span", { class: "dl" }, `${b.from} to ${b.to}`));
  }));

  const moved = f.units.filter((u) => u.was && u.since <= 5).sort((a, b) => a.since - b.since || a.low - b.low).slice(0, 6);
  const behind = new Map();
  for (const u of f.units) if (u.action === "book" && u.main) behind.set(u.main, (behind.get(u.main) || 0) + 1);
  const readings = [...behind].sort((a, b) => b[1] - a[1]).slice(0, 5).map(([k, v]) => [k, v, plural(v, "unit")]);

  return h("div", { class: "stackv" },
    head("Fleet overview", `${n.book} of ${f.units.length} units may not last past the next shutdown you can still book. Lives are counted in cycles: one cycle is one run of the machine.`, link("/app/fleet?status=book", "See the booking list", "btn primary")),
    h("div", { class: "kpis" },
      card("/app/fleet?status=book", status("book"), n.book, "units", STATUS.book.does, "book"),
      card("/app/fleet?status=plan", status("plan"), n.plan, "units", STATUS.plan.does, "plan"),
      card("/app/fleet?status=run", status("run"), n.run, "units", STATUS.run.does, "run"),
      card(`/app/units/${first.unit}`, h("span", { class: "status" }, "Shortest life"), round(first.rul), "cycles", `Unit ${first.unit}, likely ${range(first)}`)),
    panel("Headroom by unit", `Each bar is one unit's likely range of cycles left, and the mark on it is the estimate. The dashed line is the notice a job needs: up to ${need} cycles. Select a bar to open the unit.`, keys, chart.node),
    h("div", { class: "two" },
      panel("When work falls due", `Units grouped by the low end of their range, in ${f.window}-cycle gaps between shutdowns. Cycles from now.`, due),
      panel("Recently changed", "Units whose status changed in their last five cycles.", h("ul", { class: "moves" }, ...moved.map((u) => h("li", {}, h("a", { href: `/app/units/${u.unit}` }, h("b", {}, `Unit ${u.unit}`), h("span", {}, status(u.action), h("small", {}, `was ${STATUS[u.was].label.toLowerCase()}`)), h("time", {}, u.since === 1 ? "this cycle" : `${u.since - 1} cycle${u.since === 2 ? "" : "s"} ago`))))))),
    h("div", { class: "two" },
      panel("Most urgent", "The five units with the shortest likely life, in cycles left.", h("ul", { class: "urgent" }, ...f.units.slice(0, 5).map((u) => h("li", {}, h("a", { href: `/app/units/${u.unit}` }, h("b", {}, `Unit ${u.unit}`), strip(u, need), h("span", {}, range(u))))))),
      panel("What is behind the bookings", `The reading that shortened the estimate most, for the ${n.book} units to book now. Where to look first, not a diagnosis.`, bars(readings))));
}
