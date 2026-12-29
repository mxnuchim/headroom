"""The saved facts the interface quotes must match the model and the result files."""

import json

import pytest

from headroom import CAP, briefing, policy
from headroom.serving import ARTIFACTS, Service, action

SAVED = json.loads((ARTIFACTS / "briefing.json").read_text())


def test_status_change_counts_back_to_the_last_switch():
    status = lambda low: "book" if low <= 34 else "plan"
    assert briefing.status_change([50, 40, 30, 20], status) == {"since": 2, "was": "plan"}
    assert briefing.status_change([30, 40, 30], status) == {"since": 1, "was": "plan"}
    assert briefing.status_change([20, 10], status) == {"since": 2, "was": None}


def test_saved_evidence_matches_the_results():
    root = briefing.ROOT
    metrics = json.loads((root / "results/metrics.json").read_text())
    trial = json.loads((root / "results/compressor.json").read_text())
    e, test = SAVED["evidence"], metrics["final_test"]["FD001"]["models"]["boosting"]
    assert e["typical_error"] == round(test["rmse"], 1) and e["inside_range"] == test["range_coverage"]
    assert e["too_long_share"] == test["late_share"]
    for times, by in metrics["maintenance_cost_FD001"]["by_failure_cost"].items():
        for rule in briefing.RULES:
            assert e["rules"][times][rule]["cost"] == round(by[rule]["cost_per_1000_cycles"], 2)
            assert e["rules"][times][rule]["failures"] == by[rule]["failures_in_service"]
    assert (
        e["real_compressor"]["planned"]["share_in_alarm"]
        == trial["fixed_baseline"]["share_of_hours_in_alarm"]
    )
    assert (SAVED["notice"], SAVED["window"]) == (policy.LEAD, policy.WINDOW_EVERY)


def test_saved_truth_matches_nasa():
    raw = briefing.ROOT / "data/raw/RUL_FD001.txt"
    if not raw.exists():
        pytest.skip("NASA data is not downloaded")
    assert list(SAVED["evidence"]["truth"].values()) == [min(int(v), CAP) for v in raw.read_text().split()]


def test_introduction_quotes_the_measured_numbers():
    page = (briefing.ROOT / "src/headroom/static/index.html").read_text()
    by = SAVED["evidence"]["rules"]["10"]
    saving = round((1 - by["low_end"]["cost"] / by["fixed_age"]["cost"]) * 100)
    for rule, value in (
        ("low_end", by["low_end"]["failures"]),
        ("middle", by["middle"]["failures"]),
        ("saving", f"{saving}%"),
    ):
        assert f'data-rule="{rule}">{value}<' in page, rule
    assert f"on {SAVED['evidence']['real_compressor']['planned']['share_in_alarm']:.0%} of the time" in page
    assert SAVED["evidence"]["truth"]["40"] == 28


@pytest.mark.parametrize("unit", [3, 38, 40])
def test_saved_status_changes_match_the_model(unit):
    import pandas as pd

    fleet = pd.read_csv(ARTIFACTS / "demo_fleet.csv.gz")
    got = briefing.changes(Service(ARTIFACTS), fleet[fleet.unit == unit], action)
    assert got[str(unit)] == SAVED["changes"][str(unit)]
