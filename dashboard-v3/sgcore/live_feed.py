"""Live measurements from NOAA SWPC."""
from sgcore.settings import *

def noaa_rows(raw: bytes) -> list[dict]:
    """Read either NOAA layout: a list of objects, or a header row plus rows."""
    data = json.loads(raw)
    if not isinstance(data, list) or not data:
        raise ValueError("Unexpected NOAA response")
    if isinstance(data[0], list):
        data = [dict(zip(data[0], row)) for row in data[1:]]
    rows = [{str(k).lower(): v for k, v in row.items()} for row in data if isinstance(row, dict)]
    if any("active" in r for r in rows):
        rows = [r for r in rows if str(r.get("active")).lower() in ("true", "1")]
    if not rows:
        raise ValueError("NOAA returned no active records")
    return rows


class LiveFeed:
    MAX_AGE = 60                 # seconds between downloads

    def __init__(self):
        self.lock = threading.Lock()
        self.result = None
        self.loaded = 0.0
        self.history_file = DATA_DIR / "noaa_hourly_history.json"

    def get(self, force=False):
        with self.lock:
            age = time.time() - self.loaded
            if self.result is None or age > self.MAX_AGE or (force and age > 10):
                self.result = self.load()
                self.loaded = time.time()
            return self.result

    def load(self):
        sources, minutes = [], {}
        now = datetime.now(timezone.utc)

        def fetch(label, url):
            try:
                rows = noaa_rows(download(url))
                sources.append([label, True, f"{len(rows)} records"])
                return rows
            except Exception as error:
                code = getattr(getattr(error, "response", None), "status_code", None) or getattr(error, "code", None)
                sources.append([label, False, f"NOAA answered with error {code}" if code else
                                f"Could not connect ({type(error).__name__})" if isinstance(error, OSError) else str(error)[:110]])
                return []

        for row in fetch("Solar wind", NOAA_WIND):
            t = parse_time(row.get("time_tag"))
            if t and t <= now + timedelta(minutes=5):
                minutes.setdefault(t, {}).update(v=in_range(row.get("proton_speed", row.get("speed")), 100, 3000),
                                                 n=in_range(row.get("proton_density", row.get("density")), 0, 500))
        for row in fetch("Magnetic field", NOAA_MAG):
            t = parse_time(row.get("time_tag"))
            if t and t <= now + timedelta(minutes=5):
                minutes.setdefault(t, {}).update(bz=in_range(row.get("bz_gsm"), -100, 100),
                                                 by=in_range(row.get("by_gsm"), -100, 100),
                                                 bt=in_range(row.get("bt"), 0, 150))
        kp = dst = None
        kp_rows = [(parse_time(r.get("time_tag")), in_range(r.get("kp", r.get("kp_index")), 0, 9))
                   for r in fetch("Kp index", NOAA_KP)]
        kp_rows = sorted((t, k) for t, k in kp_rows if t and k is not None and t <= now)
        if kp_rows and now - kp_rows[-1][0] < timedelta(hours=7):
            kp = kp_rows[-1][1]
        dst_rows = [(parse_time(r.get("time_tag")), in_range(r.get("dst"), -1000, 200))
                    for r in fetch("Dst index", NOAA_DST)]
        dst_rows = sorted((t, d) for t, d in dst_rows if t and d is not None and t <= now)
        if dst_rows and now - dst_rows[-1][0] < timedelta(hours=6):
            dst = dst_rows[-1][1]

        hourly = self.update_history(minutes, dst_rows)
        good = [t for t, m in minutes.items() if m.get("v") is not None and m.get("bz") is not None]
        if not good:
            ok = [s for s in sources if s[1]]
            log("NOAA feed: no usable solar wind measurements" if ok else "NOAA feed: not reachable")
            return {"ok": False, "sources": sources, "hourly": hourly,
                    "message": "NOAA answered but sent no usable values." if ok else
                               "NOAA could not be reached. Showing simulated scenarios."}
        last = max(good)
        window = [minutes[t] for t in minutes if last - timedelta(minutes=15) < t <= last]
        values = {k: mean([m.get(k) for m in window]) for k in ("v", "n", "bz", "by", "bt")}
        # Uncertainty: gaps in the last hour plus how much the last 15 minutes vary.
        hour = [minutes[t] for t in minutes if last - timedelta(hours=1) < t <= last]
        complete = sum(m.get("v") is not None and m.get("bz") is not None for m in hour)
        gap = 1 - min(1.0, complete / 60)
        sv, sb = spread([m.get("v") for m in window]), spread([m.get("bz") for m in window])
        noise = min(0.25, (sv or 0) / 200 + (sb or 0) / 40) if sv is not None else 0.10
        age = max(0.0, (now - last).total_seconds() / 60)
        log(f"NOAA feed: {values['v']:.0f} km/s, Bz {values['bz']:.1f} nT, {age:.0f} min old")
        return {"ok": True, "sources": sources, "hourly": hourly, "time": last.isoformat(),
                "state": {**values, "kp": kp, "dst": dst, "age": age,
                          "unc": round(0.05 + 0.4 * gap + noise, 3)},
                "completeness": 100 * (1 - gap), "message": "Live measurements from NOAA SWPC"}

    def update_history(self, minutes, dst_rows):
        """Hourly means, kept on disk because NOAA only serves about one day."""
        history = {}
        try:
            history = json.loads(self.history_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
        buckets = {}
        for t, m in minutes.items():
            buckets.setdefault(t.replace(minute=0, second=0, microsecond=0), []).append(m)
        for t, group in buckets.items():
            entry = history.setdefault(t.isoformat(), {})
            for k in ("v", "n", "bz", "bt"):
                x = mean([m.get(k) for m in group])
                if x is not None:
                    entry[k] = round(x, 2)
        for t, d in dst_rows:
            key = t.replace(minute=0, second=0, microsecond=0).isoformat()
            history.setdefault(key, {})["dst"] = d
        history = dict(sorted(history.items())[-24 * 30:])
        if minutes or dst_rows:
            try:
                DATA_DIR.mkdir(exist_ok=True)
                self.history_file.write_text(json.dumps(history), encoding="utf-8")
            except OSError:
                pass
        return [{"time": t, **e} for t, e in history.items() if len(e) > 1 or "v" in e][-24 * 7:]


FEED = LiveFeed()
