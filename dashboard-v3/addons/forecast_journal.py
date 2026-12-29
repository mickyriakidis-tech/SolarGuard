"""
ADDITION 6: forecast journal
Data file: solarguard_data/addons/forecast_journal.csv (open it in Excel)

Every live forecast is written down before its outcome is known. When the real
Dst value arrives, the forecast is scored. Nothing is edited afterwards.
It only collects while SolarGuard is running.
Run it alone:  python addons/forecast_journal.py
"""
import csv
import math
import time
from datetime import datetime, timezone

TITLE = "Forecast journal"
REFRESH = 10
VERSION = 1
MODELS = ("Persistence", "Ridge", "Physics", "CNN", "Hybrid")
FIELDS = ["issued", "base", "target", *MODELS, "half", "trained_on", "observed", "observed_saved"]


def path(sg):
    return sg.ADDONS.data_dir / "forecast_journal.csv"


def read(sg):
    if not path(sg).exists():
        return []
    with open(path(sg), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(sg, rows):
    sg.ADDONS.data_dir.mkdir(parents=True, exist_ok=True)
    temp = path(sg).with_suffix(".tmp")
    with open(temp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    temp.replace(path(sg))


def update(sg, rows, forecast, hourly, now, real):
    """Add a new forecast if its target is still in the future, and score old ones."""
    changed = False
    if forecast and forecast.get("ready"):
        target = sg.parse_time(forecast["target"])
        if target > now and all(r["base"] != forecast["base"] for r in rows):
            rows.append({"issued": now.isoformat(timespec="seconds"), "base": forecast["base"], "target": forecast["target"],
                         **{m: round(forecast["pred"][m], 1) for m in MODELS}, "half": round(forecast["half"], 1),
                         "trained_on": "NASA OMNI" if real else "synthetic", "observed": "", "observed_saved": ""})
            changed = True
    seen = {sg.parse_time(h["time"]): h.get("dst") for h in hourly}
    for r in rows:
        value = seen.get(sg.parse_time(r["target"])) if r["observed"] == "" else None
        if value is not None:
            r["observed"], r["observed_saved"] = value, now.isoformat(timespec="seconds")
            changed = True
    return changed


def summary(sg, rows):
    done = [r for r in rows if r["observed"] != ""]
    error = lambda r, m: float(r[m]) - float(r["observed"])
    last = [{"target": r["target"], "issued": r["issued"], "pred": float(r["Hybrid"]), "half": float(r["half"]),
             "obs": sg.number(r["observed"])} for r in rows[-120:]]
    out = {"total": len(rows), "scored": len(done), "rows": last, "since": rows[0]["issued"] if rows else None}
    if done:
        out["rmse"] = {m: math.sqrt(sum(error(r, m) ** 2 for r in done) / len(done)) for m in MODELS}
        out["inside"] = sum(abs(error(r, "Hybrid")) <= float(r["half"]) for r in done) / len(done)
        out["lead"] = sum((sg.parse_time(r["target"]) - sg.parse_time(r["issued"])).total_seconds() for r in done) / len(done) / 3600
    return out


def build(sg):
    while sg.TRAINER.busy:                 # the models must be ready first
        time.sleep(2)
    rows, live = read(sg), sg.FEED.get()
    hourly = live["hourly"]
    forecast = sg.TRAINER.live_forecast(hourly) if live.get("ok") else None
    if update(sg, rows, forecast, hourly, datetime.now(timezone.utc), bool(sg.TRAINER.results and sg.TRAINER.results["real"])):
        write(sg, rows)
    out = summary(sg, rows)
    out["waiting"] = None if forecast and forecast.get("ready") else (
        "The models are still getting ready." if not sg.TRAINER.results else
        "NOAA is not connected." if not live.get("ok") else (forecast or {}).get("message", "NOAA has not sent Dst values yet."))
    return out


def check(sg):
    now = datetime(2026, 1, 1, 12, 30, tzinfo=timezone.utc)
    F = {"ready": True, "base": "2026-01-01T11:00:00+00:00", "target": "2026-01-01T14:00:00+00:00", "pred": dict.fromkeys(MODELS, -40.0), "half": 8.0}
    late = {**F, "base": "2026-01-01T08:00:00+00:00", "target": "2026-01-01T11:00:00+00:00"}
    rows = []
    update(sg, rows, late, [], now, True)
    refused = not rows
    update(sg, rows, F, [], now, True)
    update(sg, rows, F, [{"time": "2026-01-01T14:00:00+00:00", "dst": -45.0}], now, True)
    s = summary(sg, rows)
    return [["The journal refuses forecasts made after the fact", refused],
            ["The journal scores a forecast once", len(rows) == 1 and s["scored"] == 1 and abs(s["rmse"]["Hybrid"] - 5) < 1e-9]]


if __name__ == "__main__":
    from _run_alone import run
    run(__file__)
