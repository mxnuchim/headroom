"""Save the chosen model for the service, and answer questions about one unit or a fleet."""

import json
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from headroom import CAP, WINDOW, policy
from headroom.data import SENSORS, SETTINGS

ARTIFACTS = Path(__file__).parents[2] / "artifacts"
PINNED = ("scikit-learn", "numpy", "joblib")

# Names from the sensor table in Saxena et al. (2008), in plain words: (name, unit).
SENSOR_NAMES = {
    "s1": ("Fan inlet temperature", "°R"),
    "s2": ("Low-pressure compressor outlet temperature", "°R"),
    "s3": ("High-pressure compressor outlet temperature", "°R"),
    "s4": ("Turbine outlet temperature", "°R"),
    "s5": ("Fan inlet pressure", "psia"),
    "s6": ("Bypass duct pressure", "psia"),
    "s7": ("High-pressure compressor outlet pressure", "psia"),
    "s8": ("Fan speed", "rpm"),
    "s9": ("Core shaft speed", "rpm"),
    "s10": ("Engine pressure ratio", ""),
    "s11": ("Compressor outlet static pressure", "psia"),
    "s12": ("Fuel flow relative to pressure", "pps/psi"),
    "s13": ("Corrected fan speed", "rpm"),
    "s14": ("Corrected core speed", "rpm"),
    "s15": ("Bypass ratio", ""),
    "s16": ("Burner fuel-air ratio", ""),
    "s17": ("Bleed air heat content", ""),
    "s18": ("Requested fan speed", "rpm"),
    "s19": ("Requested corrected fan speed", "rpm"),
    "s20": ("High-pressure turbine cooling flow", "lbm/s"),
    "s21": ("Low-pressure turbine cooling flow", "lbm/s"),
}


class ArtifactError(RuntimeError):
    """The saved model is missing or was made with different library versions."""


class Service:
    def __init__(self, folder: Path = ARTIFACTS):
        path = Path(folder) / "model.joblib"
        meta_path = Path(folder) / "model.json"
        if not path.exists() or not meta_path.exists():
            raise ArtifactError(f"No saved model in {folder}. Run: headroom export")
        self.meta = json.loads(meta_path.read_text())
        wrong = {p: v for p, v in self.meta["versions"].items() if version(p) != v}
        if wrong:  # checked before loading, because loading is what fails
            raise ArtifactError(f"The model was saved with {wrong}; install those versions.")
        saved = joblib.load(path)
        self.model, self.ranges, self.healthy = saved["model"], saved["ranges"], saved["healthy"]
        self.sensors = self.model.scaler_.sensors_

    def assess(self, history: pd.DataFrame) -> dict:
        """Estimate, likely range and the readings behind it, for one unit's recent history."""
        h = history.sort_values("cycle").tail(WINDOW).reset_index(drop=True)
        z = self.model.scaler_.transform(h)
        cycle = h["cycle"].to_numpy(float)
        estimate = self._from_scaled(z[None], cycle)[0]
        low, high = (float(v) for v in self.ranges.predict(estimate))
        # Swap one sensor at a time for healthy readings and see how the estimate moves.
        swapped = np.repeat(z[None], len(self.sensors), 0)
        for j in range(len(self.sensors)):
            swapped[j, :, j] = self.healthy[j]
        effect = self._from_scaled(swapped, cycle) - estimate
        order = np.argsort(-np.abs(effect))[:3]
        scaler = self.model.scaler_
        last = z[-1]
        margin = 0.1 * (scaler.high_ - scaler.low_)
        outside = (last < scaler.low_ - margin) | (last > scaler.high_ + margin)
        warnings = []
        if len(h) < WINDOW:
            warnings.append(f"Only {len(h)} cycles of readings; {WINDOW} give a steadier estimate.")
        if outside.any():
            names = ", ".join(SENSOR_NAMES[s][0] for s, o in zip(self.sensors, outside, strict=True) if o)
            warnings.append(f"Outside the range this tool has seen before: {names}. Do not rely on it.")
        return {
            "rul": round(float(estimate), 1),
            "low": round(low, 1),
            "high": round(high, 1),
            "at_limit": bool(high >= CAP - 0.05),
            "action": action(low),
            "contributors": [
                {"sensor": self.sensors[j], "name": SENSOR_NAMES[self.sensors[j]][0],
                 "effect_cycles": round(-float(effect[j]), 1)}
                for j in order if abs(effect[j]) >= 0.05
            ],
            "warnings": warnings,
        }  # fmt: skip

    def _from_scaled(self, z: np.ndarray, cycle: np.ndarray) -> np.ndarray:
        """Estimate at the last cycle for a stack of already-scaled histories."""
        from headroom.features import rolling

        rows = [np.hstack([h[-1], *(a[-1] for a in rolling(h, self.model.window))]) for h in z]
        x = np.array(rows)
        if self.model.use_age:
            x = np.column_stack([x, np.full(len(x), cycle[-1])])
        return np.clip(self.model.regressor.predict(x), 0, self.model.cap)

    def history(self, df: pd.DataFrame) -> dict:
        """Estimate and range at every cycle so far, for the trend chart."""
        estimate = self.model.predict(df)
        low, high = self.ranges.predict(estimate)
        r = lambda a: np.round(a, 1).tolist()
        return {"cycle": df["cycle"].tolist(), "estimate": r(estimate), "low": r(low), "high": r(high)}


def action(low: float) -> str:
    """Compare the low end of the range with the notice a shutdown job needs."""
    need = policy.LEAD + policy.WINDOW_EVERY
    if low <= need:
        return "book"
    return "plan" if low <= need + 2 * policy.WINDOW_EVERY else "run"


def export() -> None:
    """Fit the winning FD001 model on every training unit and save it with a demo fleet."""
    from headroom import experiments as ex
    from headroom.data import load_test, load_train

    family = ex.winner()
    if family in ("lstm", "mean_life"):
        raise SystemExit(f"The service cannot serve '{family}' yet.")
    params = ex.tuned(family)["best"]
    train = load_train(ex.RAW, "FD001")
    model = ex.make(family, **params).fit(train)
    healthy = model.scaler_.transform(train)[(train["cycle"] <= 20).to_numpy()].mean(0)
    ARTIFACTS.mkdir(exist_ok=True)
    joblib.dump({"model": model, "ranges": ex.calibrate("FD001", family, params),
                 "healthy": healthy}, ARTIFACTS / "model.joblib", compress=3)  # fmt: skip
    meta = {"model": ex.NAMES[family], "params": params, "trained_on": "NASA C-MAPSS FD001",
            "versions": {p: version(p) for p in PINNED}}  # fmt: skip
    (ARTIFACTS / "model.json").write_text(json.dumps(meta, indent=2) + "\n")
    test, _ = load_test(ex.RAW, "FD001")
    keep = ["unit", "cycle", *SETTINGS, *SENSORS]
    test[keep].to_csv(ARTIFACTS / "demo_fleet.csv.gz", index=False,
                      compression={"method": "gzip", "mtime": 0})  # fmt: skip
    write_briefing()


def write_briefing() -> None:
    """Save the slower facts the interface shows, from the model and results already on disk."""
    from headroom import briefing

    fleet = pd.read_csv(ARTIFACTS / "demo_fleet.csv.gz")
    briefing.write(Service(ARTIFACTS), fleet, action, ARTIFACTS)
