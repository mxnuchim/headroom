"""Error measures. d = predicted - true, so d > 0 is late: the unit fails before we expect."""

import numpy as np

EARLY, LATE = 13.0, 10.0


def rmse(pred, true) -> float:
    return float(np.sqrt(np.mean((np.asarray(pred, float) - np.asarray(true, float)) ** 2)))


def unit_scores(pred, true) -> np.ndarray:
    d = np.asarray(pred, float) - np.asarray(true, float)
    return np.expm1(np.where(d < 0, -d / EARLY, d / LATE))


def cmapss_score(pred, true) -> float:
    """The PHM08 score: a sum over units, lower is better, late costs more than early."""
    return float(unit_scores(pred, true).sum())


def summary(pred, true, cap: float) -> dict:
    """All measures against capped truth, and against the full truth for comparison."""
    pred, true = np.asarray(pred, float), np.asarray(true, float)
    capped = np.minimum(true, cap)
    p = np.minimum(pred, cap)
    s = unit_scores(p, capped)
    return {
        "n": len(true),
        "rmse": rmse(p, capped),
        "score": float(s.sum()),
        "score_per_check": float(s.mean()),
        "score_median": float(np.median(s)),
        "late_share": float((p > capped).mean()),
        "bias": float((p - capped).mean()),
        "rmse_uncapped": rmse(pred, true),
        "score_uncapped": cmapss_score(pred, true),
    }


def bootstrap(stat, units, n: int = 2000, seed: int = 0) -> tuple[float, float]:
    """95% range for `stat(row_indices)`, resampling whole units."""
    units = np.asarray(units)
    groups = [np.flatnonzero(units == u) for u in np.unique(units)]
    rng = np.random.default_rng(seed)
    draws = [
        stat(np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])) for _ in range(n)
    ]
    return tuple(float(v) for v in np.percentile(draws, [2.5, 97.5]))
