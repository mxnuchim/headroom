import { download, h, icon } from "../dom.js";
import { assess, fleet, readingsOf, sensors } from "../data.js";
import { plural } from "../format.js";
import { needed, parseReadings } from "../rules.js";
import { head, panel, toast } from "../ui.js";
import { answer, behind } from "./unit.js";

export async function check() {
  const [f, info] = await Promise.all([fleet(), sensors()]), needs = info.sensors.map((s) => s.sensor), need = needed(f.notice, f.window);
  const out = h("div", { class: "stackv", "aria-live": "polite" }), error = h("p", { class: "warnbox", role: "alert", hidden: true });
  const name = h("input", { id: "name", maxlength: 64, value: "K-101", autocomplete: "off" }), file = h("input", { type: "file", id: "file", accept: ".csv,text/csv" });
  const drop = h("label", { class: "drop", for: "file" }, icon("check"), h("b", {}, "Choose a readings file"), h("span", {}, "or drop it here. CSV, one row per cycle."));
  let turn = 0;

  const fail = (text) => { error.replaceChildren(icon("warn"), text); error.hidden = false; out.replaceChildren(); };
  async function run(text, from) {
    const mine = ++turn;
    error.hidden = true;
    out.replaceChildren(h("div", { class: "sk w3" }));
    try {
      const id = name.value.trim();
      if (!id) { name.focus(); throw new Error("Give the unit a name first."); }
      const readings = parseReadings(text, needs, { min: info.min_rows, max: info.max_rows }), now = await assess(id, readings);
      if (mine !== turn) return;
      out.replaceChildren(h("h2", {}, `Result for ${now.unit_id}`), answer(now, need, h("p", { class: "note" }, `From ${from}, ${plural(readings.length, "cycle")} of readings.`)),
        panel("Readings behind this estimate", "How much each reading moves the estimate compared with a healthy unit, in cycles. A pointer for inspection, not a diagnosis.", behind(now.contributors)));
      out.scrollIntoView({ block: "nearest", behavior: "smooth" });
    } catch (e) { if (mine === turn) fail(e.message); }
  }
  const open = async (picked) => {
    if (!picked) return;
    if (picked.size > 1_000_000) return fail("The file is larger than 1 MB. Keep the latest cycles and try again.");
    run(await picked.text(), picked.name);
  };
  file.addEventListener("change", () => { open(file.files[0]); file.value = ""; });
  for (const kind of ["dragover", "dragleave", "drop"]) drop.addEventListener(kind, (e) => { e.preventDefault(); drop.classList.toggle("over", kind === "dragover"); if (kind === "drop") open(e.dataTransfer.files[0]); });
  const example = h("select", { id: "example" }, ...[...f.units].sort((a, b) => a.unit - b.unit).map((u) => h("option", { value: u.unit, selected: u.unit === 40 }, `Unit ${u.unit}`)));
  const tryIt = async () => { try { run(await readingsOf(example.value), `unit ${example.value} in the demo fleet`); } catch { fail("Could not get the example. Try again."); } };
  const template = async () => { try { download("headroom-example-readings.csv", await readingsOf(example.value)); toast("Saved an example file you can copy the layout from"); } catch { toast("Could not get the example. Try again."); } };

  return h("div", { class: "stackv" },
    head("Check a unit", "Send in a unit's latest readings and get an estimate, a likely range and the readings behind it. Nothing you send is stored."),
    h("div", { class: "two" },
      panel("Your readings", null, h("div", { class: "field" }, h("label", { for: "name" }, "Unit name"), name), file, drop, error),
      panel("No file to hand?", "Run one of the demo units through the same check, or save its file to see the layout.", h("div", { class: "field" }, h("label", { for: "example" }, "Example unit"), example),
        h("div", { class: "actions" }, h("button", { type: "button", class: "btn primary", onclick: tryIt }, "Check this example"), h("button", { type: "button", class: "btn", onclick: template }, icon("down"), "Download the file")))),
    out,
    h("details", { class: "panel more" }, h("summary", {}, `What the file needs: "cycle" and ${needs.length} readings`), h("p", { class: "note" }, `Between ${info.min_rows} and ${info.max_rows} cycles in order, with no gaps. The latest 30 are used. These are jet engine readings, because that is the data this demonstration learned from.`),
      h("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": "Columns needed" }, h("table", { class: "words" }, h("thead", {}, h("tr", {}, ...["Column", "Reading", "Unit"].map((t) => h("th", { scope: "col" }, t)))), h("tbody", {}, ...info.sensors.map((s) => h("tr", {}, h("td", {}, h("code", {}, s.sensor)), h("td", {}, s.name), h("td", {}, s.unit || "none"))))))));
}
