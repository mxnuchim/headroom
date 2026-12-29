"""Validation runs, the one-off final test, and the files in results/."""

import json
from datetime import datetime
from pathlib import Path

import numpy as np

from headroom import CAP, policy
from headroom.data import load_test, load_train
from headroom.intervals import Ranges
from headroom.metrics import bootstrap, rmse, summary
from headroom.models import MeanLife, boosting, ridge
from headroom.split import check_points, unit_folds

RAW, INTERIM, RESULTS = Path("data/raw"), Path("data/interim"), Path("results")
NAMES = {
    "mean_life": "Average life minus age",
    "ridge": "Linear regression",
    "boosting": "Gradient boosting",
    "lstm": "LSTM (average of 3 seeds)",
}
GRID = {
    "mean_life": [{}],
    "ridge": [{"alpha": a} for a in (10.0, 100.0, 1000.0, 10000.0)],
    "boosting": [{"leaves": n, "min_leaf": m} for n in (7, 15, 31, 63) for m in (50, 200)],
    "lstm": [{"hidden": h} for h in (16, 32, 64)],
}


def make(family: str, **params):
    if family == "mean_life":
        return MeanLife()
    if family == "lstm":
        from headroom.lstm import LstmModel  # PyTorch is only needed for training

        return LstmModel(**params)
    return {"ridge": ridge, "boosting": boosting}[family](**params)


def held_out_predictions(df, family: str, params: dict) -> np.ndarray:
    """Predict every row using a model that never saw that row's unit. Shape: (seeds, rows)."""
    out = None
    for train, val in unit_folds(df["unit"]):
        tr, va = df["unit"].isin(train).to_numpy(), df["unit"].isin(val).to_numpy()
        model = make(family, **params).fit(df[tr].reset_index(drop=True))
        held = df[va].reset_index(drop=True)
        pred = model.predict_each(held) if family == "lstm" else model.predict(held)[None]
        if out is None:
            out = np.zeros((len(pred), len(df)))
        out[:, va] = pred
    return out


def _key(params: dict) -> str:
    return "_".join(f"{k}{v:g}" for k, v in params.items()) or "default"


def cached(subset: str, family: str, params: dict) -> np.ndarray:
    """Held-out predictions, kept on disk so later steps do not retrain."""
    path = INTERIM / f"{subset}-{family}-{_key(params)}.npy"
    if not path.exists():
        INTERIM.mkdir(parents=True, exist_ok=True)
        np.save(path, held_out_predictions(load_train(RAW, subset), family, params))
    return np.load(path)


def tune(family: str, subset: str = "FD001") -> dict:
    """Pick settings by capped RMSE at the check points. Validation units only."""
    df = load_train(RAW, subset)
    m = check_points(df)
    truth = np.minimum(df["rul"].to_numpy(float), CAP)[m]
    trials = []
    for params in GRID[family]:
        # The LSTM grid uses one seed; the chosen size is then rerun with three.
        run = {**params, "seeds": (0,)} if family == "lstm" else params
        path = INTERIM / f"{subset}-{family}-tune-{_key(params)}.npy"
        if not path.exists():
            INTERIM.mkdir(parents=True, exist_ok=True)
            np.save(path, held_out_predictions(df, family, run))
        pred = np.minimum(np.load(path).mean(0)[m], CAP)
        trials.append({"params": params, "rmse": rmse(pred, truth)})
        print(family, params, round(trials[-1]["rmse"], 3), flush=True)
    best = min(trials, key=lambda t: t["rmse"])["params"]
    result = {"best": best, "trials": trials}
    (INTERIM / f"tuned-{family}.json").write_text(json.dumps(result))
    return result


def tuned(family: str) -> dict:
    return json.loads((INTERIM / f"tuned-{family}.json").read_text())


def checks(subset: str, family: str, params: dict):
    df = load_train(RAW, subset)
    m = check_points(df)
    return cached(subset, family, params)[:, m], df["rul"].to_numpy(float)[m], df["unit"][m].to_numpy()


