/* All requests to the service. Answers are kept, because the demo fleet does not change. */
const kept = new Map();

async function get(url) {
  const r = await fetch(url);
  if (!r.ok) throw Object.assign(new Error(`${url}: ${r.status}`), { status: r.status });
  return r.json();
}
function once(url) {
  if (!kept.has(url)) kept.set(url, get(url).catch((e) => { kept.delete(url); throw e; }));
  return kept.get(url);
}
export const fleet = () => once("/api/fleet");
export const unit = (id) => once(`/api/units/${id}`);
export const evidence = () => once("/api/evidence");
export const sensors = () => once("/api/sensors");
export async function readingsOf(id) {
  const r = await fetch(`/api/units/${id}/readings.csv`);
  if (!r.ok) throw new Error(String(r.status));
  return r.text();
}

/** Ask for an estimate. Problems come back as sentences a person can act on. */
export async function assess(unitId, readings) {
  let r;
  try {
    r = await fetch("/predict", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ unit_id: unitId, readings }) });
  } catch { throw new Error("Could not reach the service. Check your connection and try again."); }
  if (r.ok) return r.json();
  if (r.status === 413) throw new Error("The file is too large. Keep the latest cycles and try again.");
  const { detail } = await r.json().catch(() => ({}));
  if (typeof detail === "string") throw new Error(detail);
  const first = detail?.[0];
  if (!first) throw new Error("The service could not read these readings.");
  const row = first.loc.find((p) => typeof p === "number");
  throw new Error(`${row === undefined ? "" : `Row ${row + 2}: `}${first.msg.replace(/^Value error, /, "")}.`);
}
