import numpy as np
import pytest

from conftest import make_engines
from headroom.features import SensorScaler, build_features, rolling
from headroom.split import check_points, unit_folds


def test_no_unit_is_in_both_sets_and_all_are_validated_once():
    units, seen = range(1, 101), []
    for train, val in unit_folds(units):
        assert not train & val
        assert train | val == set(units)
        seen += sorted(val)
    assert sorted(seen) == list(units)


def test_no_row_of_a_unit_crosses_the_split(engines):
    for train, val in unit_folds(engines["unit"]):
        tr, va = engines[engines["unit"].isin(train)], engines[engines["unit"].isin(val)]
        assert not set(tr["unit"]) & set(va["unit"])
        assert len(tr) + len(va) == len(engines)


def test_split_is_repeatable_and_needs_enough_units():
    assert list(unit_folds(range(20))) == list(unit_folds(range(20)))
    with pytest.raises(ValueError):
        list(unit_folds([1, 2]))


def test_check_points_are_before_failure(engines):
    m = check_points(engines)
    assert (engines["rul"][m] > 0).all()
    assert (engines["cycle"][m] >= 20).all()
    assert (engines[m].groupby("unit").size() == 5).all()


def test_rolling_matches_numpy_including_short_histories():
    z = np.random.default_rng(0).normal(size=(50, 2))
    mean, std, slope = rolling(z, 30)
    for i in (0, 1, 7, 29, 30, 49):
        w = z[max(0, i - 29) : i + 1]
        assert np.allclose(mean[i], w.mean(0), atol=1e-6) and np.allclose(std[i], w.std(0), atol=1e-6)
        expected = np.polyfit(np.arange(len(w)), w, 1)[0] if len(w) > 1 else 0
        assert np.allclose(slope[i], expected, atol=1e-6)


def test_changing_the_future_does_not_change_past_features(engines):
    unit, cycle = engines["unit"].to_numpy(), engines["cycle"].to_numpy()
    z = SensorScaler().fit(engines).transform(engines)
    before = build_features(z, unit, cycle)
    changed = z.copy()
    changed[40:] += 1000
    assert np.array_equal(before[:40], build_features(changed, unit, cycle)[:40])


def test_features_do_not_leak_between_units(engines):
    unit, cycle = engines["unit"].to_numpy(), engines["cycle"].to_numpy()
    z = SensorScaler().fit(engines).transform(engines)
    second = unit == 2
    alone = build_features(z[second], unit[second], cycle[second])
    assert np.allclose(build_features(z, unit, cycle)[second], alone)


def test_scaler_drops_constant_sensors_and_uses_training_units_only(engines):
    train = engines[engines["unit"] <= 10]
    scaler = SensorScaler().fit(train)
    assert not {"s1", "s5", "s10", "s16", "s18", "s19"} & set(scaler.sensors_)
    z = scaler.transform(train)
    assert np.allclose(z.mean(0), 0, atol=1e-9) and np.allclose(z.std(0), 1)


def test_scaling_per_condition_removes_the_operating_effect():
    df = make_engines(conditions=6)
    early = df["cycle"] < 30
    plain = SensorScaler(1).fit(df).transform(df)[early]
    fixed = SensorScaler(6).fit(df)
    group = fixed.condition(df)[early]
    corrected = fixed.transform(df)[early]
    spread = lambda z: np.std([z[group == k].mean() for k in range(6)])
    assert spread(corrected) < 0.1 * spread(plain)


def test_features_depend_only_on_the_window_not_on_older_history():
    z = np.round(np.random.default_rng(0).normal(size=(300, 3)), 2)
    z[100:, 0] = 0.37  # a sensor that goes flat
    for whole, recent in zip(rolling(z, 30), rolling(z[-30:], 30), strict=True):
        assert np.array_equal(whole[-1], recent[-1])
