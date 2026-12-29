// Planning logic behind the screens. Run with: node --test tests/rules.test.mjs
import assert from "node:assert/strict";
import { test } from "node:test";
import { countBy, dueBands, parseReadings, select, statusFor, toCsv } from "../src/headroom/static/js/rules.js";

const unit = (n, low, rul = low + 10, main = "Fuel flow") => ({ unit: n, low, rul, high: rul + 10, cycle: 100 + n, main, action: statusFor(low, 20, 14) });
const units = [unit(1, 80), unit(2, 5, 15, "Turbine outlet temperature"), unit(12, 34), unit(3, 34.01), unit(4, 62)];

test("status uses the same limits as the service", () => {
  assert.deepEqual([0, 34, 34.01, 62, 62.01].map((v) => statusFor(v, 20, 14)), ["book", "book", "plan", "plan", "run"]);
  assert.equal(statusFor(50, 45, 14), "book");
});
test("counts and bands cover every unit once", () => {
  assert.deepEqual(countBy(units), { book: 2, plan: 2, run: 1 });
  const bands = dueBands(units, 14);
  assert.equal(bands.reduce((n, b) => n + b.total, 0), units.length);
  assert.equal(bands[0].book, 1);
});
test("search takes a number, a unit name or a reading", () => {
  const ids = (o) => select(units, o).map((u) => u.unit);
  assert.deepEqual(ids({ query: "1" }), [12, 1]);
  assert.deepEqual(ids({ query: "Unit 12" }), [12]);
  assert.deepEqual(ids({ query: "turbine" }), [2]);
  assert.deepEqual(ids({ status: "plan" }), [3, 4]);
  assert.deepEqual(ids({ band: 0 }), [2]);
  assert.deepEqual(ids({ sort: "unit", down: true }), [12, 4, 3, 2, 1]);
  assert.deepEqual(ids({ sort: "nonsense" }), ids({}));
});
test("csv quotes only what needs it", () => assert.equal(toCsv([["a", 'say "hi", ok'], [1, null]]), 'a,"say ""hi"", ok"\n1,\n'));
test("readings files give clear errors", () => {
  const good = "cycle,s2\n" + [1, 2, 3, 4, 5].map((c) => `${c},${c}.5`).join("\n");
  assert.deepEqual(parseReadings(good, ["s2"])[4], { cycle: 5, sensors: { s2: 5.5 } });
  assert.throws(() => parseReadings("", ["s2"]), /empty/);
  assert.throws(() => parseReadings("cycle\n1", ["s2"]), /Missing: s2/);
  assert.throws(() => parseReadings("cycle,s2\n1,2", ["s2"]), /has 1 cycle\. At least 5/);
  assert.throws(() => parseReadings(good.replace("3.5", "high"), ["s2"]), /Row 4, column s2: "high" is not a number/);
  assert.throws(() => parseReadings(good.replace("3.5", ""), ["s2"]), /value is missing/);
});
