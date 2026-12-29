"""Facts the interface shows that are too slow to work out on each start: status changes and evidence.

Written by `headroom export` from the saved model, the result files and NASA's answer file.
"""

import json
from pathlib import Path

import pandas as pd

from headroom import CAP, policy

ROOT = Path(__file__).parents[2]
RULES = ("run_to_failure", "fixed_age", "middle", "low_end", "perfect")


def status_change(lows: list[float], action) -> dict:
    """How long a unit has held its current status, and what it was before."""
    held = [action(v) for v in lows]
    start = len(held)
    while start and held[start - 1] == held[-1]:
        start -= 1
    return {"since": len(held) - start, "was": held[start - 1] if start else None}


def changes(service, fleet: pd.DataFrame, action) -> dict[str, dict]:
    return {
        str(unit): status_change(service.history(df.reset_index(drop=True))["low"], action)
        for unit, df in fleet.groupby("unit")
    }


def evidence(root: Path = ROOT) -> dict:
    """The measured results the interface quotes, copied from the result files."""
    metrics = json.loads((root / "results/metrics.json").read_text())
    compressor = json.loads((root / "results/compressor.json").read_text())
    cost = metrics["maintenance_cost_FD001"]
    family = cost["model"]
    test = metrics["final_test"]["FD001"]["models"][family]
    truth = [int(v) for v in (root / "data/raw/RUL_FD001.txt").read_text().split()]
    trial = {
        name: {
            "share_in_alarm": compressor[key]["share_of_hours_in_alarm"],
            "warned": compressor[key]["warned"],
            "by_luck": compressor[key]["chance_of_doing_as_well"],
            "false_a_month": compressor[key]["false_alarms_per_month"],
        }
        for name, key in (("planned", "fixed_baseline"), ("follow_up", "moving_baseline"))
    }
    return {
        "typical_error": round(test["rmse"], 1),
        "inside_range": test["range_coverage"],
        "inside_range_95": test["range_coverage_95"],
        "too_long_share": test["late_share"],
        "simulated_units": cost["units"],
        "rules": {
            times: {
                rule: {
                    "cost": round(by[rule]["cost_per_1000_cycles"], 2),
                    "failures": by[rule]["failures_in_service"],
                    "life_used": round(by[rule]["life_used"], 3),
                }
                for rule in RULES
            }
            for times, by in cost["by_failure_cost"].items()
        },
        "truth": {str(i): min(v, CAP) for i, v in enumerate(truth, 1)},
        "real_compressor": trial,
    }


def write(service, fleet: pd.DataFrame, action, folder: Path) -> None:
    out = {
        "notice": policy.LEAD,
        "window": policy.WINDOW_EVERY,
        "changes": changes(service, fleet, action),
        "evidence": evidence(),
    }
    (folder / "briefing.json").write_text(json.dumps(out) + "\n")
