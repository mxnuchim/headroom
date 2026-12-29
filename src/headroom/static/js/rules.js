/* Planning logic with no page code, so it can be tested on its own (tests/rules.test.mjs). */

/** @typedef {{unit:number, cycle:number, rul:number, low:number, high:number, action:string, main:?string, since:?number, was:?string}} Unit */

export const STATUS = {
  book: { label: "Book now", does: "Needs a place in the next shutdown" },
  plan: { label: "Plan ahead", does: "Reserve parts and crew" },
  run: { label: "Keep running", does: "No booking needed yet" },
};
export const ORDER = ["book", "plan", "run"];

/** The most cycles that can pass between asking for a job and doing it. */
export const needed = (notice, interval) => notice + interval;

/** Same rule as the service: act on the low end of the likely range, not the estimate. */
export function statusFor(low, notice, interval) {
  const need = needed(notice, interval);
  if (low <= need) return "book";
  return low <= need + 2 * interval ? "plan" : "run";
}

export function countBy(units, statusOf = (u) => u.action) {
  const out = { book: 0, plan: 0, run: 0 };
  for (const u of units) out[statusOf(u)] += 1;
  return out;
}

/** Group units by which gap between shutdowns the low end of their range falls in. */
export function dueBands(units, interval) {
  const last = Math.max(0, ...units.map((u) => Math.floor(u.low / interval)));
  const bands = Array.from({ length: last + 1 }, (_, i) => ({ index: i, from: i * interval, to: (i + 1) * interval, book: 0, plan: 0, run: 0, total: 0 }));
  for (const u of units) { const b = bands[Math.floor(u.low / interval)]; b[u.action] += 1; b.total += 1; }
  return bands;
}

const SORTS = { unit: (u) => u.unit, status: (u) => ORDER.indexOf(u.action), left: (u) => u.rul, low: (u) => u.low, cycle: (u) => u.cycle, main: (u) => u.main || "" };
export const isSort = (key) => Object.hasOwn(SORTS, key);

/** Search, filter and sort the fleet. Ties fall back to the most urgent first. */
export function select(units, { status = "all", query = "", band = null, interval = 14, sort = "low", down = false } = {}) {
  const q = query.trim().toLowerCase();
  const number = q.match(/^(?:unit\s*)?(\d+)$/)?.[1];
  const key = SORTS[isSort(sort) ? sort : "low"];
  return units
    .filter((u) => (status === "all" || u.action === status) && (band === null || Math.floor(u.low / interval) === band))
    .filter((u) => !q || (number ? String(u.unit).startsWith(number) : (u.main || "").toLowerCase().includes(q)))
    .sort((a, b) => {
      const [x, y] = [key(a), key(b)];
      const order = typeof x === "string" ? x.localeCompare(y) : x - y;
      return (down ? -order : order) || a.low - b.low || a.rul - b.rul || a.unit - b.unit;
    });
}

export function toCsv(rows) {
  const cell = (v) => {
    const s = String(v ?? "");
    return /[",\n]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s;
  };
  return rows.map((r) => r.map(cell).join(",")).join("\n") + "\n";
}

/** Read a readings file: one row per cycle, a "cycle" column and one column per reading. */
export function parseReadings(text, needs, { min = 5, max = 500 } = {}) {
  const lines = text.replace(/^\uFEFF/, "").split(/\r?\n/).filter((l) => l.trim());
  if (!lines.length) throw new Error("The file is empty.");
  const head = lines[0].split(",").map((h) => h.trim().toLowerCase());
  const missing = ["cycle", ...needs].filter((n) => !head.includes(n));
  if (missing.length) throw new Error(`The first row must name every column. Missing: ${missing.join(", ")}.`);
  const rows = lines.length - 1;
  if (rows < min) throw new Error(`The file has ${rows} cycle${rows === 1 ? "" : "s"}. At least ${min} are needed.`);
  if (rows > max) throw new Error(`The file has ${rows} cycles. The most this page can take is ${max}; keep the latest ones.`);
  return lines.slice(1).map((line, i) => {
    const cells = line.split(",");
    const value = (name) => {
      const raw = (cells[head.indexOf(name)] ?? "").trim();
      const n = Number(raw);
      if (!raw || !Number.isFinite(n)) throw new Error(`Row ${i + 2}, column ${name}: ${raw ? `"${raw.slice(0, 20)}" is not a number` : "the value is missing"}.`);
      return n;
    };
    return { cycle: value("cycle"), sensors: Object.fromEntries(needs.map((n) => [n, value(n)])) };
  });
}
