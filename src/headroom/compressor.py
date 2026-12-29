"""Early warning on a real air compressor (MetroPT-3). Learns healthy running only.

There are four reported failures on one machine, so this cannot estimate remaining life.
The alarm rule was fixed in DECISIONS.md (D-024, D-025) before the data was seen.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf

ANALOGUE = ["TP2", "TP3", "H1", "DV_pressure", "Reservoirs", "Oil_temperature", "Motor_current"]
DIGITAL = ["COMP", "DV_eletric", "Towers", "MPG", "LPS", "Pressure_switch", "Oil_level", "Caudal_impulses"]
# From the failure table on the UCI page: (start, end).
FAILURES = [
    ("2020-04-18 00:00", "2020-04-18 23:59"),
    ("2020-05-29 23:30", "2020-05-30 06:00"),
    ("2020-06-05 10:00", "2020-06-07 14:30"),
    ("2020-07-15 14:30", "2020-07-15 19:00"),
]
FIT_DAYS, SET_DAYS, SMOOTH_HOURS, QUANTILE = 21, 28, 6, 0.99
JOIN = pd.Timedelta(hours=24)
LOOKBACK = pd.Timedelta(days=7)


def hourly(csv: str | Path) -> pd.DataFrame:
    """Read the 208 MB file in pieces and summarise each hour."""
    parts = []
    for chunk in pd.read_csv(csv, chunksize=200_000, parse_dates=["timestamp"]):
        chunk = chunk.astype(dict.fromkeys(ANALOGUE + DIGITAL, "float32"))
        chunk["hour"] = chunk["timestamp"].dt.floor("h")
        chunk["loads"] = (chunk["COMP"].diff() == -1).astype("float32")
        squares = chunk[ANALOGUE].astype("float64").pow(2).add_suffix("_sq")
        both = pd.concat([chunk[["hour", "loads", *ANALOGUE, *DIGITAL]], squares], axis=1)
        total = both.groupby("hour").sum()
        total["n"] = both.groupby("hour").size()
        parts.append(total)
    t = pd.concat(parts).groupby(level=0).sum()
    out = t[ANALOGUE + DIGITAL].div(t["n"], axis=0)
    for c in ANALOGUE:
        out[f"{c}_spread"] = np.sqrt((t[f"{c}_sq"] / t["n"] - out[c] ** 2).clip(lower=0))
    out["loads"] = t["loads"] / t["n"] * 360  # per full hour at one reading every 10 s
    return out[t["n"] >= 60]  # at least ten minutes of readings


def distance(h: pd.DataFrame) -> tuple[pd.Series, float]:
    """Distance from healthy running each hour, and the alarm level."""
    start = h.index[0].normalize()
    fit = h[h.index < start + pd.Timedelta(days=FIT_DAYS)]
    keep = fit.columns[fit.std() > 1e-6]
    mean, std = fit[keep].mean(), fit[keep].std()
    z = ((h[keep] - mean) / std).clip(-20, 20)
    cov = LedoitWolf().fit(z.loc[fit.index])
    d = pd.Series(np.sqrt(cov.mahalanobis(z)), h.index).rolling(f"{SMOOTH_HOURS}h").median()
    between = (h.index >= start + pd.Timedelta(days=FIT_DAYS)) & (
        h.index < start + pd.Timedelta(days=SET_DAYS)
    )
    return d, float(d[between].quantile(QUANTILE))


def moving_distance(h: pd.DataFrame, back: int = 31, gap: int = 3) -> pd.Series:
    """Distance as a multiple of the alarm level, with healthy running relearned every day."""
    out = []
    for day in pd.date_range(h.index[0].normalize() + pd.Timedelta(days=SET_DAYS), h.index[-1], freq="D"):
        past = h[(h.index >= day - pd.Timedelta(days=back)) & (h.index < day - pd.Timedelta(days=gap))]
        today = h[
            (h.index >= day - pd.Timedelta(hours=SMOOTH_HOURS)) & (h.index < day + pd.Timedelta(days=1))
        ]
        if len(past) < 24 * 7 or today.empty:
            continue
        keep = past.columns[past.std() > 1e-6]
        scale = lambda x: ((x[keep] - past[keep].mean()) / past[keep].std()).clip(-20, 20)
        cov = LedoitWolf().fit(scale(past))
        smooth = lambda x: (
            pd.Series(np.sqrt(cov.mahalanobis(scale(x))), x.index).rolling(f"{SMOOTH_HOURS}h").median()
        )
        d = smooth(today) / smooth(past).quantile(QUANTILE)
        out.append(d[d.index >= day])
    return pd.concat(out)


def time_under_load(h: pd.DataFrame) -> tuple[pd.Series, float]:
    """Share of time under load, and the level set in week four."""
    d = h["DV_eletric"].rolling(f"{SMOOTH_HOURS}h").median()
    start = h.index[0].normalize()
    week = (h.index >= start + pd.Timedelta(days=FIT_DAYS)) & (h.index < start + pd.Timedelta(days=SET_DAYS))
    return d, float(d[week].quantile(QUANTILE))


def alarms(over: pd.Series) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Join alarm hours less than 24 hours apart into single alarms."""
    out = []
    for t in over.index[over]:
        if out and t - out[-1][1] < JOIN:
            out[-1] = (out[-1][0], t)
        else:
            out.append((t, t))
    return out


