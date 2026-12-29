"""Turn results/metrics.json into the tables, error analysis and charts people read."""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from headroom import CAP
from headroom.experiments import INTERIM, NAMES, RESULTS, calibrate, tuned, winner

BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e3e3e3"
BANDS = [(0, 25), (25, 50), (50, 75), (75, 100), (100, CAP + 1)]


def table(rows: dict, coverage=False) -> str:
    head = ["Model", "RMSE (95% range)", "C-MAPSS score", "Late", "RMSE, no 125 limit"]
    if coverage:
        head.append("Truth inside 90% range")
    lines = ["| " + " | ".join(head) + " |", "|---" + "|---:" * (len(head) - 1) + "|"]
    best = min(rows, key=lambda f: rows[f]["rmse"])
    for f, r in rows.items():
        lo, hi = r["rmse_range95"]
        name = f"**{NAMES[f]}**" if f == best else NAMES[f]
        cells = [name, f"{r['rmse']:.1f} ({lo:.1f} to {hi:.1f})", f"{r['score']:,.0f}",
                 f"{r['late_share']:.0%}", f"{r['rmse_uncapped']:.1f}"]  # fmt: skip
        if coverage:
            cells.append(f"{r['range_coverage']:.0%}")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def verdict(d: dict, where: str) -> str:
    diff, (lo, hi) = d["difference"], d["range95"]
    words = "did not beat" if diff >= 0 else "beat"
    sure = "clear of zero" if lo * hi > 0 else "the range includes zero, so this gap could be chance"
    return (f"**The LSTM {words} gradient boosting on {where}**: RMSE difference {diff:+.1f} cycles "
            f"(95% range {lo:+.1f} to {hi:+.1f}; {sure}).")  # fmt: skip


def style(ax, title, x, y):
    ax.set_title(title, loc="left", fontsize=12, color=INK, fontweight="bold")
    ax.set_xlabel(x, color=MUTED)
    ax.set_ylabel(y, color=MUTED)
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, length=0)
    ax.spines[:].set_visible(False)


def test_frame(subset: str, family: str) -> pd.DataFrame:
    z = np.load(INTERIM / f"test-{subset}.npz")
    params = dict(tuned(family)["best"]) | ({"conditions": 6} if subset == "FD002" else {})
    pred, true = np.minimum(z[family], CAP), np.minimum(z["true"], CAP)
    low, high = calibrate(subset, family, params).predict(pred)
    return pd.DataFrame({"unit": z["units"], "true": true, "pred": pred, "low": low, "high": high,
                         "error": pred - true, "full_true": z["true"]})  # fmt: skip


def error_analysis(subset: str, family: str) -> str:
    d = test_frame(subset, family)
    worst = d.reindex(d["error"].abs().sort_values(ascending=False).index).head(10)
    late, w_late = int((d["error"] > 0).sum()), int((worst["error"] > 0).sum())
    s = np.expm1(np.where(d["error"] < 0, -d["error"] / 13, d["error"] / 10))
    top = np.sort(s)[-5:].sum() / s.sum()
    out = [
        f"### {subset}", "",
        (f"{late} of {len(d)} test units were predicted late. Among the ten worst, {w_late} were late and "
        f"{10 - w_late} early. The five costliest units make up {top:.0%} of the score."), "",
        "| Unit | True cycles left | Estimated | Likely range | Error |", "|---:|---:|---:|---:|---|",
    ]  # fmt: skip
    for r in worst.itertuples():
        side = "late" if r.error > 0 else "early"
        true = f"{r.true:.0f}" + ("+" if r.full_true > CAP else "")
        out.append(f"| {r.unit} | {true} | {r.pred:.0f} | {r.low:.0f} to {r.high:.0f} "
                   f"| {abs(r.error):.0f} {side} |")  # fmt: skip
    out += ["", "| True cycles left | Units | RMSE | Average error | Late |", "|---|---:|---:|---:|---:|"]
    for a, b in BANDS:
        g = d[(d["true"] >= a) & (d["true"] < b)]
        if len(g):
            out.append(f"| {a} to {min(b, CAP)} | {len(g)} | {np.sqrt((g['error'] ** 2).mean()):.1f} "
                       f"| {g['error'].mean():+.1f} | {(g['error'] > 0).mean():.0%} |")  # fmt: skip
    return "\n".join(out)


