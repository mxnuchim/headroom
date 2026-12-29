"""Normalise sensors and build features that only look backwards in time."""

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

from headroom import SEED, WINDOW
from headroom.data import SENSORS, SETTINGS


class SensorScaler:
    """Z-score each sensor, separately for each operating condition.

    With `conditions=1` this is an ordinary z-score. Everything is learned from the
    units passed to `fit`, so held-out units never influence it.
    """

    def __init__(self, conditions: int = 1):
        self.conditions = conditions

    def fit(self, df: pd.DataFrame) -> "SensorScaler":
        s = df[SETTINGS].to_numpy(float)
        self.set_mean_, self.set_std_ = s.mean(0), np.where(s.std(0) > 1e-9, s.std(0), 1.0)
        if self.conditions > 1:
            self.km_ = KMeans(self.conditions, n_init=10, random_state=SEED).fit(self._z(df))
        x, label = df[SENSORS].to_numpy(float), self.condition(df)
        stats = [(x[label == k].mean(0), x[label == k].std(0)) for k in range(self.conditions)]
        self.mean_, std = np.array([m for m, _ in stats]), np.array([v for _, v in stats])
        # A sensor is dropped only if it never varies within any condition.
        varies = std > 1e-6 * np.maximum(1.0, np.abs(self.mean_))
        keep = varies.any(0)
        self.sensors_ = [n for n, k in zip(SENSORS, keep, strict=True) if k]
        self.keep_, self.std_ = keep, np.where(varies, std, np.inf)
        z = self._scale(x, label)
        self.low_, self.high_ = z.min(0), z.max(0)
        return self

    def _z(self, df):
        return (df[SETTINGS].to_numpy(float) - self.set_mean_) / self.set_std_

    def _scale(self, x, label):
        return ((x - self.mean_[label]) / self.std_[label])[:, self.keep_]

    def condition(self, df: pd.DataFrame) -> np.ndarray:
        if self.conditions == 1:
            return np.zeros(len(df), int)
        return self.km_.predict(self._z(df))

    def transform(self, df: pd.DataFrame) -> np.ndarray:
        return self._scale(df[SENSORS].to_numpy(float), self.condition(df))


def _trailing_sum(a: np.ndarray, window: int) -> np.ndarray:
    c = np.vstack([np.zeros((1, a.shape[1])), np.cumsum(a, 0)])
    end = np.arange(1, len(a) + 1)
    return c[end] - c[np.maximum(end - window, 0)]


def rolling(z: np.ndarray, window: int = WINDOW) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Mean, standard deviation and slope per cycle over the last `window` rows of one unit.

    Early rows use whatever history exists, so a one-row history gives zero spread and slope.
    """
    n = len(z)
    t = np.arange(n, dtype=float)[:, None]
    m = np.minimum(np.arange(1, n + 1), window)[:, None].astype(float)
    sx, sxx = _trailing_sum(z, window), _trailing_sum(z * z, window)
    st, stt, stx = (
        _trailing_sum(t, window),
        _trailing_sum(t * t, window),
        _trailing_sum(t * z, window),
    )
    mean = sx / m
    std = np.sqrt(np.maximum(sxx / m - mean**2, 0))
    var_t = stt - st**2 / m
    slope = np.divide(stx - st * sx / m, var_t, out=np.zeros_like(sx), where=var_t > 1e-9)
    # Running totals leave rounding noise that depends on history length. Without this, a flat
    # sensor can fall on either side of a tree split and the service disagrees with validation.
    return tuple(np.round(a, 6) + 0.0 for a in (mean, std, slope))


def build_features(
    z: np.ndarray, unit: np.ndarray, cycle: np.ndarray, window: int = WINDOW, use_age: bool = True
) -> np.ndarray:
    """One row per input row: latest value, mean, spread and slope per sensor, plus age.

    Rows must be sorted by unit, then cycle.
    """
    starts = np.flatnonzero(np.r_[True, unit[1:] != unit[:-1]])
    parts = [np.hstack([u, *rolling(u, window)]) for u in np.split(z, starts[1:])]
    x = np.vstack(parts)
    return np.column_stack([x, cycle]) if use_age else x
