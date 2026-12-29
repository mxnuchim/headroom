import { h, mark } from "./dom.js";
import { STATUS } from "./rules.js";

export const LIMIT = 125; // The tool does not look further ahead than this.
export const round = (v) => Math.round(v);
export const upTo = (v) => (v >= LIMIT - 0.05 ? `${LIMIT} or more` : String(round(v)));
export const range = (u) => (round(u.low) >= LIMIT ? `${LIMIT} or more` : `${round(u.low)} to ${upTo(u.high)}`);
export const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
export const percent = (v) => `${Math.round(v * 100)}%`;

export const status = (s, pill) => h("span", { class: `status ${s}${pill ? " pill" : ""}` }, mark(s), STATUS[s].label);

/** What to do about a unit, in one or two sentences. */
export function advice(now, need) {
  const low = round(now.low);
  if (now.action === "book") return `Book this unit now. ${low < 1 ? "It could fail at any time" : `It may last only ${plural(low, "more cycle")}`}, and a job can take up to ${need} cycles to arrange.`;
  if (now.action === "plan") return `Reserve parts and crew. It may last only ${plural(low, "more cycle")}, which leaves little slack after the ${need} a job can take.`;
  return `No booking needed yet. It should last at least ${plural(low, "more cycle")}.`;
}