def validation_row(subset: str, family: str, params: dict) -> dict:
    each, true, units = checks(subset, family, params)
    pred = each.mean(0)
    p, t = np.minimum(pred, CAP), np.minimum(true, CAP)
    row = {"params": params, **summary(pred, true, CAP)}
    row["rmse_range95"] = bootstrap(lambda i: rmse(p[i], t[i]), units)
    if len(each) > 1:
        row["rmse_each_seed"] = [rmse(e, t) for e in each]
    return row


def compare(subset, a, a_params, b, b_params) -> dict:
    """RMSE of a minus RMSE of b on the same checks. Below zero means a is better."""
    ea, true, units = checks(subset, a, a_params)
    eb, _, _ = checks(subset, b, b_params)
    t = np.minimum(true, CAP)
    pa, pb = np.minimum(ea.mean(0), CAP), np.minimum(eb.mean(0), CAP)
    low, high = bootstrap(lambda i: rmse(pa[i], t[i]) - rmse(pb[i], t[i]), units)
    return {"a": a, "b": b, "difference": rmse(pa, t) - rmse(pb, t), "range95": [low, high]}


def save(section: str, value) -> None:
    path = RESULTS / "metrics.json"
    RESULTS.mkdir(exist_ok=True)
    data = json.loads(path.read_text()) if path.exists() else {}
    data[section] = value
    path.write_text(json.dumps(data, indent=2) + "\n")


def write_baselines() -> dict:
    """The two simplest models, on validation units of FD001."""
    out = {f: validation_row("FD001", f, tune(f)["best"]) for f in ("mean_life", "ridge")}
    save("FD001_validation", out)
    return out


def write_validation() -> None:
    """All models on FD001, the role of age, and FD002 with and without correction."""
    best = {f: tuned(f)["best"] for f in NAMES}
    fd1 = {f: validation_row("FD001", f, p) for f, p in best.items()}
    save("FD001_validation", fd1)
    save("tuning_FD001", {f: tuned(f)["trials"] for f in NAMES})
    save("lstm_minus_boosting_FD001",
         compare("FD001", "lstm", best["lstm"], "boosting", best["boosting"]))  # fmt: skip
    save("FD001_without_age", {
        f: validation_row("FD001", f, {**best[f], "use_age": False}) for f in ("ridge", "boosting")
    })  # fmt: skip
    fd2 = {"unchanged": {}, "corrected": {}}
    for f, p in best.items():
        fd2["unchanged"][f] = validation_row("FD002", f, p)
        fd2["corrected"][f] = (
            fd2["unchanged"][f] if f == "mean_life"
            else validation_row("FD002", f, {**p, "conditions": 6})
        )  # fmt: skip
    save("FD002_validation", fd2)
    save("FD002_lstm_minus_boosting", compare(
        "FD002", "lstm", {**best["lstm"], "conditions": 6},
        "boosting", {**best["boosting"], "conditions": 6}))  # fmt: skip
    save("FD001_models_used_on_FD002", transfer(best))


def transfer(best: dict) -> dict:
    """Train on one operating condition, then face six. No retraining."""
    one, six = load_train(RAW, "FD001"), load_train(RAW, "FD002")
    m = check_points(six)
    true = six["rul"].to_numpy(float)[m]
    return {f: summary(make(f, **p).fit(one).predict(six)[m], true, CAP) for f, p in best.items()}


def winner() -> str:
    data = json.loads((RESULTS / "metrics.json").read_text())["FD001_validation"]
    return min(data, key=lambda f: data[f]["rmse"])


def calibrate(subset: str, family: str, params: dict) -> Ranges:
    each, true, units = checks(subset, family, params)
    return Ranges().fit(each.mean(0), true, units)


