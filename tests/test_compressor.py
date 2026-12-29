import numpy as np
import pandas as pd

from predicta.compressor import ANALOGUE, DIGITAL, alarms, distance, hourly, judge


def make_csv(path, days=40, fault_from=35):
    """One reading every 2 minutes; pressure sags once the leak starts."""
    t = pd.date_range("2020-02-01", periods=days * 720, freq="2min")
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"timestamp": t})
    for c in ANALOGUE:
        df[c] = 8 + rng.normal(0, 0.2, len(t))
    for c in DIGITAL:
        df[c] = rng.integers(0, 2, len(t))
    df.loc[t >= t[0] + pd.Timedelta(days=fault_from), "TP3"] -= 1.5
    df.to_csv(path)
    return path


def test_leak_raises_the_distance_above_the_alarm_level(tmp_path):
    h = hourly_all(make_csv(tmp_path / "a.csv"))
    d, level = distance(h)
    assert (d[h.index >= "2020-03-08"] > level).all()
    healthy = d[(h.index > "2020-02-02") & (h.index < "2020-03-06")]
    assert (healthy > level).mean() < 0.1


def hourly_all(path):
    import predicta.compressor as c

    # The synthetic file has 30 readings an hour, fewer than the real file.
    out = pd.read_csv(path, parse_dates=["timestamp"])
    dense = out.loc[out.index.repeat(3)]
    dense.to_csv(path, index=False)
    return c.hourly(path)


def test_hourly_summary_matches_pandas(tmp_path):
    path = make_csv(tmp_path / "b.csv", days=2)
    h = hourly_all(path)
    raw = pd.read_csv(path, parse_dates=["timestamp"])
    first = raw[raw["timestamp"] < "2020-02-01 01:00"]
    assert np.isclose(h["TP2"].iloc[0], first["TP2"].mean(), atol=1e-5)
    assert np.isclose(h["TP2_spread"].iloc[0], first["TP2"].std(ddof=0), atol=1e-4)
    assert len(h) == 48 and hourly is not None


def test_alarms_close_together_are_joined_and_false_ones_counted():
    idx = pd.date_range("2020-03-01", periods=24 * 30, freq="h")
    over = pd.Series(False, idx)
    over.iloc[[0, 5, 300, 500]] = True
    found = alarms(over)
    assert len(found) == 3
    failure = (idx[310], idx[312])
    out = judge(found, [failure], idx[0], idx[-1])
    assert out["failures"][0] == {"start": str(idx[310]), "warned_before": True,
                                  "alarm_during": False, "hours_of_warning": 10.0}  # fmt: skip
    assert out["false_alarms"] == 2