def cost_table(c: dict) -> str:
    label = {"run_to_failure": "Run to failure", "fixed_age": "Replace at a fixed age",
             "middle": "Act on the estimate", "low_end": "Act on the low end of the range",
             "perfect": "Perfect foresight"}  # fmt: skip
    ratios = list(c["by_failure_cost"])
    out = ["| Rule | " + " | ".join(f"Failure costs {r}x" for r in ratios) + " | Failures | Life used |",
           "|---" + "|---:" * (len(ratios) + 2) + "|"]  # fmt: skip
    for k, name in label.items():
        cells = [f"{c['by_failure_cost'][r][k]['cost_per_1000_cycles']:.1f}" for r in ratios]
        fails = [c["by_failure_cost"][r][k]["failures_in_service"] for r in ratios]
        used = [c["by_failure_cost"][r][k]["life_used"] for r in ratios]
        span = lambda v, f: f(v[0]) if min(v) == max(v) else f"{f(min(v))} to {f(max(v))}"
        cells += [span(fails, str), span(used, "{:.0%}".format)]
        out.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def charts(m: dict, best: str) -> None:
    plt.rcParams.update({"font.family": "sans-serif", "figure.facecolor": "white", "savefig.dpi": 150})
    d = test_frame("FD001", best).sort_values("true", ignore_index=True)
    fig, ax = plt.subplots(figsize=(9, 4.6), layout="constrained")
    x = np.arange(len(d))
    ax.vlines(x, d["low"], d["high"], color=BLUE, alpha=0.28, linewidth=4, label="Likely range (90%)")
    ax.plot(x, d["true"], color=INK, linewidth=2, label="True cycles left")
    ax.scatter(x, d["pred"], color=BLUE, s=28, edgecolor="white", linewidth=1, zorder=3, label="Estimate")
    style(ax, "FD001 test units, shortest remaining life first", "Test unit", "Cycles left (limit 125)")
    ax.legend(frameon=False, loc="upper left")
    fig.savefig(RESULTS / "test_predictions.png")

    fd2 = m["FD002_validation"]
    fams = ["ridge", "boosting", "lstm"]
    fig, ax = plt.subplots(figsize=(9, 3.4), layout="constrained")
    y = np.arange(3)
    for k, (key, color, name) in enumerate(
        (("unchanged", ORANGE, "Unchanged"), ("corrected", BLUE, "Corrected for operating condition"))
    ):
        v = [fd2[key][f]["rmse"] for f in fams]
        ax.barh(y + (k - 0.5) * 0.38, v, 0.34, color=color, label=name)
        for i, n in enumerate(v):
            ax.text(n + 0.25, y[i] + (k - 0.5) * 0.38, f"{n:.1f}", va="center", color=INK, fontsize=10)
    ax.set_yticks(y, ["Linear regression", "Gradient boosting", "LSTM"])
    ax.invert_yaxis()
    style(ax, "FD002: error before and after correcting for operating condition", "RMSE, cycles", "")
    ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncols=2)
    fig.savefig(RESULTS / "fd002.png")

    path = INTERIM / "metropt_distance.pkl"
    if path.exists():
        from headroom.compressor import FAILURES

        dist = pd.read_pickle(path)
        fig, axes = plt.subplots(2, 1, figsize=(9, 5.2), sharex=True, layout="constrained")
        titles = {
            "fixed": "Healthy pattern learned once, in February",
            "moving": "Healthy pattern relearned every day (exploratory)",
        }
        for ax, (key, title) in zip(axes, titles.items(), strict=True):
            line = dist[key].dropna().resample("1h").mean()  # leaves a break where recording stopped
            ax.plot(line.index, line, color=BLUE, linewidth=1)
            ax.axhline(1, color=MUTED, linewidth=1.5, linestyle=(0, (6, 4)))
            for i, (a, b) in enumerate(FAILURES):
                end = max(pd.Timestamp(b), pd.Timestamp(a) + pd.Timedelta("1D"))
                label = None if i else "Reported air leak"
                ax.axvspan(pd.Timestamp(a), end, color=ORANGE, alpha=0.45, linewidth=0, label=label)
            style(ax, title, "", "Times alarm level")
        axes[0].legend(frameon=False, loc="upper left")
        fig.savefig(RESULTS / "compressor.png")