def write_policy(ratios=(3, 5, 10, 20)) -> dict:
    """Cost of each maintenance rule on FD001 units, always judged on units not used to set it."""
    family = winner()
    params = tuned(family)["best"]
    df = load_train(RAW, "FD001")
    m = check_points(df)
    pred = cached("FD001", family, params).mean(0)
    unit, rul = df["unit"].to_numpy(), df["rul"].to_numpy(float)
    life = df.groupby("unit")["cycle"].max()
    results = {r: {} for r in ratios}
    plans = {k: {} for k in ("low_end", "middle", "perfect", "run_to_failure")}
    ages = {r: {} for r in ratios}
    for train, val in unit_folds(unit):
        fit = m & np.isin(unit, list(train))
        ranges = Ranges().fit(pred[fit], rul[fit], unit[fit])
        for r in ratios:
            age = policy.best_fixed_age(life[sorted(train)], r)
            ages[r] |= {u: policy.fixed_age(age, life[u]) for u in val}
        for u in val:
            p = pred[unit == u]
            low = ranges.predict(p)[0]
            plans["low_end"][u] = policy.outcome(policy.first_order(low), life[u])
            plans["middle"][u] = policy.outcome(policy.first_order(p), life[u])
            plans["perfect"][u] = policy.perfect(life[u])
            plans["run_to_failure"][u] = (int(life[u]), True)
    for r in ratios:
        for name, plan in {**plans, "fixed_age": ages[r]}.items():
            got = [plan[u] for u in life.index]
            results[r][name] = {
                "cost_per_1000_cycles": policy.cost_rate(got, r),
                "failures_in_service": int(sum(o[1] for o in got)),
                "life_used": float(np.mean([o[0] / life[u] for o, u in zip(got, life.index, strict=True)])),
            }  # fmt: skip
    out = {"model": family, "units": len(life), "lead": policy.LEAD,
           "window_every": policy.WINDOW_EVERY, "by_failure_cost": results}  # fmt: skip
    save("maintenance_cost_FD001", out)
    return out


def final_test(override: str | None = None) -> dict:
    """Score the frozen models on NASA's test units. Runs once."""
    lock = RESULTS / "final_test.lock.json"
    history = json.loads(lock.read_text()) if lock.exists() else []
    if history and not override:
        raise SystemExit(f"The final test already ran at {history[0]['at']}. It is meant to run once.")
    out = {}
    for subset, conditions in (("FD001", 1), ("FD002", 6)):
        train = load_train(RAW, subset)
        test, true = load_test(RAW, subset)
        last = ~test["unit"].duplicated(keep="last").to_numpy()
        units, preds, rows = test["unit"][last].to_numpy(), {}, {}
        capped = np.minimum(true, CAP)
        for family in NAMES:
            params = dict(tuned(family)["best"])
            if conditions > 1 and family != "mean_life":
                params["conditions"] = conditions
            preds[family] = p = make(family, **params).fit(train).predict(test, last)
            low, high = calibrate(subset, family, params).predict(np.minimum(p, CAP))
            hit = (capped >= low) & (capped <= high)
            pc = np.minimum(p, CAP)
            rows[family] = {
                "params": params, **summary(p, true, CAP),
                "rmse_range95": bootstrap(lambda i, pc=pc: rmse(pc[i], capped[i]), units),
                "range_coverage": float(hit.mean()),
                "range_coverage_95": bootstrap(lambda i, hit=hit: hit[i].mean(), units),
                "range_width": float((high - low).mean()),
            }  # fmt: skip
        a, b = np.minimum(preds["lstm"], CAP), np.minimum(preds["boosting"], CAP)
        diff = lambda i: rmse(a[i], capped[i]) - rmse(b[i], capped[i])
        out[subset] = {
            "models": rows,
            "lstm_minus_boosting": {"difference": diff(np.arange(len(true))),
                                    "range95": bootstrap(diff, units)},
        }  # fmt: skip
        INTERIM.mkdir(parents=True, exist_ok=True)
        np.savez(INTERIM / f"test-{subset}.npz", units=units, true=true, **preds)
    save("final_test", out)
    history.append({"at": datetime.now().astimezone().isoformat(timespec="minutes"),
                    "override_reason": override})  # fmt: skip
    lock.write_text(json.dumps(history, indent=2) + "\n")
    return out
