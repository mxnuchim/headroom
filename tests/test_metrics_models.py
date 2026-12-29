import numpy as np
import pytest

from headroom import policy
from headroom.intervals import Ranges
from headroom.metrics import cmapss_score, rmse, summary, unit_scores
from headroom.models import MeanLife, boosting, ridge
from headroom.split import unit_folds


def test_score_matches_hand_calculation():
    assert unit_scores([60, 40, 50], [50, 50, 50]).round(3).tolist() == [1.718, 1.158, 0.0]
    assert cmapss_score([60, 40], [50, 50]) == pytest.approx(2.876, abs=1e-3)


@pytest.mark.parametrize("d", [1, 10, 40])
def test_late_costs_more_than_equally_early(d):
    assert cmapss_score([50 + d], [50]) > cmapss_score([50 - d], [50])


def test_rmse_and_cap():
    assert rmse([1, 5], [1, 1]) == pytest.approx(np.sqrt(8))
    s = summary([125], [200], 125)
    assert s["rmse"] == 0 and s["rmse_uncapped"] == 75


def test_mean_life_never_goes_negative(engines):
    pred = MeanLife().fit(engines).predict(engines)
    assert pred.min() >= 0
    assert pred[0] == pytest.approx(engines.groupby("unit")["cycle"].max().mean() - 1)


@pytest.mark.parametrize("make", [ridge, lambda: boosting(trees=40, min_leaf=20)])
def test_sensor_models_beat_mean_life_on_unseen_units(engines, make):
    train, val = next(unit_folds(engines["unit"]))
    tr, va = engines[engines["unit"].isin(train)], engines[engines["unit"].isin(val)]
    pred = make().fit(tr).predict(va)
    assert pred.min() >= 0 and pred.max() <= 125
    assert rmse(pred, va["rul"]) < rmse(MeanLife().fit(tr).predict(va), va["rul"])


def test_a_two_cycle_history_still_gets_a_prediction(engines):
    assert np.isfinite(ridge().fit(engines).predict(engines.head(2))).all()


def test_lstm_ignores_padding_and_handles_short_histories(engines):
    torch = pytest.importorskip("torch")
    from headroom.lstm import LstmModel, windows

    z, unit = np.arange(1, 9, dtype=float)[:, None], np.array([1, 1, 1, 1, 1, 2, 2, 2])
    x, n = windows(z, unit, np.array([4, 5, 7]), size=4)
    assert x[..., 0].tolist() == [[2, 3, 4, 5], [6, 0, 0, 0], [6, 7, 8, 0]]
    assert n.tolist() == [4, 1, 3]
    model = LstmModel(hidden=4, seeds=(0,), epochs=1).fit(engines)
    assert np.isfinite(model.predict(engines.head(2))).all()
    net = model.nets_[0].eval()
    a = torch.zeros(1, 30, net.lstm.input_size)
    b = a.clone()
    b[:, 5:] = 99
    assert torch.equal(net(a, torch.tensor([5])), net(b, torch.tensor([5])))


def test_ranges_cover_new_units_about_as_often_as_promised():
    rng = np.random.default_rng(0)

    def sample(n_units):
        units = np.repeat(np.arange(n_units), 5)
        true = rng.uniform(0, 125, len(units))
        noise = rng.normal(0, 8, n_units)[units] + rng.normal(0, 8, len(units))
        return np.clip(true + noise, 0, 125), true, units

    r = Ranges(0.9).fit(*sample(300))
    pred, true, _ = sample(2000)
    low, high = r.predict(pred)
    assert (low <= pred).all() and (pred <= high).all()
    assert 0.87 < ((true >= low) & (true <= high)).mean() < 0.95


def test_job_waits_for_notice_and_the_next_window():
    assert policy.job_cycle(1, lead=20, every=14) == 28
    assert policy.job_cycle(8, lead=20, every=14) == 28
    assert policy.outcome(8, life=100) == (28, False)
    assert policy.outcome(90, life=100) == (100, True)
    assert policy.outcome(None, life=100) == (100, True)


@pytest.mark.parametrize("ratio", [3, 5, 10, 20])
def test_perfect_foresight_is_cheapest(ratio):
    lives = np.random.default_rng(0).integers(128, 362, 100)
    best = policy.cost_rate([policy.perfect(n) for n in lives], ratio)
    age = policy.best_fixed_age(lives, ratio)
    assert best <= policy.cost_rate([policy.fixed_age(age, n) for n in lives], ratio)
    assert best <= policy.cost_rate([(n, True) for n in lives], ratio)
