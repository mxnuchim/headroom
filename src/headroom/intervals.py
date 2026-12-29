"""Likely ranges, taken from the errors made on units the model had never seen."""

import numpy as np

from headroom import CAP


class Ranges:
    """Conformal ranges, with separate error sizes for low, middle and high estimates.

    Checks on one unit are related, so each unit carries equal weight and the
    small-sample correction counts units, not checks.
    """

    def __init__(self, level: float = 0.9, cap: float = CAP, edges=(40, 80)):
        self.level, self.cap, self.edges = level, cap, tuple(edges)

    def fit(self, pred, true, units) -> "Ranges":
        pred, units = np.asarray(pred, float), np.asarray(units)
        err = np.minimum(np.asarray(true, float), self.cap) - pred
        band, tail = np.digitize(pred, self.edges), (1 - self.level) / 2
        self.offsets_ = []
        for b in range(len(self.edges) + 1):
            m = band == b
            if len(np.unique(units[m])) < 10:  # too few to stand alone: use every check
                m = np.ones(len(pred), bool)
            _, idx, count = np.unique(units[m], return_inverse=True, return_counts=True)
            n, w = len(count), 1 / count[idx]
            p = min((1 - tail) * (n + 1) / n, 1.0)
            self.offsets_.append((-_quantile(-err[m], w, p), _quantile(err[m], w, p)))
        return self

    def predict(self, pred) -> tuple[np.ndarray, np.ndarray]:
        pred = np.asarray(pred, float)
        off = np.array(self.offsets_)[np.digitize(pred, self.edges)]
        low = np.clip(pred + np.minimum(off[..., 0], 0), 0, self.cap)
        high = np.clip(pred + np.maximum(off[..., 1], 0), 0, self.cap)
        return low, high


def _quantile(x, w, p):
    order = np.argsort(x)
    c = np.cumsum(w[order]) / w.sum()
    return float(x[order][min(np.searchsorted(c, p - 1e-12), len(x) - 1)])
