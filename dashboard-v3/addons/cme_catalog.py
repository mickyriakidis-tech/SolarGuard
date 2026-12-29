"""
ADDITION 2: real CMEs from NASA DONKI, and how well arrival times are predicted
Data file: solarguard_data/addons/cme_catalog.json

Shows the CMEs of the last 30 days and checks the Drag-Based Model against the
shocks that really reached Earth in about the last year.
Run it alone:  python addons/cme_catalog.py
"""
import json
from datetime import datetime, timedelta, timezone

TITLE = "CME catalog"
REFRESH = 180
VERSION = 1
API = "https://ccmc.gsfc.nasa.gov/DONKI-API/get/{kind}?startDate={a}&endDate={b}"   # at most 60 days per request
WINDOWS, DAYS = 7, 55
START_KM = 21.5 * 695700.0        # DONKI gives the CME speed at 21.5 solar radii
WIND = 400.0                      # km/s, used for past CMEs


def fetch(sg, kind, a, b):
    """One window of events. Windows that ended long ago are kept on disk."""
    old = datetime.now(timezone.utc) - b > timedelta(days=45)
    cache = sg.ADDONS.data_dir / "donki" / f"{kind}_{a:%Y%m%d}_{b:%Y%m%d}.json"
    if old and cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    raw = sg.download(API.format(kind=kind, a=a.strftime("%Y-%m-%d"), b=b.strftime("%Y-%m-%d")), 60).strip()
    try:
        rows = json.loads(raw) if raw else []
    except ValueError:
        raise RuntimeError("NASA DONKI did not send data. Its address may have changed.") from None
    if not isinstance(rows, list):
        raise RuntimeError("NASA DONKI sent an unexpected answer")
    if old:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(rows), encoding="utf-8")
    return rows


def read_cme(sg, row):
    """The best measurement of one CME, or None if it has no speed."""
    options = [q for q in row.get("cmeAnalyses") or [] if sg.number(q.get("speed")) and q.get("time21_5")]
    if not options:
        return None
    best = next((q for q in options if q.get("isMostAccurate")), options[-1])
    start = sg.parse_time(best["time21_5"])
    if start is None:
        return None
    runs = [q for q in best.get("enlilList") or [] if q.get("estimatedShockArrivalTime")]
    nasa = sg.parse_time(runs[-1]["estimatedShockArrivalTime"]) if runs else None
    lat, lon, half = (sg.number(best.get(k)) for k in ("latitude", "longitude", "halfAngle"))
    return {"id": row.get("activityID"), "start": start, "speed": float(best["speed"]), "lat": lat, "lon": lon, "half": half,
            "nasa": nasa, "link": row.get("link"), "near": lat is not None and lon is not None and half is not None
            and (lat * lat + lon * lon) ** .5 < half}


def travel(sg, speed, wind, gamma=2e-7):
    return sg.dbm_arrival(sg.clamp(speed, 100, 4000), wind, gamma, START_KM)[0]


def score(sg, pairs):
    """Tune on the older half of the events and test on the newer half."""
    pairs.sort(key=lambda q: q["start"])
    if len(pairs) < 12:
        return {"n": len(pairs), "ready": False}
    old, new = pairs[:len(pairs) // 2], pairs[len(pairs) // 2:]
    mae = lambda f, group: sum(abs(f(q) - q["hours"]) for q in group) / len(group)
    grid = [(w, g * 1e-7) for w in range(300, 601, 25) for g in (.1, .2, .35, .5, .75, 1, 1.5, 2, 3)]
    wind, gamma = min(grid, key=lambda s: mae(lambda q: travel(sg, q["speed"], *s), old))
    average = sum(q["hours"] for q in old) / len(old)
    methods = [["Drag model, your settings", mae(lambda q: travel(sg, q["speed"], WIND), new), len(new)],
               ["Drag model, tuned", mae(lambda q: travel(sg, q["speed"], wind, gamma), new), len(new)],
               ["Always the average time", mae(lambda q: average, new), len(new)]]
    with_nasa = [q for q in new if q["nasa"] is not None]
    if len(with_nasa) >= 5:
        methods.append(["NASA WSA-ENLIL model", sum(abs(q["nasa"] - q["hours"]) for q in with_nasa) / len(with_nasa), len(with_nasa)])
    return {"n": len(pairs), "ready": True, "methods": methods, "wind": wind, "gamma": gamma, "average": average,
            "points": [{"speed": q["speed"], "hours": q["hours"], "model": travel(sg, q["speed"], wind, gamma), "id": q["id"]} for q in new]}


def build(sg):
    now = datetime.now(timezone.utc)
    epoch, today = datetime(2024, 1, 1, tzinfo=timezone.utc), now.replace(hour=0, minute=0, second=0, microsecond=0)
    last = (today - epoch).days // DAYS              # fixed windows, so finished ones can be kept
    cmes, shocks = {}, {}
    for w in range(last - WINDOWS + 1, last + 1):
        a = epoch + timedelta(days=w * DAYS)
        b = min(a + timedelta(days=DAYS - 1), today + timedelta(days=1))
        for row in fetch(sg, "CME", a, b):
            c = read_cme(sg, row)
            if c:
                cmes[c["id"]] = c
        for row in fetch(sg, "IPS", a, b):
            if str(row.get("location")).lower() == "earth":
                shocks[row.get("activityID")] = row
    pairs = []
    for row in shocks.values():
        t = sg.parse_time(row.get("eventTime"))
        linked = [cmes[q.get("activityID")] for q in row.get("linkedEvents") or [] if q.get("activityID") in cmes]
        if t and linked:
            c = max(linked, key=lambda q: q["speed"])
            hours = (t - c["start"]).total_seconds() / 3600
            if 10 < hours < 150:
                pairs.append({"id": c["id"], "start": c["start"], "speed": c["speed"], "hours": hours,
                              "nasa": (c["nasa"] - c["start"]).total_seconds() / 3600 if c["nasa"] else None})
    result = score(sg, pairs)
    live = sg.FEED.get()
    wind = sg.clamp(live["state"]["v"], 250, 900) if live.get("ok") else WIND
    gamma = result.get("gamma", sg.DBM_GAMMA)
    recent = []
    for c in sorted(cmes.values(), key=lambda q: q["start"], reverse=True):
        if now - c["start"] < timedelta(days=30):
            hours = travel(sg, c["speed"], wind, gamma)
            aimed = c["near"] or c["nasa"] is not None
            recent.append({"id": c["id"], "start": c["start"].isoformat(), "speed": c["speed"], "lat": c["lat"], "lon": c["lon"],
                           "half": c["half"], "link": c["link"], "aimed": aimed, "hours": hours,
                           "arrival": (c["start"] + timedelta(hours=hours)).isoformat() if aimed else None,
                           "nasa": c["nasa"].isoformat() if c["nasa"] else None})
    return {"recent": recent[:60], "count": len(recent), "score": result, "wind": wind, "windLive": bool(live.get("ok")), "gamma": gamma}


def check(sg):
    row = {"activityID": "A", "cmeAnalyses": [{"speed": 900.0, "time21_5": "2024-05-08T22:00Z", "isMostAccurate": True,
           "latitude": 5, "longitude": 8, "halfAngle": 40, "enlilList": None}]}
    c = read_cme(sg, row)
    return [["DONKI CME records are read correctly", c["speed"] == 900 and c["near"] and c["start"].hour == 22],
            ["A faster CME arrives sooner", travel(sg, 1500, 400) < travel(sg, 600, 400)]]


if __name__ == "__main__":
    from _run_alone import run
    run(__file__)
