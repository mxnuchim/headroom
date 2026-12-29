import { truthChart } from "../charts.js";
import { h } from "../dom.js";
import { evidence, fleet } from "../data.js";
import { percent, plural } from "../format.js";
import { bars, head, panel, segment } from "../ui.js";

const RULES = { run_to_failure: "Run until it fails", fixed_age: "Replace at a fixed age", middle: "Plan on the best guess", low_end: "Plan on the low end (Headroom)", perfect: "Perfect foresight" };

export async function proof({ go }) {
  const [f, e] = await Promise.all([fleet(), evidence()]);
  const points = f.units.map((u) => { const truth = e.truth[u.unit]; return { ...u, truth, inside: truth >= u.low - 0.05 && truth <= u.high + 0.05 }; });
  const outside = points.filter((p) => !p.inside).length, chart = truthChart(points, { onpick: (p) => go(`/app/units/${p.unit}`) }), cost = h("div", {}), words = h("p", { class: "result" });
  const showCost = (times) => {
    const by = e.rules[times], saving = 1 - by.low_end.cost / by.fixed_age.cost;
    cost.replaceChildren(bars(Object.keys(RULES).map((r) => [RULES[r], by[r].cost, `${by[r].cost.toFixed(1)}, ${plural(by[r].failures, "failure")}`, r === "low_end" ? "" : "quiet"])));
    words.textContent = `When a failure costs ${times} planned jobs, planning on the low end costs ${percent(saving)} less than the best fixed replacement age.`;
  };
  showCost("10");
  const real = e.real_compressor;
  return h("div", { class: "stackv" },
    head("How far to trust it", "What was measured, including the results that were weak."),
    h("div", { class: "kpis three" },
      h("div", { class: "kpi flat" }, h("span", { class: "status" }, "Typical error"), h("span", { class: "nrow" }, h("span", { class: "n" }, String(Math.round(e.typical_error))), h("span", {}, "cycles")), h("span", { class: "ktext" }, "On 100 engines it had never seen")),
      h("div", { class: "kpi flat" }, h("span", { class: "status" }, "Inside the likely range"), h("span", { class: "nrow" }, h("span", { class: "n" }, percent(e.inside_range))), h("span", { class: "ktext" }, `The aim was 90%. The true rate is probably ${percent(e.inside_range_95[0])} to ${percent(e.inside_range_95[1])}`)),
      h("div", { class: "kpi flat" }, h("span", { class: "status" }, "Best guess too long"), h("span", { class: "nrow" }, h("span", { class: "n" }, percent(e.too_long_share))), h("span", { class: "ktext" }, "About half, which is why plans use the low end"))),
    panel("Estimates against what really happened", "Each dot is one engine. On the dashed line, the estimate was exactly right. Above it, the estimate was too long; below it, too short. Lives over 125 cycles count as 125.",
      h("div", { class: "tools bare" }, segment("Engines to show", [[false, "All 100"], [true, `Only the ${outside} outside their range`]], false, (v) => chart.missesOnly(v))), chart.node),
    panel("What each way of planning would cost", `Tested on ${e.simulated_units} engines run to failure. Cost per 1,000 cycles, where one planned job costs 1. Illustrative, not industry figures.`,
      h("div", { class: "tools bare" }, h("span", { id: "times" }, "A failure costs"), segment("A failure costs this many planned jobs", ["3", "5", "10", "20"].map((t) => [t, `${t} jobs`]), "10", showCost)), cost, words),
    h("div", { class: "two" },
      panel("A trial on one real compressor", "Six months of readings from a metro train's air compressor, with four reported air leaks.",
        h("p", {}, `The planned alarm warned before all ${real.planned.warned} leaks, but it was on ${percent(real.planned.share_in_alarm)} of the time. That is too often to be useful.`),
        h("p", {}, `A second version, designed after seeing that, was on ${percent(real.follow_up.share_in_alarm)} of the time. Alarms placed at random would do as well ${percent(real.follow_up.by_luck)} of the time, so four leaks are too few to show that it works.`)),
      panel("What it can't tell you", null, h("ul", { class: "dots" },
        h("li", {}, "How long a real pump or compressor will last. It learned from simulated jet engines."),
        h("li", {}, "Why a unit is wearing out. The readings point to where to look."),
        h("li", {}, "Anything past 125 cycles. Longer lives read as 125 or more."),
        h("li", {}, "How it copes with failures it has never seen, such as seal leaks or fouling.")))),
    h("p", {}, h("a", { href: "https://github.com/mxnuchim/headroom/blob/main/results/RESULTS.md" }, "Full results and method on GitHub")));
}
