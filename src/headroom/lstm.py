"""A small LSTM that reads the last 30 cycles directly. Needed for training only."""

import numpy as np
import pandas as pd
import torch
from torch import nn

from headroom import CAP, SEED, WINDOW
from headroom.data import cap_rul
from headroom.features import SensorScaler


def windows(z: np.ndarray, unit: np.ndarray, rows: np.ndarray, size: int = WINDOW):
    """Last `size` readings ending at each row. Short histories are padded at the end.

    Returns the windows and the number of real readings in each, so padding is never read.
    """
    starts = np.flatnonzero(np.r_[True, unit[1:] != unit[:-1]])
    first = starts[np.searchsorted(starts, rows, side="right") - 1]
    length = np.minimum(rows - first + 1, size)
    idx = (rows - length + 1)[:, None] + np.arange(size)[None]
    real = np.arange(size)[None] < length[:, None]
    out = np.where(real[..., None], z[np.where(real, idx, 0)], 0.0)
    return torch.from_numpy(out.astype(np.float32)), torch.from_numpy(length)


class Net(nn.Module):
    def __init__(self, inputs: int, hidden: int):
        super().__init__()
        self.lstm = nn.LSTM(inputs, hidden, batch_first=True)
        self.head = nn.Sequential(nn.Dropout(0.2), nn.Linear(hidden, 16), nn.ReLU(), nn.Linear(16, 1))

    def forward(self, x, length):
        out, _ = self.lstm(x)
        return self.head(out[torch.arange(len(x)), length - 1]).squeeze(1)


class LstmModel:
    """Average of several networks that differ only in their random seed."""

    def __init__(self, hidden=32, seeds=(0, 1, 2), conditions=1, cap=CAP, window=WINDOW,
                 use_age=True, epochs=30, patience=5, rate=3e-3):  # fmt: skip
        self.hidden, self.seeds, self.conditions, self.cap = hidden, seeds, conditions, cap
        self.window, self.use_age = window, use_age
        self.epochs, self.patience, self.rate = epochs, patience, rate

    def _inputs(self, df):
        z = self.scaler_.transform(df)
        return np.column_stack([z, df["cycle"].to_numpy(float) / 200]) if self.use_age else z

    def fit(self, df: pd.DataFrame) -> "LstmModel":
        units = np.random.default_rng(SEED).permutation(df["unit"].unique())
        stop_units = units[: max(1, len(units) // 8)]  # decides when to stop, never trained on
        stop = df["unit"].isin(stop_units).to_numpy(copy=True)
        self.scaler_ = SensorScaler(self.conditions).fit(df[~stop])
        z, unit = self._inputs(df), df["unit"].to_numpy()
        y = torch.from_numpy((cap_rul(df["rul"], self.cap) / self.cap).astype(np.float32))
        train, held = (windows(z, unit, np.flatnonzero(m), self.window) for m in (~stop, stop))
        y_train, y_held = y[torch.from_numpy(~stop)], y[torch.from_numpy(stop)]
        self.nets_ = [self._fit_one(s, train, y_train, held, y_held) for s in self.seeds]
        return self

    def _fit_one(self, seed, train, y, held, y_held):
        torch.manual_seed(seed)
        net = Net(train[0].shape[2], self.hidden)
        opt = torch.optim.Adam(net.parameters(), self.rate, weight_decay=1e-5)
        best, state, waited = np.inf, None, 0
        for _ in range(self.epochs):
            net.train()
            for b in torch.randperm(len(y)).split(256):
                opt.zero_grad()
                nn.functional.mse_loss(net(train[0][b], train[1][b]), y[b]).backward()
                nn.utils.clip_grad_norm_(net.parameters(), 1.0)
                opt.step()
            loss = float(np.mean((self._run(net, held) - y_held.numpy()) ** 2))
            if loss < best - 1e-5:
                best, waited = loss, 0
                state = {k: v.clone() for k, v in net.state_dict().items()}
            elif (waited := waited + 1) >= self.patience:
                break
        net.load_state_dict(state)
        return net

    @staticmethod
    def _run(net, data):
        net.eval()
        with torch.no_grad():
            pairs = zip(data[0].split(4096), data[1].split(4096), strict=True)
            return torch.cat([net(x, n) for x, n in pairs]).numpy()

    def predict_each(self, df: pd.DataFrame, rows=None) -> np.ndarray:
        """One row of predictions per seed."""
        at = np.arange(len(df)) if rows is None else np.flatnonzero(rows)
        data = windows(self._inputs(df), df["unit"].to_numpy(), at, self.window)
        return np.stack([np.clip(self._run(n, data) * self.cap, 0, self.cap) for n in self.nets_])

    def predict(self, df: pd.DataFrame, rows=None) -> np.ndarray:
        return self.predict_each(df, rows).mean(0)
