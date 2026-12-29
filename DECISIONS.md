# DECISIONS.md: Headroom (formerly Predicta)

Append only. Each entry gives the choice, the reason and what was rejected. If a decision changes, add a new entry that names the old one.

## 2026-12-29: scope decisions (made by the project owner)

- **D-001 Datasets.** FD001 first, then FD002. FD002 changes the operating conditions but keeps one fault mode, so it isolates that effect. Replaces an earlier choice of FD004.
- **D-002 Framing.** The decision supported is when to book an offshore gas compressor into a planned shutdown. The turbofan is a public stand-in.
- **D-003 Real machine evidence.** Add a stage on MetroPT-3, a real air compressor. It supports early warning only, not remaining life.
- **D-004 Public access.** GitHub repository and a live demo. Nothing is published without the owner's explicit yes at each step.

## 2026-12-29: gap review before the build

### Could stop or break the build

- **D-005 Python 3.12, managed by uv.** Current scikit-learn, NumPy and SciPy need 3.12 and the Mac had 3.11. Rejected: pinning old library versions.
- **D-006 Disk budget.** Only 2.3 GB was free. Check space before each large step, keep PyTorch as a training-only extra, store MetroPT-3 as one-minute summaries.
- **D-007 Runs without the NASA data.** Commit the small trained model and the demo fleet. Tests use synthetic files, so CI and Docker need no download.
- **D-008 Model version check.** Library versions are locked and stored with the model; the service checks them at start-up, because saved scikit-learn models depend on the version.
- **D-009 Short histories.** 6 of 259 FD002 test units have under 30 cycles. Pad and mask them; never drop them silently.

### Could make the results wrong or indefensible

- **D-010 Report what FD002 actually does.** A quick check showed that correcting for operating condition only moved linear RMSE from 22.3 to 21.5, so "it breaks" was an assumption. Measure every model and report the result, large or small.
- **D-011 Choose models on capped RMSE.** With uncapped lives, 1% of checks produced over 90% of the linear model's score. The score is reported, but it does not pick the winner.
- **D-012 Plan on the low end of the range.** Point estimates are late about half the time, so the maintenance rule uses the low end of the likely range.
- **D-013 Maintenance cost simulation restored.** Compare the model with run to failure, fixed-age replacement and perfect foresight. Costs are relative and illustrative.
- **D-014 Calibrate intervals by unit.** Checks from the same unit are related. Report measured coverage with its own uncertainty.
- **D-015 Test the role of age.** Report results with and without unit age as an input.
- **D-016 Several LSTM seeds.** Report the spread, not the best run.
- **D-017 Locked final test, with a disclosure.** Summary figures for the FD001 test RUL (range, mean, share above 125) were seen while checking files. No choice uses them. The final test command refuses a second run unless overridden, and logs any override.

### Could embarrass the project in public

- **D-018 Say what the turbofan data cannot show.** No vibration, lube-oil or seal data; every unit fails; cycles are not running hours.
- **D-019 No causal wording.** The dashboard says "readings behind this estimate" and states that it is not a diagnosis.
- **D-020 Flag unfamiliar readings.** The service warns when readings fall outside the range it learned from.
- **D-021 Safe public demo.** Size limits, read-only, no stored uploads, a "demonstration only" notice.
- **D-022 Data rights.** Raw NASA and UCI files are not republished and sources are credited. Code is under the MIT licence unless the owner prefers another.
- **D-023 Defensible choices.** `docs/MODELLING_CHOICES.md` explains each choice in two sentences for interviews.

## 2026-12-29 18:39 WAT: MetroPT-3 test, written before the data was downloaded

- **D-024 Alarm rule fixed in advance.** Readings become hourly summaries: mean and spread of each analogue signal, share of time each valve signal is on, and the number of times the compressor loads. The healthy pattern is learned from the first three weeks, and the alarm level is set on the fourth: the 99th percentile of the six-hour median distance from healthy. An alarm is any run of hours above that level; runs less than 24 hours apart count as one.
- **D-025 Scoring fixed in advance.** A failure counts as warned if an alarm is active in the seven days before its reported start, and as detected if one is active during it. Every other alarm is false. The rule is not changed after seeing the result; any later variant is reported as a second, exploratory result.

