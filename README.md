<div align="center">

# Headroom

**Know how long you've got before the next shutdown.**

Headroom shows maintenance planners how much life each machine has left, how sure that is,<br>and which units to book into the next shutdown.

[![tests](https://github.com/mxnuchim/headroom/actions/workflows/tests.yml/badge.svg)](https://github.com/mxnuchim/headroom/actions/workflows/tests.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-257de0)
[![MIT licence](https://img.shields.io/badge/licence-MIT-12312f)](LICENSE)

[**Live demo**](https://headroom-flame.vercel.app) · [Results](results/RESULTS.md) · [Design](docs/DESIGN.md) · [Why each choice](docs/MODELLING_CHOICES.md) · [Run it](#run-it) · [Limitations](#limitations)

</div>

[![Fleet overview: units to book, plan or keep running, and every unit's likely range against the notice a job needs](docs/images/dashboard.png)](https://headroom-flame.vercel.app)

## The problem

An offshore compressor can only be worked on in a planned shutdown, and parts and crew need notice. Book too late and it fails in service. Book too early and you throw away good life. The two mistakes don't cost the same, so a single best guess isn't enough. The planner needs to know how wrong it could be.

## The product

| Screen | What a planner does there |
|---|---|
| **Overview** | Sees how many units to book, plan or keep running, and what changed |
| **Fleet** | Searches, filters and sorts every unit, and downloads the list |
| **Unit** | Reads one unit's estimate, likely range, history and the readings behind it |
| **Planner** | Tests a longer notice or a wider gap between shutdowns |
| **Check a unit** | Sends in a file of readings and gets an estimate; nothing is stored |
| **Evidence** | Sees how accurate it was, what it would cost, and where it was weak |

[![Shutdown planner: with 45 cycles of notice instead of 20, 51 units need booking](docs/images/planner.png)](https://headroom-flame.vercel.app/app/planner?notice=45&gap=14)

It is plain HTML, CSS and JavaScript served by FastAPI, so there is one thing to deploy and no build step.

## The approach

I used NASA's C-MAPSS data, simulated turbofan engines run to failure, as a public stand-in for pumps and compressors.

- **Tested on engines the model never saw.** Data is split by engine, never by row, and NASA's test set was scored once, after every setting was frozen.
- **Simple models first.** Each complex model had to beat a calendar rule and a linear regression.
- **A range with every estimate.** The booking rule acts on the low end of that range.

![How it works: readings, estimate, likely range, then book now or keep running](docs/images/flow.svg)

## Results

Typical error (RMSE) in cycles on NASA's test engines. The C-MAPSS score punishes late estimates harder than early ones. Lower is better for both.

| Model | FD001 error | FD001 score | FD002 error | FD002 score |
|---|---:|---:|---:|---:|
| Average life minus age | 36.1 | 21,032 | 34.2 | 21,565 |
| Linear regression | 18.3 | 587 | 18.0 | 1,478 |
| **Gradient boosting** | **11.7** | **199** | **13.0** | **767** |
| LSTM neural network | 13.7 | 365 | 13.7 | 932 |

FD001 has one operating condition. FD002 has six, with sensors corrected for each.

**The LSTM did not beat gradient boosting.** It was clearly worse on FD001. On FD002 the gap could be chance.

**The 90% ranges held, and are slightly wide.** They contained the true value for 96% of FD001 engines and 93% of FD002 engines.

![Estimates and likely ranges for the 100 FD001 test engines, against the true cycles left](results/test_predictions.png)

**What it is worth.** In a simulation where a failure costs ten times a planned job:

| Maintenance rule | Relative cost | Failures in 100 units | Life used |
|---|---:|---:|---:|
| Run to failure | 48.5 | 100 | 100% |
| Replace at the best fixed age | 7.9 | 0 | 64% |
| Act on the estimate | 12.8 | 17 | 96% |
| **Act on the low end of the range** | **5.6** | **0** | **87%** |
| Perfect foresight | 5.0 | 0 | 96% |

Acting on the best guess costs more than a calendar rule. Acting on the low end of the range costs about 30% less. The costs are illustrative, and these engines were also used to choose the model.

**What breaks when conditions vary.** Retrained on FD002 without correction, gradient boosting's validation error was 18.5 cycles, because readings move more with duty than with wear. Scaling sensors within each condition brought it to 14.7.

## Limitations

- **A turbofan is not an oilfield compressor.** The data is simulated, covers one slow wear fault, and has no vibration, lube-oil or seal readings, which is where many pump and compressor faults show first. The method carries over. This trained model does not.
- **Every engine here fails.** Real machines are mostly repaired first, so true failure times are rare and need different statistics.
- **It is weakest in mid-life.** With 50 to 75 cycles left, estimates run late by 5 cycles on average on FD001 and 12 on FD002.
- **Zero failures in 100 is not zero risk.** The true rate could still be around 3%.
- **I tried a real compressor, and it was hard.** On [MetroPT-3](https://doi.org/10.24432/C5VW3R), my planned alarm warned before all four air leaks but was on 80% of the time, so it is useless. A follow-up cut that to 11%, but four leaks are too few to show it beats luck.

Before using this on a real asset I would want its failure and repair history, vibration and process data, and a trial run beside the existing maintenance plan.

## Run it

Try the [live demo](https://headroom-flame.vercel.app) first, with nothing to install. It runs on simulated engine data.

With Docker:

```bash
docker compose up --build
```

Open http://localhost:8000. The model and demonstration fleet are included, so there is nothing to download.

With [uv](https://docs.astral.sh/uv/):

```bash
uv run uvicorn headroom.api:app
```

Run the tests:

```bash
uv run --group train pytest
node --test tests/rules.test.mjs
```

The browser tests are skipped unless you add `--group ui` and run `playwright install chromium`.

Ask for an estimate while the service is running:

```bash
curl -s localhost:8000/predict -H 'content-type: application/json' -d @docs/example_request.json
```

To rebuild the results, get the data using [data/README.md](data/README.md), then follow the numbered steps in `uv run --group train headroom --help`.

## Find your way around

| Document | What it answers |
|---|---|
| [Results](results/RESULTS.md) | Every model, the worst errors, FD002, costs and the real compressor |
| [Design](docs/DESIGN.md) | The decision, the data, how leakage is avoided, tests and milestones |
| [Modelling choices](docs/MODELLING_CHOICES.md) | Each choice explained in two sentences |
| [Decisions](DECISIONS.md) | What was decided, when and why, including the gap review |
| [Learnings](LEARNINGS.md) | Problems met and how they were solved |
| [Status](IMPLEMENTATION_STATUS.md), [execution](EXECUTION.md) and [interface](INTERFACE.md) logs | What is done, in what order, and the dashboard's design rules |

## Sources and licence

Code is under the [MIT licence](LICENSE). Data: NASA C-MAPSS (Saxena and others, 2008) and MetroPT-3 (Davari and others, CC BY 4.0). Raw files are not republished here.
