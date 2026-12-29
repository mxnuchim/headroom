# Design: remaining useful life for rotating equipment

Results are in [results/RESULTS.md](../results/RESULTS.md). Decisions and rejected options are in [DECISIONS.md](../DECISIONS.md).

## 1. The maintenance decision

An offshore gas compressor can only be worked on in a planned shutdown, and spares and crew need notice. At each review the planner either books the unit into a coming shutdown or leaves it running.

| Prediction | What happens | Cost |
|---|---|---|
| Late: the unit fails before we expect | Failure in service | Lost production, secondary damage, emergency crew and spares, safety exposure |
| Early: the unit had more life | Job done too soon | Unused life, an unnecessary intervention, a wasted place in the shutdown |

Late is worse, so the rule is cautious: **book when the low end of the likely range no longer covers the notice period plus the wait for a shutdown.** The simulation uses 20 cycles' notice and a shutdown every 14 cycles. Those numbers and the cost ratios are illustrative.

## 2. The data

NASA's C-MAPSS files hold simulated turbofan engines. Each row is one cycle: unit, cycle, three operating settings and 21 sensors. Training engines run to failure; test engines stop earlier and the true remaining life is given separately.

| Subset | Train / test units | Operating conditions | Fault modes | Used here |
|---|---:|---:|---|---|
| FD001 | 100 / 100 | 1 | High-pressure compressor | Yes |
| FD002 | 260 / 259 | 6 | High-pressure compressor | Yes |
| FD003 | 100 / 100 | 1 | High-pressure compressor, fan | No |
| FD004 | 249 / 248 | 6 | High-pressure compressor, fan | No |

NASA's readme gives FD004 as 248 / 249, but the files hold 249 / 248.

### What it cannot tell us about oilfield equipment

- It is simulated, with one reading per cycle. Real machines give uneven, faulty and missing data.
- It has no vibration, lube-oil, bearing or seal readings, which is where many pump and compressor faults show first.
- It covers slow gas-path wear only. Seal failure, surge, fouling, liquid carry-over and operator error are absent.
- Every training unit fails. Real fleets are mostly repaired first, so true failure times are rare and need survival methods.
- Cycles are not running hours, and duty offshore changes with production.

**The method carries over; the trained model does not.** The [MetroPT-3](https://archive.ics.uci.edu/dataset/791/metropt+3+dataset) stage tests part of the approach on a real compressor.

## 3. Keeping the test honest

- **Split by unit, never by row.** Neighbouring cycles are nearly identical, so a row split would let the model recognise an engine it has already seen.
- **Five groups of units.** Each unit is predicted by a model that never saw it.
- **Everything is learned from training units only:** sensor scaling, operating conditions, which sensors to drop.
- **Features look backwards only.** A test changes the future and checks that past features do not move.
- **Checks at random moments in life**, because test histories stop at an unknown point.
- **The test set is scored once.** A lock file refuses a second run and records any override.
- **Disclosure:** summary figures for the FD001 test answers (range, mean, share above 125) were seen while checking the files. No choice used them.

One limit remains: settings were chosen on the same validation units used to report validation results, so those are slightly optimistic. The final test does not have this problem.

## 4. Models, simplest first

1. **Average life minus age.** What you would do with no sensors.
2. **Linear regression** on the latest value, 30-cycle mean, spread and slope of each sensor, plus age.
3. **Gradient boosting** on the same features, so any gain comes from the model.
4. **LSTM** on the last 30 cycles directly. Three seeds, averaged.

## 5. Measures

With d = estimate − truth, each unit scores `exp(−d/13) − 1` when early and `exp(d/10) − 1` when late. Ten cycles late scores 1.72; ten early scores 1.16. Lower is better.

Models are chosen on RMSE with lives limited to 125 cycles. The score is reported but does not choose, because it grows exponentially and a few units dominate it. 95% ranges come from resampling whole units.

The likely range is conformal: it takes the errors made on unseen units and adds them around the estimate, separately for low, middle and high estimates.

## 6. Repository, tests and milestones

| Path | Holds |
|---|---|
| `src/headroom/` | Loading, features, split, models, ranges, cost rules, service and dashboard |
| `tests/` | Checks that run on small synthetic files, so they need no download |
| `results/` | Every number and chart, written by the code |
| `artifacts/` | The chosen model and the demonstration fleet |
| `docs/` | This design and the reason for each modelling choice |

The tests that matter most: no unit on both sides of a split; changing the future leaves past features unchanged; a late error scores worse than an equal early one; short histories still get an estimate; the service gives the same answer as the evaluation; every result in the README matches `results/metrics.json`.

Planned as seven evenings of two to three hours:

| Evening | Work | Done when |
|---|---|---|
| 1 | Loader, life labels, checks on the files | Unit counts match and bad files are refused |
| 2 | Features and split by unit | Leakage tests pass |
| 3 | Two baselines and both measures | `metrics.json` holds validation results |
| 4 | Gradient boosting, LSTM, tuning | All models compared on the same units |
| 5 | Likely ranges, cost simulation, FD002 | Settings frozen, then one final test run |
| 6 | Service, dashboard, Docker | Container healthy, bad requests refused |
| 7 | Real compressor stage, README, review | Every published number traced to a file |

## 7. Assumptions

1. One cycle stands for one operating day in the compressor story only.
2. The reader may not know machine learning; the dashboard user certainly need not.
3. Labels are limited to 125 cycles, following common practice for this dataset.
4. No proprietary data is used and no field validation is claimed.

## Sources

- Data: [NASA Open Data Portal](https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data). Original paper: Saxena, Goebel, Simon and Eklund, [Damage Propagation Modeling for Aircraft Engine Run-to-Failure Simulation](https://ntrs.nasa.gov/citations/20090029214), 2008.
- Score formula as printed in [Zhou et al., 2020](https://arxiv.org/abs/2008.03961). The 2008 paper itself could not be opened, so sensor names and the formula should be checked against it. [One 2025 paper](https://arxiv.org/abs/2511.04723) prints the two constants the wrong way round.
- Real compressor: Davari et al., [MetroPT-3](https://doi.org/10.24432/C5VW3R), UCI, CC BY 4.0.