## 2026-12-29 18:41 WAT: MetroPT-3 follow-ups, written after the first result and before running them

First result under D-024: an alarm was active before all four failures, but it was on for 80% of the hours watched, so it is not useful. The compressor drifted away from February's pattern within a month.

- **D-026 Two exploratory rules, each run once with no tuning.** (a) *Moving baseline*: the same distance, but "healthy" is learned again each day from days 31 to 4 before it, with the alarm level at the 99th percentile of that period. (b) *Time under load*: an air leak makes a compressor work longer to hold pressure, so alarm when the six-hour median share of time under load passes the level set in week four, as in D-024.
- **D-027 Compare with chance.** Shift each rule's alarms to random times and count the failures they would still have caught. A rule only means something if it beats this.
- The first result stays the headline. These two are labelled exploratory because they were designed after seeing it, although not after seeing how they perform.

## 2026-12-29 18:59 WAT: choices frozen before the final test

- **D-028 Frozen settings.** Linear regression alpha 1000; gradient boosting 31 leaves, at least 200 rows per leaf; LSTM 32 units, average of seeds 0, 1 and 2. FD002 uses the same settings with sensors scaled per operating condition. Chosen on FD001 validation units only.
- **D-029 Gradient boosting goes into the service.** It has the lowest validation RMSE on FD001 and on corrected FD002. This choice does not change after the final test, whatever the result.

## 2026-12-29 19:05 WAT: publishing

- **D-030 Render for the live demo.** It runs a Docker container on a free plan. Hugging Face now charges for Docker Spaces. The cost is a wait of about a minute after idle time.
- **D-031 README numbers are tested.** `tests/test_readme.py` fails if a result table and `results/metrics.json` disagree.

## 2026-12-29 19:24 WAT: hosting comparison corrected

- **D-032 Vercel is also an option; host not final.** D-030 left Vercel out. Its documentation says it runs FastAPI directly, without Docker, up to 500 MB for Python. The service measures 387 MB installed on Linux, so it should fit. Not tried yet. The owner chooses between Vercel and Render.

## 2026-12-29 19:30 WAT: product name

- **D-033 The product is called Headroom.** It names what the planner wants to know: how much life is left before they must act. "Predicta" was generic and close to an existing company, Predicta4. A quick web search found no maintenance product called Headroom; no trademark or domain check was made. Earlier log entries keep the old name.

## 2026-12-29 19:41 WAT: hosting

- **D-034 Vercel hosts the demo.** Chosen by the owner. It runs FastAPI without Docker, through a small `app.py` at the root. In a clean Linux container with one processor it was ready 2.1 seconds after a cold start, and the installed size was 387 MB of the 500 MB limit. The Render file stays as a fallback.

## 2026-12-29 21:07 WAT: interface overhaul

- **D-035 Keep plain HTML, CSS and JavaScript.** One service to deploy, no build step, and the strict content policy stays. BoardUI (React, Tailwind) and 21st components (React, Tailwind) were reviewed for patterns only: collapsible menu, linked number cards, sortable table. Switch if Headroom gains accounts, saved data or several developers.
- **D-036 An introduction page at `/`, the app at `/app`.** Every screen has its own address. The existing API addresses and answers are unchanged; new fields and addresses were only added.
- **D-037 No user accounts, avatars or map.** There is no data behind them. The bell shows real status changes; the only setting is light or dark.
- **D-038 The planner is a what-if.** It never changes the standard rule used on other screens, and its settings live in the page address.
- **D-039 Slow facts are saved with the model.** `artifacts/briefing.json` holds status changes and quoted results, so starting the service stays quick. Tests compare it with the model and the result files.
- **D-040 Show the weak results in the product.** The Evidence screen includes the four engines outside their range and the failed compressor alarm.
