"""Every result printed in the README must match the files the code wrote."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
README = (ROOT / "README.md").read_text()
M = json.loads((ROOT / "results/metrics.json").read_text())
C = json.loads((ROOT / "results/compressor.json").read_text())


def row(label: str) -> list[str]:
    line = next(x for x in README.splitlines() if x.startswith("|") and label in x)
    return [c.strip().strip("*") for c in line.strip("|").split("|")][1:]


def test_model_table():
    names = {
        "mean_life": "Average life minus age",
        "ridge": "Linear regression",
        "boosting": "**Gradient boosting**",
        "lstm": "LSTM neural network",
    }
    for key, label in names.items():
        want = []
        for subset in ("FD001", "FD002"):
            r = M["final_test"][subset]["models"][key]
            want += [f"{r['rmse']:.1f}", f"{r['score']:,.0f}"]
        assert row(label) == want, label


def test_cost_table():
    names = {
        "run_to_failure": "Run to failure",
        "fixed_age": "best fixed age",
        "middle": "Act on the estimate",
        "low_end": "low end of the range",
        "perfect": "Perfect foresight",
    }
    cost = M["maintenance_cost_FD001"]["by_failure_cost"]["10"]
    for key, label in names.items():
        r = cost[key]
        want = [f"{r['cost_per_1000_cycles']:.1f}", str(r["failures_in_service"]), f"{r['life_used']:.0%}"]
        assert row(label) == want, label
    saving = 1 - cost["low_end"]["cost_per_1000_cycles"] / cost["fixed_age"]["cost_per_1000_cycles"]
    assert f"about {saving:.0%} less" in README


def test_numbers_in_the_text():
    for subset in ("FD001", "FD002"):
        share = M["final_test"][subset]["models"]["boosting"]["range_coverage"]
        assert f"{share:.0%} of {subset} engines" in README
    fd002 = M["FD002_validation"]
    before = fd002["unchanged"]["boosting"]["rmse"]
    after = next(v for k, v in fd002.items() if k != "unchanged")["boosting"]["rmse"]
    assert f"was {before:.1f} cycles" in README
    assert f"brought it to {after:.1f}" in README
    assert f"on {C['fixed_baseline']['share_of_hours_in_alarm']:.0%} of the time" in README
    assert f"cut that to {C['moving_baseline']['share_of_hours_in_alarm']:.0%}" in README


def test_linked_files_exist():
    for target in re.findall(r"\]\((?!http)([^)#]+)\)", README):
        assert (ROOT / target).exists(), target
