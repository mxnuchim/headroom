import { lineChart } from "../charts.js";
import { download, h, icon } from "../dom.js";
import { fleet, readingsOf, unit } from "../data.js";
import { LIMIT, advice, plural, range, round, status, upTo } from "../format.js";
import { STATUS, needed } from "../rules.js";
import { empty, head, link, panel, segment, toast } from "../ui.js";

/** The readings that moved an estimate, as bars either side of "no change". */
export function behind(list) {
  if (!list.length) return h("p", {}, "All readings look like those of a healthy unit.");
  const most = Math.max(...list.map((c) => Math.abs(c.effect_cycles)));
  return h("ul", { class: "bars" }, ...list.map((c) => {
    const fill = h("span", { class: `fill ${c.effect_cycles < 0 ? "book" : ""}` });
    fill.style.width = `${(Math.abs(c.effect_cycles) / most) * 100}%`;
    return h("li", {}, h("span", { class: "bl" }, c.name), h("span", { class: "bv" }, `${c.effect_cycles < 0 ? "Shortens" : "Extends"} it by ${Math.abs(c.effect_cycles).toFixed(1)}`), h("span", { class: "track" }, fill));
  }));
}

/** The headline answer for one unit. Also used for readings the reader supplies. */
export function answer(now, need, since) {
  return h("section", { class: `panel answer ${now.action}` },
    h("div", {}, h("p", { class: "big" }, h("span", {}, upTo(now.rul)), " cycles left, estimated"), h("p", { class: "rng" }, `Likely range: ${range(now)} cycles`)),
    h("div", {}, status(now.action, true), h("p", { class: "adv" }, advice(now, need)), since),
    now.warnings.map((w) => h("p", { class: "warnbox" }, icon("warn"), w)));
}

export async function unitDetail({ id }) {
  const f = await fleet(), need = needed(f.notice, f.window), i = f.units.findIndex((u) => u.unit === id);
  if (i < 0) return empty(`There is no unit ${id}`, `The demo fleet has units 1 to ${f.units.length}.`, link("/app/fleet", "Open the fleet"));
  const d = await unit(id), { now, history: hist, change } = d, total = hist.cycle.length;
  const spot = h("div", {}), trends = h("div", { class: "trends" });
  let span = 0, band = true, main;

  function draw() {
    const from = span ? Math.max(0, total - span) : 0, cut = (a) => a.slice(from), x = cut(hist.cycle);
    main = lineChart({ x, y: cut(hist.estimate), low: cut(hist.low), high: cut(hist.high), min: 0, max: LIMIT, ticks: [0, 50, 100], need, height: 300, name: `Estimated cycles left for unit ${id}` });
    if (!band) main.showRange(false);
    spot.replaceChildren(main.node);
    trends.replaceChildren(...d.sensors.map((s) => {
      const y = cut(s.values), lo = Math.min(...y), hi = Math.max(...y), gap = (hi - lo || 1) * 0.1, digits = hi - lo < 1 ? 2 : hi - lo < 20 ? 1 : 0;
      return h("figure", {}, h("figcaption", {}, h("b", {}, s.name), h("span", {}, `${y.at(-1).toFixed(digits)} ${s.unit}`.trim(), " now")),
        lineChart({ x, y, min: lo - gap, max: hi + gap, ticks: [lo, (lo + hi) / 2, hi], height: 170, average: 10, format: (v) => v.toFixed(digits), name: s.unit ? `${s.name} in ${s.unit}` : s.name }).node);
    }));
  }
  draw();
  const near = (u, side) => (u ? h("a", { class: "btn", href: `/app/units/${u.unit}` }, side === "left" && icon("left"), `Unit ${u.unit}`, side === "right" && icon("right")) : null);
  const table = h("details", { class: "more" }, h("summary", {}, "Show the estimates as a table"), h("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": "Estimates by cycle" }, h("table", {}, h("thead", {}, h("tr", {}, ...["Cycle", "Estimate", "Low", "High"].map((t) => h("th", { scope: "col" }, t)))),
    h("tbody", {}, ...hist.cycle.map((c, k) => h("tr", {}, ...[c, round(hist.estimate[k]), round(hist.low[k]), upTo(hist.high[k])].map((v) => h("td", {}, String(v))))).reverse()))));
  const save = async () => {
    try { download(`headroom-unit-${id}-readings.csv`, await readingsOf(id)); toast(`Saved the readings for unit ${id}`); } catch { toast("Could not get the readings. Try again."); }
  };
  const since = change.was ? h("p", { class: "note" }, `${STATUS[now.action].label} for ${plural(change.since, "cycle")}. Before that: ${STATUS[change.was].label.toLowerCase()}.`) : h("p", { class: "note" }, "This status has not changed so far.");
  return h("div", { class: "stackv" },
    head(`Unit ${id}`, `Number ${i + 1} of ${f.units.length} by urgency. ${total} cycles run so far.`, near(f.units[i - 1], "left"), near(f.units[i + 1], "right")),
    answer(now, need, since),
    panel("How the estimate has changed", `Estimated cycles left, worked out again after every cycle run. The shaded band is the likely range. This tool does not look further than ${LIMIT} cycles ahead.`,
      h("div", { class: "tools bare" }, segment("Cycles to show", [[30, "Last 30"], [60, "Last 60"], [0, "All cycles"]], span, (v) => { span = v; draw(); }),
        h("label", { class: "tick" }, h("input", { type: "checkbox", checked: true, onchange: (e) => { band = e.target.checked; main.showRange(band); } }), "Show likely range")), spot, table),
    h("div", { class: "two wide" },
      h("div", { class: "stackv start" },
        panel("Readings behind this estimate", "How much each reading moves the estimate compared with a healthy unit, in cycles. A pointer for inspection, not a diagnosis.", behind(now.contributors)),
        panel("Take the readings with you", "Every cycle this unit has run, in the layout the Check a unit page accepts.", h("button", { type: "button", class: "btn", onclick: save }, icon("down"), "Download readings"))),
      panel("Sensor trends", "The heavy line is the average of the last 10 cycles; the faint line is each reading. The cycle buttons above apply here too.", trends)));
}
