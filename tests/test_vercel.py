"""The hosted demo starts from app.py, so it must load and leave out nothing the service reads."""

import json
from fnmatch import fnmatch
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
if not (ROOT / "artifacts/model.joblib").exists():
    pytest.skip("no saved model yet: run `headroom export`", allow_module_level=True)


def test_entry_point_serves_the_dashboard(monkeypatch):
    from fastapi.testclient import TestClient

    monkeypatch.syspath_prepend(str(ROOT))
    import app

    with TestClient(app.app) as client:
        assert client.get("/health").json()["units"] == 100
        assert "Headroom" in client.get("/").text


def test_nothing_needed_is_excluded():
    config = json.loads((ROOT / "vercel.json").read_text())["functions"]["app.py"]
    patterns = config["excludeFiles"].strip("{}").split(",")
    for needed in ("artifacts/model.joblib", "artifacts/demo_fleet.csv.gz", "src/headroom/static/index.html"):
        assert (ROOT / needed).exists()
        assert not any(fnmatch(needed, p) for p in patterns), needed