def compressor_section(c: dict) -> list[str]:
    names = {
        "fixed_baseline": "Healthy pattern learned once (rule fixed before seeing data)",
        "moving_baseline": "Healthy pattern relearned daily (exploratory)",
        "time_under_load": "Time under load (exploratory)",
    }
    first, moving = c["fixed_baseline"], c["moving_baseline"]
    out = [
        "## A real compressor (MetroPT-3)",
        "",
        (
            "Six months of readings from one metro train air compressor, with four reported air leaks. "
            "The first rule was written down before the data was downloaded; the other two were written down "
            "after seeing the first result and run once each (DECISIONS.md, D-024 to D-027)."
        ),
        "",
        (
            "| Rule | Leaks warned of in the 7 days before | Same alarms at random times | Chance of doing as well "
            "by luck | Hours in alarm | False alarms a month |"
        ),
        "|---|---:|---:|---:|---:|---:|",
    ]
    for k, name in names.items():
        r = c[k]
        out.append(
            f"| {name} | {r['warned']} of 4 | {r['warned_by_chance']} of 4 | {r['chance_of_doing_as_well']:.0%} "
            f"| {r['share_of_hours_in_alarm']:.0%} | {r['false_alarms_per_month']} |"
        )
    out += [
        "",
        (
            f"The first rule is not useful: its alarm was on {first['share_of_hours_in_alarm']:.0%} of the time, "
            "because the machine drifted away from its February pattern. Relearning the healthy pattern daily cuts "
            f"that to {moving['share_of_hours_in_alarm']:.0%}. Four failures are too few to show that it beats luck."
        ),
        "",
        "![Distance from healthy running over time](compressor.png)",
        "",
    ]
    return out


def write_report() -> None:
    m = json.loads((RESULTS / "metrics.json").read_text())
    best = winner()
    t = m["final_test"]
    fd2, moved = m["FD002_validation"], m["FD001_models_used_on_FD002"]
    age = m["FD001_without_age"]
    out = [
        "# Results", "",
        ("Written by `headroom report` from `metrics.json`. RMSE is the typical error in cycles. "
        "Lower is better for RMSE and score. Unless stated, lives are limited to 125 cycles."), "",
        "## Final test (NASA's own test units, scored once)", "",
        verdict(t["FD001"]["lstm_minus_boosting"], "FD001"), "",
        verdict(t["FD002"]["lstm_minus_boosting"], "FD002"), "",
        "### FD001, one operating condition", "", table(t["FD001"]["models"], True), "",
        "### FD002, six operating conditions, sensors corrected for condition", "",
        table(t["FD002"]["models"], True), "",
        "![Estimates and ranges for each test unit](test_predictions.png)", "",
        "## Validation (used to choose models and settings)", "",
        "Five groups of whole units; each unit is predicted by a model that never saw it.", "",
        verdict(m["lstm_minus_boosting_FD001"], "FD001 validation"), "",
        table(m["FD001_validation"]), "",
        "Single LSTM runs differ by random seed: RMSE "
        + ", ".join(f"{v:.1f}" for v in m["FD001_validation"]["lstm"]["rmse_each_seed"]) + ".", "",
        "**Does unit age do the work?** Without age, RMSE moves from "
        + " and from ".join(
            f"{m['FD001_validation'][f]['rmse']:.1f} to {age[f]['rmse']:.1f} ({NAMES[f].lower()})" for f in age
        ) + ".", "",
        "## What breaks on FD002", "",
        ("FD002 units switch between six operating conditions. Sensors move with the condition far more than "
        "they move with wear, so the wear signal is hidden until each condition is scaled separately."), "",
        "| Model | Trained on FD001, used on FD002 | Retrained, unchanged | Retrained, corrected |",
        "|---|---:|---:|---:|",
        *[f"| {NAMES[f]} | {moved[f]['rmse']:.1f} | {fd2['unchanged'][f]['rmse']:.1f} "
          f"| {fd2['corrected'][f]['rmse']:.1f} |" for f in NAMES], "",
        "![FD002 error before and after correction](fd002.png)", "",
        "## What the estimates are worth", "",
        ("Relative cost per 1,000 cycles in service on FD001 units, where one planned job costs 1. A job needs "
        f"{m['maintenance_cost_FD001']['lead']} cycles' notice and can only happen every "
        f"{m['maintenance_cost_FD001']['window_every']} cycles. The costs are illustrative, not industry figures."),
        "", cost_table(m["maintenance_cost_FD001"]), "",
        f"## Error analysis: {NAMES[best].lower()} on the test units", "",
        "Late means the unit fails before the estimate says. A plus sign means the true life is above 125.", "",
        error_analysis("FD001", best), "", error_analysis("FD002", best), "",
    ]  # fmt: skip
    path = RESULTS / "compressor.json"
    if path.exists():
        out += compressor_section(json.loads(path.read_text()))
    (RESULTS / "RESULTS.md").write_text("\n".join(out))
    charts(m, best)
