"""The service, run against the saved model that ships in artifacts/."""

import copy
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import headroom
from headroom.serving import ARTIFACTS, ArtifactError, Service, action

if not (ARTIFACTS / "model.joblib").exists():
    pytest.skip("no saved model yet: run `headroom export`", allow_module_level=True)

from headroom.api import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def payload(client):
    df = client.app.state.fleet[1]["df"]
    sensors = client.app.state.service.sensors
    return {
        "unit_id": "K-101",
        "readings": [{"cycle": int(r["cycle"]), "sensors": {s: float(r[s]) for s in sensors}}
                     for _, r in df.iterrows()],
    }  # fmt: skip


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok" and r.json()["units"] == 100


def test_predict_returns_estimate_range_and_sensors(client, payload):
    r = client.post("/predict", json=payload).json()
    assert r["unit_id"] == "K-101"
    assert 0 <= r["low"] <= r["rul"] <= r["high"] <= 125
    assert 1 <= len(r["contributors"]) <= 3
    assert r["action"] in {"book", "plan", "run"}


def test_predict_agrees_with_the_fleet_list(client, payload):
    listed = next(u for u in client.get("/api/fleet").json()["units"] if u["unit"] == 1)
    assert client.post("/predict", json=payload).json()["rul"] == listed["rul"]


def test_estimate_matches_the_model_used_in_validation(client):
    service, df = client.app.state.service, client.app.state.fleet[24]["df"]
    assert service.assess(df)["rul"] == pytest.approx(service.model.predict(df)[-1], abs=0.05)


def broken(payload, change):
    p = copy.deepcopy(payload)
    change(p)
    return p


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p["readings"][2]["sensors"].pop("s11"),
        lambda p: p["readings"][2]["sensors"].update(s99=1.0),
        lambda p: p["readings"][2]["sensors"].update(s11="hot"),
        lambda p: p["readings"][2]["sensors"].update(s11=None),
        lambda p: p["readings"][2]["sensors"].update(s11=1e12),
        lambda p: p["readings"].pop(3),
        lambda p: p["readings"].reverse(),
        lambda p: p.update(readings=p["readings"][:4]),
        lambda p: p.update(readings=p["readings"] * 20),
        lambda p: p.update(unit_id=""),
        lambda p: p.update(extra=1),
    ],
    ids=[
        "missing sensor",
        "unknown sensor",
        "text",
        "null",
        "huge",
        "gap",
        "reversed",
        "too few",
        "too many",
        "no name",
        "extra field",
    ],
)
def test_bad_input_is_refused(client, payload, change):
    assert client.post("/predict", json=broken(payload, change)).status_code == 422


def test_nan_and_oversized_bodies_are_refused(client):
    r = client.post("/predict", content='{"unit_id":"a","readings":[{"cycle":1,"sensors":{"s2":NaN}}]}')
    assert r.status_code == 422
    assert client.post("/predict", content=b" " * 1_000_001).status_code == 413


def test_unfamiliar_and_short_histories_carry_a_warning(client, payload):
    short = broken(payload, lambda p: p.update(readings=p["readings"][:6]))
    assert "Only 6 cycles" in client.post("/predict", json=short).json()["warnings"][0]
    odd = broken(payload, lambda p: p["readings"][-1]["sensors"].update(s11=500.0))
    assert "Outside the range" in client.post("/predict", json=odd).json()["warnings"][-1]


def test_fleet_is_ranked_by_risk_and_units_open(client):
    units = client.get("/api/fleet").json()["units"]
    assert [u["low"] for u in units] == sorted(u["low"] for u in units)
    detail = client.get(f"/api/units/{units[0]['unit']}").json()
    assert detail["now"]["low"] == units[0]["low"]
    assert len(detail["sensors"]) == 4
    assert client.get("/api/units/9999").status_code == 404


def test_action_follows_the_low_end():
    assert [action(v) for v in (0, 34, 35, 62, 63)] == ["book", "book", "plan", "plan", "run"]


def test_missing_model_gives_a_clear_error(tmp_path):
    with pytest.raises(ArtifactError, match="headroom export"):
        Service(tmp_path)


def test_pages_have_no_jargon(client):
    page = client.get("/")
    assert page.status_code == 200 and "Content-Security-Policy" in page.headers
    static = Path(headroom.__file__).parent / "static"
    for file in [*static.glob("*.html"), *static.rglob("*.js")]:
        text = file.read_text().lower().replace(".rul", "").replace("rul:number", "")
        for word in ("rul", "lstm", "machine learning", "gradient", "conformal", "confidence interval",
                     "prediction interval", "feature", "algorithm"):  # fmt: skip
            assert not re.search(rf"\b{word}\b", text), (file.name, word)


def test_every_app_address_serves_the_app(client):
    for path in ("/app", "/app/", "/app/fleet", "/app/units/40"):
        r = client.get(path)
        assert r.status_code == 200 and "/static/js/app.js" in r.text, path
    assert "/static/js/landing.js" in client.get("/").text


def test_only_files_that_never_change_are_kept_for_good(client):
    assert "immutable" in client.get("/static/fonts/archivo.woff2").headers["cache-control"]
    assert "max-age=0" in client.get("/api/fleet").headers["cache-control"]
    assert "cache-control" not in client.get("/health").headers


def test_downloaded_readings_can_be_sent_back(client):
    r = client.get("/api/units/40/readings.csv")
    head, *rows = [line.split(",") for line in r.text.strip().splitlines()]
    needed = [s["sensor"] for s in client.get("/api/sensors").json()["sensors"]]
    assert head == ["cycle", *needed]
    readings = [{"cycle": int(c), "sensors": dict(zip(needed, map(float, v), strict=True))} for c, *v in rows]
    sent = client.post("/predict", json={"unit_id": "copy", "readings": readings}).json()
    assert sent["rul"] == client.get("/api/units/40").json()["now"]["rul"]
    assert client.get("/api/units/999/readings.csv").status_code == 404
