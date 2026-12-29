import { headroomChart } from "../charts.js";
import { download, h, icon, tween } from "../dom.js";
import { fleet } from "../data.js";
import { plural, range, round, status, upTo } from "../format.js";
import { ORDER, STATUS, countBy, needed, statusFor, toCsv } from "../rules.js";
import { head, panel, toast } from "../ui.js";

const LIMITS = { notice: [5, 60], interval: [7, 42] };
const clamp = (v, [lo, hi], other) => (Number.isFinite(v) && v >= lo && v <= hi ? Math.round(v) : other);

export async function planner({ go, query, replace }) {
  const f = await fleet(), base = countBy(f.units);
  const start = { notice: f.notice, interval: f.window };
  const p = { notice: clamp(parseInt(query.get("notice"), 10), LIMITS.notice, start.notice), interval: clamp(parseInt(query.get("gap"), 10), LIMITS.interval, start.interval) };
  const statusOf = (u) => statusFor(u.low, p.notice, p.interval);
  const chart = headroomChart(f.units, { need: needed(p.notice, p.interval), statusOf, height: 330, onpick: (u) => go(`/app/units/${u.unit}`) });
  const cells = Object.fromEntries(ORDER.map((s) => [s, { n: h("span", { class: "n" }, String(base[s])), d: h("span", { class: "delta" }) }]));
  const say = h("p", { class: "result", "aria-live": "polite" }), moved = h("div", {}), more = h("button", { type: "button", class: "btn more-units", onclick: () => { all = !all; draw(); } }), title = h("h2", {}, "Units that change");
  const presets = [["Standard", f.notice, f.window], ["Long-lead parts", 45, f.window], ["Parts on the shelf", 7, f.window], ["Shutdowns twice as far apart", f.notice, f.window * 2]];

  const slider = (key, text, hint) => {
    const out = h("output", { for: key }), input = h("input", { type: "range", id: key, min: LIMITS[key][0], max: LIMITS[key][1], step: 1, value: p[key], "aria-describedby": `${key}-hint`, oninput: () => { p[key] = Number(input.value); draw(); } });
    return { input, out, node: h("div", { class: "slider" }, h("label", { for: key }, text), out, input, h("p", { class: "note", id: `${key}-hint` }, hint)) };
  };
  const notice = slider("notice", "Notice a job needs", "Time to get parts, crew and permits ready."), interval = slider("interval", "Gap between shutdowns", "A job can only be done in a shutdown.");
  const quick = h("div", { class: "chips", role: "group", "aria-label": "Example plans" }, ...presets.map(([text, a, b]) => h("button", { type: "button", class: "chip", onclick: () => { p.notice = a; p.interval = b; draw(); } }, text)));

  let all = false;
  function draw() {
    const need = needed(p.notice, p.interval), n = countBy(f.units, statusOf), same = p.notice === start.notice && p.interval === start.interval;
    for (const [k, s] of [["notice", notice], ["interval", interval]]) { s.input.value = p[k]; s.out.textContent = plural(p[k], "cycle"); s.input.setAttribute("aria-valuetext", plural(p[k], "cycle")); s.input.style.setProperty("--at", `${((p[k] - LIMITS[k][0]) / (LIMITS[k][1] - LIMITS[k][0])) * 100}%`); }
    [...quick.children].forEach((b, i) => b.setAttribute("aria-pressed", String(presets[i][1] === p.notice && presets[i][2] === p.interval)));
    for (const s of ORDER) { const by = n[s] - base[s]; tween(cells[s].n, n[s]); cells[s].d.textContent = by ? `${by > 0 ? "+" : "−"}${Math.abs(by)} against standard` : "same as standard"; }
    chart.update({ need, statusOf });
    say.textContent = `A job could take up to ${need} cycles to arrange. ${plural(n.book, "unit")} would need booking now.`;
    replace(same ? "/app/planner" : `/app/planner?notice=${p.notice}&gap=${p.interval}`);
    const list = f.units.filter((u) => statusOf(u) !== u.action);
    more.hidden = list.length <= 12;
    more.textContent = all ? "Show fewer" : `Show all ${list.length}`;
    title.textContent = list.length ? `${plural(list.length, "unit")} would change status` : "Units that change";
    moved.replaceChildren(list.length ? h("ul", { class: "changed" }, ...(all ? list : list.slice(0, 12)).map((u) => h("li", {}, h("a", { href: `/app/units/${u.unit}` }, h("b", {}, `Unit ${u.unit}`), h("span", {}, status(u.action), icon("right"), status(statusOf(u))), h("small", {}, `likely ${range(u)}`)))))
      : h("p", { class: "note" }, "This is the standard plan, so nothing changes. Move a slider to test another one."));
  }
  const save = () => {
    const rows = f.units.filter((u) => statusOf(u) === "book");
    download("headroom-booking-list.csv", toCsv([["Unit", "Status", "Estimated cycles left", "Likely low", "Likely high", "Notice needed", "Gap between shutdowns", "Source"],
      ...rows.map((u) => [u.unit, STATUS.book.label, upTo(u.rul), round(u.low), round(u.high), p.notice, p.interval, "Simulated demonstration data"])]));
    toast(`Saved ${plural(rows.length, "unit")} to headroom-booking-list.csv`);
  };
  draw();
  return h("div", { class: "stackv" },
    head("Shutdown planner", "See which units run out of time if jobs take longer to arrange or shutdowns move further apart.", h("button", { type: "button", class: "btn primary", onclick: save }, icon("down"), "Download booking list")),
    h("div", { class: "whatif" },
      h("section", { class: "panel controls" }, h("h2", {}, "Your plan"), quick, notice.node, interval.node, say, h("button", { type: "button", class: "btn", onclick: () => { Object.assign(p, start); draw(); } }, "Reset to standard")),
      h("section", { class: "panel" }, h("div", { class: "trio" }, ...ORDER.map((s) => h("div", {}, status(s), cells[s].n, cells[s].d))), chart.node)),
    h("section", { class: "panel" }, h("div", { class: "ptitle" }, title), moved, more),
    h("p", { class: "note" }, "This is a what-if. It changes the plan, not the estimates, and nothing is saved. The address of this page keeps your settings, so you can share it."));
}
