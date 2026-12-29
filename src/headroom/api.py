"""The web service: one prediction endpoint, a health check and the planner's dashboard."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi import Path as UrlPath
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, model_validator

from headroom import CAP, policy
from headroom.data import SENSORS, SETTINGS
from headroom.serving import ARTIFACTS, SENSOR_NAMES, Service

STATIC = Path(__file__).parent / "static"
MAX_BYTES, MAX_ROWS, MIN_ROWS = 1_000_000, 500, 5
Number = Annotated[float, Field(allow_inf_nan=False, ge=-1e6, le=1e6)]


class Reading(BaseModel):
    """One cycle. `sensors` uses the names s1 to s21."""

    model_config = ConfigDict(extra="forbid")
    cycle: int = Field(ge=1, le=100_000)
    sensors: dict[str, Number]


class PredictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    unit_id: str = Field(min_length=1, max_length=64)
    readings: list[Reading] = Field(min_length=MIN_ROWS, max_length=MAX_ROWS)

    @model_validator(mode="after")
    def cycles_in_order(self):
        cycles = [r.cycle for r in self.readings]
        if any(b != a + 1 for a, b in zip(cycles, cycles[1:], strict=False)):
            raise ValueError("cycles must be in order, with no gaps or repeats")
        return self


class Contributor(BaseModel):
    sensor: str
    name: str
    effect_cycles: float = Field(description="Cycles this reading adds (+) or removes (-).")


class Prediction(BaseModel):
    unit_id: str
    rul: float = Field(description="Estimated cycles left, up to 125.")
    low: float
    high: float
    at_limit: bool = Field(description="True when the range reaches 125, meaning 125 or more.")
    action: str = Field(description="book, plan or run")
    contributors: list[Contributor]
    warnings: list[str]


def load_fleet(service: Service, path: Path) -> dict[int, dict]:
    fleet = pd.read_csv(path)
    out = {}
    for unit, df in fleet.groupby("unit"):
        df = df.reset_index(drop=True)
        out[int(unit)] = {"df": df, "now": service.assess(df)}
    return out


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.service = Service(ARTIFACTS)
    app.state.fleet = load_fleet(app.state.service, ARTIFACTS / "demo_fleet.csv.gz")
    yield


app = FastAPI(title="headroom", version="0.1.0", lifespan=lifespan)


@app.middleware("http")
async def limits_and_headers(request: Request, call_next):
    if request.method == "POST":
        size = request.headers.get("content-length")
        if size is None or not size.isdigit():
            return JSONResponse({"detail": "Content-Length is required."}, 411)
        if int(size) > MAX_BYTES:
            return JSONResponse({"detail": "Request is too large (limit 1 MB)."}, 413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if not request.url.path.startswith(("/docs", "/openapi")):
        response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self'"
    return response


@app.get("/health")
def health(request: Request) -> dict:
    return {"status": "ok", "model": request.app.state.service.meta["model"],
            "units": len(request.app.state.fleet)}  # fmt: skip


@app.post("/predict")
def predict(body: PredictRequest, request: Request) -> Prediction:
    service = request.app.state.service
    for r in body.readings:
        missing = [s for s in service.sensors if s not in r.sensors]
        unknown = sorted(set(r.sensors) - set(SENSORS))
        if missing or unknown:
            problem = f"missing {missing}" if missing else f"unknown {unknown[:5]}"
            raise HTTPException(422, f"Cycle {r.cycle}: {problem}.")
    rows = [{**dict.fromkeys([*SETTINGS, *SENSORS], 0.0), **r.sensors, "cycle": r.cycle}
            for r in body.readings]  # fmt: skip
    return Prediction(unit_id=body.unit_id, **service.assess(pd.DataFrame(rows)))


@app.get("/api/fleet")
def fleet(request: Request) -> dict:
    units = [
        {"unit": u, "cycle": int(f["df"]["cycle"].iloc[-1]),
         **{k: f["now"][k] for k in ("rul", "low", "high", "at_limit", "action")}}
        for u, f in request.app.state.fleet.items()
    ]  # fmt: skip
    units.sort(key=lambda r: (r["low"], r["rul"]))
    return {"units": units, "limit": CAP, "notice": policy.LEAD, "window": policy.WINDOW_EVERY}


@app.get("/api/units/{unit}")
def unit_detail(unit: Annotated[int, UrlPath(ge=1)], request: Request) -> dict:
    service, item = request.app.state.service, request.app.state.fleet.get(unit)
    if item is None:
        raise HTTPException(404, f"There is no unit {unit}.")
    df = item["df"]
    top = [c["sensor"] for c in item["now"]["contributors"]]
    rest = [s for s in ("s11", "s4", "s12", "s7") if s not in top and s in service.sensors]
    sensors = [
        {"sensor": s, "name": SENSOR_NAMES[s][0], "unit": SENSOR_NAMES[s][1], "values": df[s].tolist()}
        for s in (top + rest)[:4]
    ]
    return {"unit": unit, "now": item["now"], "history": service.history(df), "sensors": sensors}


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
