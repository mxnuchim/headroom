"""Every model takes histories in and gives RUL out, so they can be compared like for like."""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from headroom import CAP, SEED, WINDOW
from headroom.data import cap_rul
from headroom.features import SensorScaler, build_features


class MeanLife:
    """Average life of the training units, minus this unit's age. Ignores every sensor."""

    def fit(self, df: pd.DataFrame) -> "MeanLife":
        self.mean_life_ = float(df.groupby("unit")["cycle"].max().mean())
        return self

    def predict(self, df: pd.DataFrame, rows=None) -> np.ndarray:
        rows = slice(None) if rows is None else rows
        return np.maximum(self.mean_life_ - df["cycle"].to_numpy(float)[rows], 0)


class FeatureModel:
    """Scale sensors, build backward-looking features, then fit a scikit-learn regressor."""

    def __init__(self, regressor, conditions=1, cap=CAP, window=WINDOW, use_age=True):
        self.regressor, self.conditions, self.cap = regressor, conditions, cap
        self.window, self.use_age = window, use_age

    def features(self, df: pd.DataFrame) -> np.ndarray:
        z = self.scaler_.transform(df)
        unit, cycle = df["unit"].to_numpy(), df["cycle"].to_numpy()
        return build_features(z, unit, cycle, self.window, self.use_age)

    def fit(self, df: pd.DataFrame) -> "FeatureModel":
        self.scaler_ = SensorScaler(self.conditions).fit(df)
        self.regressor.fit(self.features(df), cap_rul(df["rul"], self.cap))
        return self

    def predict(self, df: pd.DataFrame, rows=None) -> np.ndarray:
        rows = slice(None) if rows is None else rows
        return np.clip(self.regressor.predict(self.features(df)[rows]), 0, self.cap)


def ridge(alpha=100.0, **kw) -> FeatureModel:
    return FeatureModel(make_pipeline(StandardScaler(), Ridge(alpha)), **kw)


def boosting(leaves=15, min_leaf=100, rate=0.05, trees=200, **kw) -> FeatureModel:
    reg = HistGradientBoostingRegressor(
        max_leaf_nodes=leaves, min_samples_leaf=min_leaf, learning_rate=rate, max_iter=trees,
        l2_regularization=1.0, max_features=0.5, early_stopping=False, random_state=SEED,
    )  # fmt: skip
    return FeatureModel(reg, **kw)
