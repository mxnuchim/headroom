"""Split by whole unit. A unit's rows are never shared between training and validation."""

from collections.abc import Iterable, Iterator

import numpy as np
import pandas as pd

from predicta import SEED


def unit_folds(units: Iterable[int], k: int = 5, seed: int = SEED) -> Iterator[tuple[set, set]]:
    """Yield (training units, validation units) k times. Each unit is validated exactly once."""
    units = np.unique(list(units))
    if len(units) < k:
        raise ValueError(f"Need at least {k} units, got {len(units)}.")
    groups = np.array_split(np.random.default_rng(seed).permutation(units), k)
    for held_out in groups:
        val = set(held_out.tolist())
        yield set(units.tolist()) - val, val


def check_points(df: pd.DataFrame, per_unit: int = 5, first: int = 20, seed: int = SEED) -> np.ndarray:
    """Mark random moments in each unit's life at which to test a prediction.

    This imitates the official test set, where each history stops before failure.
    """
    rng = np.random.default_rng(seed)
    mask = np.zeros(len(df), bool)
    for rows in df.groupby("unit").indices.values():
        usable = rows[df["cycle"].to_numpy()[rows] >= first][:-1]
        usable = usable if len(usable) else rows[-1:]
        mask[rng.choice(usable, min(per_unit, len(usable)), replace=False)] = True
    return mask
