import { download, h, icon } from "../dom.js";
import { fleet } from "../data.js";
import { plural, range, round, status, upTo } from "../format.js";
import { ORDER, STATUS, countBy, isSort, needed, select, toCsv } from "../rules.js";
import { empty, head, strip, toast } from "../ui.js";

const PAGE = 20;
const COLUMNS = [["unit", "Unit"], ["status", "Status"], ["left", "Cycles left"], ["low", "Likely range"], ["main", "Main reading behind it"], ["cycle", "Cycles run"]];

export async function fleetList({ go, query, replace }) {
  const f = await fleet(), need = needed(f.notice, f.window), n = countBy(f.units);
  const due = query.get("due"), asked = query.get("sort");
  const s = {
    status: ORDER.includes(query.get("status")) ? query.get("status") : "all", query: query.get("q") || "",
    band: /^\d+$/.test(due ?? "") ? Number(due) : null, sort: isSort(asked) ? asked : "low", down: query.get("dir") === "down", page: Math.max(1, parseInt(query.get("page"), 10) || 1),
  };
  const filters = h("div", { class: "chips", role: "group", "aria-label": "Show units by status" });
  const search = h("input", { type: "search", id: "q", placeholder: "Unit number or reading", value: s.query, oninput: () => { s.query = search.value; s.page = 1; draw(); } });
  const extra = h("div", {}), body = h("div", {}), count = h("p", { class: "note", role: "status" });

  function draw() {
    const rows = select(f.units, { ...s, interval: f.window }), pages = Math.max(1, Math.ceil(rows.length / PAGE));
    s.page = Math.min(s.page, pages);
    const from = (s.page - 1) * PAGE, shown = rows.slice(from, from + PAGE);
    const q = new URLSearchParams();
    if (s.status !== "all") q.set("status", s.status);
    if (s.query) q.set("q", s.query);
    if (s.band !== null) q.set("due", s.band);
    if (s.sort !== "low" || s.down) q.set("sort", s.sort);
    if (s.down) q.set("dir", "down");
    if (s.page > 1) q.set("page", s.page);
    replace(`/app/fleet${q.size ? `?${q}` : ""}`);

    filters.replaceChildren(...["all", ...ORDER].map((k) => h("button", { type: "button", class: "chip", "aria-pressed": String(s.status === k), onclick: () => { s.status = k; s.page = 1; draw(); } }, k === "all" ? "All" : status(k), h("span", { class: "cn" }, String(k === "all" ? f.units.length : n[k])))));
    extra.replaceChildren(...(s.band === null ? [] : [h("button", { type: "button", class: "chip", "aria-pressed": "true", onclick: () => { s.band = null; s.page = 1; draw(); } }, `Low end ${s.band * f.window} to ${(s.band + 1) * f.window} cycles`, icon("close"), h("span", { class: "sr" }, "Remove this filter"))]));
    count.textContent = rows.length ? `Showing ${from + 1} to ${from + shown.length} of ${plural(rows.length, "unit")}` : "No units shown";
    if (!rows.length) {
      body.replaceChildren(empty("No units match", "Try another number or reading, or clear the filters.", h("button", { type: "button", class: "btn", onclick: () => { Object.assign(s, { status: "all", query: "", band: null, page: 1 }); search.value = ""; draw(); search.focus(); } }, "Clear filters")));
      return;
    }
    const sorter = ([key, text]) => h("th", { scope: "col", class: `c-${key}`, "aria-sort": s.sort === key ? (s.down ? "descending" : "ascending") : null }, h("button", { type: "button", "data-sort": key, onclick: () => {
      if (s.sort === key) s.down = !s.down; else { s.sort = key; s.down = false; }
      s.page = 1; draw(); body.querySelector(`[data-sort="${key}"]`).focus();
    } }, text, s.sort === key && icon(s.down ? "fall" : "up")));
    body.replaceChildren(
      h("div", { class: "tablewrap" }, h("table", { class: "units" }, h("caption", { class: "sr" }, "Units in the fleet. Column headings sort the table."),
        h("thead", {}, h("tr", {}, ...COLUMNS.map(sorter))),
        h("tbody", {}, ...shown.map((u) => h("tr", { onclick: (e) => { if (!e.target.closest("a") && !getSelection().toString()) go(`/app/units/${u.unit}`); } },
          h("th", { scope: "row", class: "c-unit" }, h("a", { href: `/app/units/${u.unit}` }, `Unit ${u.unit}`)),
          h("td", { class: "c-status" }, status(u.action, true)), h("td", { class: "c-left" }, h("b", {}, upTo(u.rul))),
          h("td", { class: "c-low" }, h("span", { class: "sr2" }, strip(u, need), h("span", {}, range(u)))),
          h("td", { class: "c-main" }, u.main || "None stands out"), h("td", { class: "c-cycle" }, String(u.cycle))))))),
      h("nav", { class: "pager", "aria-label": "Pages" }, count,
        h("button", { type: "button", class: "btn", disabled: s.page === 1, onclick: () => { s.page -= 1; draw(); } }, icon("left"), "Previous"),
        h("span", {}, `Page ${s.page} of ${pages}`),
        h("button", { type: "button", class: "btn", disabled: s.page === pages, onclick: () => { s.page += 1; draw(); } }, "Next", icon("right"))));
  }
  const save = () => {
    const rows = select(f.units, { ...s, interval: f.window });
    download("headroom-units.csv", toCsv([["Unit", "Status", "Estimated cycles left", "Likely low", "Likely high", "Main reading", "Cycles run", "Source"],
      ...rows.map((u) => [u.unit, STATUS[u.action].label, round(u.rul), round(u.low), round(u.high), u.main, u.cycle, "Simulated demonstration data"])]));
    toast(`Saved ${plural(rows.length, "unit")} to headroom-units.csv`);
  };
  draw();
  return h("div", { class: "stackv" },
    head("Fleet", `Every unit, most urgent first. The dashed line in each range marks the ${need} cycles a job can take to arrange.`, h("button", { type: "button", class: "btn", onclick: save }, icon("down"), "Download this list")),
    h("section", { class: "panel flush" }, h("div", { class: "tools" }, filters, extra, h("label", { class: "search", for: "q" }, h("span", { class: "sr" }, "Search units"), icon("search"), search)), body));
}
