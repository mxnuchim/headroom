from pathlib import Path

import numpy as np
import pytest

from headroom.data import COLUMNS, DataError, cap_rul, load_test, load_train

RAW = Path(__file__).parents[1] / "data/raw"


def test_load_train_has_expected_columns_and_labels(raw_dir):
    df = load_train(raw_dir, "FD001")
    assert list(df.columns) == [*COLUMNS, "rul"]
    assert df["unit"].nunique() == 6


def test_missing_file_says_where_to_get_it(tmp_path):
    with pytest.raises(DataError, match="data.nasa.gov"):
        load_train(tmp_path, "FD001")


def test_wrong_column_count_is_rejected(raw_dir):
    (raw_dir / "train_FD001.txt").write_text("1 1 0.0 0.0 100\n")
    with pytest.raises(DataError, match="expected 26 columns, found 5"):
        load_train(raw_dir, "FD001")


@pytest.mark.parametrize("bad", ["abc", "nan"])
def test_bad_value_is_rejected(raw_dir, bad):
    path = raw_dir / "train_FD001.txt"
    lines = path.read_text().splitlines()
    lines[3] = " ".join([*lines[3].split()[:-1], bad])
    path.write_text("\n".join(lines))
    with pytest.raises(DataError):
        load_train(raw_dir, "FD001")


def test_gap_in_cycles_is_rejected(raw_dir):
    path = raw_dir / "train_FD001.txt"
    lines = path.read_text().splitlines()
    path.write_text("\n".join(lines[:5] + lines[6:]))
    with pytest.raises(DataError, match="no gaps"):
        load_train(raw_dir, "FD001")


def test_truth_must_match_number_of_units(raw_dir):
    assert len(load_test(raw_dir, "FD001")[1]) == 4
    (raw_dir / "RUL_FD001.txt").write_text("15\n")
    with pytest.raises(DataError, match="1 answers for 4 units"):
        load_test(raw_dir, "FD001")


def test_rul_counts_down_to_zero_at_failure(engines):
    for _, unit in engines.groupby("unit"):
        assert unit["rul"].iloc[-1] == 0
        assert (np.diff(unit["rul"]) == -1).all()


def test_cap_is_configurable():
    assert cap_rul([10, 200], 125).tolist() == [10, 125]
    assert cap_rul([10, 200], 50).tolist() == [10, 50]
    assert cap_rul([10, 200], None).tolist() == [10, 200]


@pytest.mark.skipif(not (RAW / "train_FD001.txt").exists(), reason="NASA data not downloaded")
@pytest.mark.parametrize("subset,train,test", [("FD001", 100, 100), ("FD002", 260, 259)])
def test_real_unit_counts(subset, train, test):
    assert load_train(RAW, subset)["unit"].nunique() == train
    assert load_test(RAW, subset)[0]["unit"].nunique() == test
