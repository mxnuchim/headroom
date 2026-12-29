"""Load the C-MAPSS text files and label remaining useful life."""

from pathlib import Path

import numpy as np
import pandas as pd

from headroom import CAP

SETTINGS = ["setting1", "setting2", "setting3"]
SENSORS = [f"s{i}" for i in range(1, 22)]
COLUMNS = ["unit", "cycle", *SETTINGS, *SENSORS]
SOURCE = "https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data"


class DataError(ValueError):
    """The input files are missing or not in the expected layout."""


def read_table(path: Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise DataError(f"{path} not found. Download CMAPSSData.zip from {SOURCE}; see data/README.md.")
    df = pd.read_csv(path, sep=r"\s+", header=None)
    if df.shape[1] != len(COLUMNS):
        raise DataError(f"{path.name}: expected {len(COLUMNS)} columns, found {df.shape[1]}.")
    df.columns = COLUMNS
    return check_table(df, path.name)


def check_table(df: pd.DataFrame, name: str = "table") -> pd.DataFrame:
    """Every value numeric; cycles run 1, 2, 3... within each unit."""
    try:
        values = df[COLUMNS].to_numpy(dtype=float)
    except (TypeError, ValueError) as err:
        raise DataError(f"{name}: a value is not a number ({err}).") from err
    if not np.isfinite(values).all():
        raise DataError(f"{name}: a value is missing or not finite.")
    df = df.astype({"unit": int, "cycle": int}).sort_values(["unit", "cycle"], ignore_index=True)
    if not (df["cycle"] == df.groupby("unit").cumcount() + 1).all():
        raise DataError(f"{name}: cycles must run 1, 2, 3... with no gaps in each unit.")
    return df


def load_train(raw_dir: Path, subset: str) -> pd.DataFrame:
    return add_rul(read_table(Path(raw_dir) / f"train_{subset}.txt"))


def load_test(raw_dir: Path, subset: str) -> tuple[pd.DataFrame, np.ndarray]:
    """Test histories, plus the true RUL at the last cycle of each unit (in unit order)."""
    test = read_table(Path(raw_dir) / f"test_{subset}.txt")
    path = Path(raw_dir) / f"RUL_{subset}.txt"
    if not path.exists():
        raise DataError(f"{path} not found. See data/README.md.")
    truth = np.loadtxt(path, ndmin=1)
    if len(truth) != test["unit"].nunique():
        raise DataError(f"{path.name}: {len(truth)} answers for {test['unit'].nunique()} units.")
    return test, truth


def add_rul(df: pd.DataFrame) -> pd.DataFrame:
    """True RUL for run-to-failure histories: cycles left after this one, so 0 at the last."""
    return df.assign(rul=df.groupby("unit")["cycle"].transform("max") - df["cycle"])


def cap_rul(rul, cap: float | None = CAP):
    """Limit RUL at `cap`. None means no limit."""
    return np.asarray(rul, float) if cap is None else np.minimum(np.asarray(rul, float), cap)