def judge(found, failures, first, last) -> dict:
    rows, useful = [], set()
    for start, end in failures:
        before = [i for i, (a, b) in enumerate(found) if a < start and b >= start - LOOKBACK]
        during = [i for i, (a, b) in enumerate(found) if a <= end and b >= start.floor("h")]
        useful |= {*before, *during}
        lead = (start - max(found[before[0]][0], start - LOOKBACK)).total_seconds() / 3600 if before else 0
        rows.append({"start": str(start), "warned_before": bool(before), "alarm_during": bool(during),
                     "hours_of_warning": round(lead, 1)})  # fmt: skip
    false = [found[i] for i in range(len(found)) if i not in useful]
    months = (last - first).total_seconds() / 86400 / 30.4
    return {
        "failures": rows,
        "false_alarms": len(false),
        "false_alarms_per_month": round(len(false) / months, 1),
        "false_alarm_hours": int(sum((b - a).total_seconds() / 3600 + 1 for a, b in false)),
        "alarms": [[str(a), str(b)] for a, b in found],
    }


def by_chance(over: pd.Series, failures, n: int = 1000) -> np.ndarray:
    """Failures warned of when the same alarm pattern is shifted to random times, n times."""
    rng, caught = np.random.default_rng(0), []
    for shift in rng.integers(0, len(over), n):
        moved = pd.Series(np.roll(over.to_numpy(), shift), over.index)
        on = moved.index[moved]
        caught.append(sum(((on >= a - LOOKBACK) & (on < a)).any() for a, _ in failures))
    return np.array(caught)


def report(over: pd.Series, failures) -> dict:
    found = judge(alarms(over), failures, over.index[0], over.index[-1])
    warned = sum(f["warned_before"] for f in found["failures"])
    luck = by_chance(over, failures)
    return {
        "hours_watched": len(over),
        "share_of_hours_in_alarm": round(float(over.mean()), 3),
        "warned": warned,
        "warned_by_chance": round(float(luck.mean()), 1),
        "chance_of_doing_as_well": round(float((luck >= warned).mean()), 2),
        **found,
    }


def run(csv: str | Path, results: Path = Path("results")) -> dict:
    cache = Path("data/interim/metropt_hourly.pkl")
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        hourly(csv).to_pickle(cache)
    h = pd.read_pickle(cache)
    watch = h.index[h.index >= h.index[0].normalize() + pd.Timedelta(days=SET_DAYS)]
    failures = [(pd.Timestamp(a), pd.Timestamp(b)) for a, b in FAILURES]
    d, level = distance(h)
    load, load_level = time_under_load(h)
    moving = moving_distance(h)
    out = {
        "fixed_baseline": {"alarm_level": round(level, 2), **report(d[watch] > level, failures)},
        "moving_baseline": {"alarm_level": 1.0, **report(moving > 1, failures)},
        "time_under_load": {
            "alarm_level": round(load_level, 3),
            **report(load[watch] > load_level, failures),
        },
    }
    results.mkdir(exist_ok=True)
    (results / "compressor.json").write_text(json.dumps(out, indent=2) + "\n")
    pd.DataFrame({"fixed": d / level, "moving": moving, "load": load / load_level}).to_pickle(
        "data/interim/metropt_distance.pkl"
    )
    return out
