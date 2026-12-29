"""Synthetic engines in the C-MAPSS layout, so no NASA download is needed."""

import numpy as np
import pandas as pd
import pytest

from headroom.data import COLUMNS, add_rul

CONDITIONS = np.array([[0, 0.0, 100], [10, 0.25, 100], [20, 0.7, 100],
                       [25, 0.62, 60], [35, 0.84, 100], [42, 0.84, 100]])  # fmt: skip


def make_engines(n_units=20, conditions=1, seed=0, low=60, high=140) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    parts = []
    for unit in range(1, n_units + 1):
        life = int(rng.integers(low, high))
        cycle = np.arange(1, life + 1)
        cond = rng.integers(0, conditions, life)
        wear = np.exp(-(life - cycle) / 25)
        sensors = np.full((life, 21), 100.0)
        for j in range(21):
            if j not in (0, 4, 9, 15, 17, 18):  # constant sensors, as in FD001
                sign = 1 if j % 2 else -1
                sensors[:, j] += 40 * cond + sign * 3 * wear + rng.normal(0, 0.3, life)
        settings = CONDITIONS[cond] + rng.normal(0, 1e-3, (life, 3)) * [1, 1, 0]
        parts.append(np.column_stack([np.full(life, unit), cycle, settings, sensors]))
    df = pd.DataFrame(np.vstack(parts), columns=COLUMNS)
    return df.astype({"unit": int, "cycle": int})


@pytest.fixture(scope="session")
def engines():
    return add_rul(make_engines())


@pytest.fixture
def raw_dir(tmp_path):
    """Files on disk exactly as NASA ships them: spaces, no header."""
    train, full = make_engines(6), make_engines(4, seed=1)
    ends = full.groupby("unit")["cycle"].transform("max")
    test = full[full["cycle"] <= ends - 15]
    train.to_csv(tmp_path / "train_FD001.txt", sep=" ", header=False, index=False)
    test.to_csv(tmp_path / "test_FD001.txt", sep=" ", header=False, index=False)
    (tmp_path / "RUL_FD001.txt").write_text("15\n" * 4)
    return tmp_path
