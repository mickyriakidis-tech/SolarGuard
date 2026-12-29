"""
ADDITION 4: real satellites on the map, chosen by the user
Data files: solarguard_data/addons/satellite.json and tracked.json (the chosen satellites)

Orbit data from CelesTrak. Positions use the main terms of the standard SGP4
model, so they are good to roughly ten kilometres for a day or so.
Run it alone:  python addons/satellite.py
"""
import json
import math
import threading
import time
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

TITLE = "Satellite tracker"
REFRESH = 125                                  # CelesTrak updates every two hours
VERSION = 3
SATELLITES = {"ISS": 25544, "Hubble": 20580}    # shown until the user chooses others
NICKNAMES = {"iss": "25544", "international space station": "25544", "hubble": "20580", "tiangong": "48274"}
FAMILIES = ("starlink", "oneweb", "kuiper", "qianfan", "deb", "r/b", "cosmos", "object")      # thousands of results
MOST = 6                                       # satellites on the page
KEEP = 115 * 60                                # seconds. CelesTrak asks everyone not to download the same orbit sooner
PLACES = Path(__file__).with_name("aerospace_places.txt")      # add your own city there


def read_places():
    """{"Athens, Greece": (latitude, longitude, time zone, [organisations])}"""
    out = {}
    for line in PLACES.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            city, country, lat, lon, zone, names = line.split("|")
            out[f"{city}, {country}"] = (float(lat), float(lon), zone, [q for q in names.split(";") if q])
    return out


CITIES = read_places()
LOCK = threading.RLock()
FOUND, SEARCHES = {}, {}                       # orbits and searches of this session, so nothing is downloaded twice
URL = "https://celestrak.org/NORAD/elements/gp.php?{what}={value}&FORMAT=JSON"
RE, MU, J2 = 6378.135, 398600.8, 1.082616e-3   # WGS-72, as used by SGP4
RAD = math.pi / 180


class Orbit:
    def __init__(self, e):
        self.epoch = datetime.fromisoformat(e["EPOCH"]).replace(tzinfo=timezone.utc)
        self.i, self.node, self.w, self.m = (float(e[k]) * RAD for k in (
            "INCLINATION", "RA_OF_ASC_NODE", "ARG_OF_PERICENTER", "MEAN_ANOMALY"))
        self.e, n0 = float(e["ECCENTRICITY"]), float(e["MEAN_MOTION"]) * 2 * math.pi / 1440
        self.dot = float(e.get("MEAN_MOTION_DOT") or 0) * 2 * math.pi / 1440 ** 2
        self.c = math.cos(self.i)
        beta2, k = 1 - self.e ** 2, math.sqrt(MU / RE ** 3) * 60
        a1 = (k / n0) ** (2 / 3)
        d1 = .75 * J2 * (3 * self.c ** 2 - 1) / (math.sqrt(beta2) * beta2)
        d = d1 / a1 ** 2
        d = d1 / (a1 * (1 - d * d - d * (1 / 3 + 134 * d * d / 81))) ** 2
        self.n = n0 / (1 + d)
        self.a = (k / self.n) ** (2 / 3)
        t = 1.5 * J2 * self.n / (self.a * beta2) ** 2
        self.mdot = self.n + .5 * t * math.sqrt(beta2) * (3 * self.c ** 2 - 1)
        self.wdot, self.ndot = -.5 * t * (1 - 5 * self.c ** 2), -t * self.c

    def inertial(self, when):
        """Position in km in the inertial frame that SGP4 uses."""
        t = (when - self.epoch).total_seconds() / 60
        m = self.m + self.mdot * t + self.dot * t * t
        w, node, e = self.w + self.wdot * t, self.node + self.ndot * t, self.e
        E = m
        for _ in range(12):
            E -= (E - e * math.sin(E) - m) / (1 - e * math.cos(E))
        r = self.a * (1 - e * math.cos(E))
        u = w + math.atan2(math.sqrt(1 - e * e) * math.sin(E), math.cos(E) - e)
        c, s, p = self.c, math.sin(self.i), self.a * (1 - e * e)
        k = J2 / (2 * p * p)
        r = r * (1 - 1.5 * k * math.sqrt(1 - e * e) * (3 * c * c - 1)) + .25 * J2 / p * (1 - c * c) * math.cos(2 * u)
        su, cu2 = u - .25 * k * (7 * c * c - 1) * math.sin(2 * u), math.cos(2 * u)
        node += 1.5 * k * c * math.sin(2 * u)
        i = self.i + 1.5 * k * c * s * cu2
        x, y = math.cos(su), math.sin(su)
        return [RE * r * q for q in (x * math.cos(node) - y * math.cos(i) * math.sin(node),
                                     x * math.sin(node) + y * math.cos(i) * math.cos(node), y * math.sin(i))]


def days(when):
    return (when - datetime(2000, 1, 1, 12, tzinfo=timezone.utc)).total_seconds() / 86400


def rotate(p, when):
    """Inertial to Earth-fixed coordinates."""
    g = (280.46061837 + 360.98564736629 * days(when)) * RAD
    return [p[0] * math.cos(g) + p[1] * math.sin(g), -p[0] * math.sin(g) + p[1] * math.cos(g), p[2]]


def ground(p):
    """Latitude, longitude in degrees and height in km (ellipsoid)."""
    f, a = 1 / 298.257, 6378.137
    e2, r = f * (2 - f), math.hypot(p[0], p[1])
    lat = math.atan2(p[2], r)
    for _ in range(5):
        n = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
        lat = math.atan2(p[2] + n * e2 * math.sin(lat), r)
    return lat / RAD, math.atan2(p[1], p[0]) / RAD, r / math.cos(lat) - a / math.sqrt(1 - e2 * math.sin(lat) ** 2)


def site(lat, lon):
    f, a, la, lo = 1 / 298.257, 6378.137, lat * RAD, lon * RAD
    n = a / math.sqrt(1 - f * (2 - f) * math.sin(la) ** 2)
    up = [math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)]
    return [n * up[0], n * up[1], n * (1 - f) ** 2 * up[2]], up


def elevation(p, place, up):
    d = [a - b for a, b in zip(p, place)]
    return math.asin(sum(a * b for a, b in zip(d, up)) / math.sqrt(sum(q * q for q in d))) / RAD


def sun_direction(when):
    d = days(when)
    g = (357.529 + .98560028 * d) * RAD
    lon = (280.459 + .98564736 * d + 1.915 * math.sin(g) + .02 * math.sin(2 * g)) * RAD
    tilt = 23.439 * RAD
    return [math.cos(lon), math.cos(tilt) * math.sin(lon), math.sin(tilt) * math.sin(lon)]


def passes(orbit, start, where, hours=48):
    place, up = site(where["lat"], where["lon"])
    out, current = [], None
    for k in range(int(hours * 120)):
        t = start + timedelta(seconds=30 * k)
        p = orbit.inertial(t)
        h = elevation(rotate(p, t), place, up)
        if h > 10:
            sun = sun_direction(t)
            along = sum(a * b for a, b in zip(p, sun))
            lit = along > 0 or math.sqrt(max(0, sum(q * q for q in p) - along ** 2)) > RE
            dark = math.asin(sum(a * b for a, b in zip(rotate(sun, t), up))) / RAD < -6
            if current is None:
                current = {"start": t.isoformat(), "max": 0, "visible": False}
            if h > current["max"]:
                current["max"], current["peak"] = h, t.isoformat()
            current["visible"] |= lit and dark
            current["end"] = t.isoformat()
        elif current:
            out.append(current)
            current = None
    return out


def place(sg):
    """The chosen city. Kept in its own small file."""
    try:
        p = json.loads((sg.ADDONS.data_dir / "place.json").read_text(encoding="utf-8"))
        return {"name": str(p["name"]), "lat": float(p["lat"]), "lon": float(p["lon"]), "zone": p.get("zone")}
    except (OSError, ValueError, KeyError, TypeError):
        lat, lon, zone, _ = CITIES["Athens, Greece"]
        return {"name": "Athens, Greece", "lat": lat, "lon": lon, "zone": zone}


def set_place(sg, args):
    name = str(args.get("city") or "")
    if name in CITIES:
        lat, lon, zone, _ = CITIES[name]
    else:
        lat, lon = sg.in_range(args.get("lat"), -90, 90), sg.in_range(args.get("lon"), -180, 180)
        if lat is None or lon is None:
            raise ValueError("Latitude must be from -90 to 90 and longitude from -180 to 180")
        name, zone = f"{abs(lat):.2f}° {'N' if lat >= 0 else 'S'}, {abs(lon):.2f}° {'E' if lon >= 0 else 'W'}", None
    where = {"name": name, "lat": lat, "lon": lon, "zone": zone}
    with LOCK:
        sg.ADDONS.data_dir.mkdir(parents=True, exist_ok=True)
        (sg.ADDONS.data_dir / "place.json").write_text(json.dumps(where), encoding="utf-8")
        entry = sg.ADDONS.state["satellite"]
        if entry["data"]:                                  # new passes from the orbits already here
            now, updated = datetime.now(timezone.utc).replace(microsecond=0, second=0), entry["updated"]
            data = {**entry["data"], "where": where,
                    "satellites": [{**s, "passes": passes(Orbit(s["gp"]), now, where)[:12]} for s in entry["data"]["satellites"]]}
            sg.ADDONS.save("satellite", sg.ADDONS.modules["satellite"], entry, data)
            entry["updated"] = updated                     # the orbits did not change
        return entry["data"] or {"where": where, "satellites": []}


def ask(sg, what, value):
    """Orbits from CelesTrak, as a list. An empty list means that nothing was found."""
    try:
        text = sg.download(URL.format(what=what, value=urllib.parse.quote(str(value)))).decode("utf-8", "replace")
    except Exception as error:
        code = getattr(getattr(error, "response", None), "status_code", None) or getattr(error, "code", None)
        if code == 404:
            return []
        raise ValueError("CelesTrak does not answer this now. Try again in two hours." if code == 403 else
                         "CelesTrak could not be reached. Check the internet connection.") from None
    try:
        rows = json.loads(text)
        return [q for q in rows if float(q["MEAN_MOTION"]) > 0 and q["EPOCH"] and int(q["NORAD_CAT_ID"])]
    except (ValueError, KeyError, TypeError):
        return []


def too_high(gp):
    """The orbit model is for low orbits, up to 225 minutes for one turn."""
    return 1440 / float(gp["MEAN_MOTION"]) > 225


def saved_orbits(sg):
    """Orbits the team already has in My Satellites."""
    module = sg.ADDONS.modules.get("my_satellites")
    return {int(q["norad"]): q for q in (module.read(sg) if module else []) if q.get("norad") and q.get("gp")}


def tracked(sg):
    """The chosen satellites, first one first: [{"id", "name", "gp", "got"}]"""
    try:
        rows = json.loads((sg.ADDONS.data_dir / "tracked.json").read_text(encoding="utf-8"))
        rows = [{"id": int(q["id"]), "name": str(q["name"]), "gp": q.get("gp"), "got": float(q.get("got") or 0)} for q in rows]
        if rows:
            return rows[:MOST]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    old = {q["name"]: q.get("gp") for q in ((sg.ADDONS.data("satellite") or {}).get("satellites") or [])}
    return [{"id": number, "name": name, "gp": old.get(name), "got": 0} for name, number in SATELLITES.items()]


def write(sg, rows):
    sg.ADDONS.data_dir.mkdir(parents=True, exist_ok=True)
    temp = sg.ADDONS.data_dir / "tracked.tmp"
    temp.write_text(json.dumps(rows), encoding="utf-8")
    temp.replace(sg.ADDONS.data_dir / "tracked.json")


def view(row, where, now):
    """One satellite, ready for the page."""
    orbit, track = Orbit(row["gp"]), []
    for minute in range(-50, 300):
        t = now + timedelta(minutes=minute)
        lat, lon, height = ground(rotate(orbit.inertial(t), t))
        track.append([round(lat, 2), round(lon, 2), round(height, 1)])
    return {"id": row["id"], "name": row["name"], "epoch": orbit.epoch.isoformat(), "from": (now - timedelta(minutes=50)).isoformat(),
            "track": track, "period": 2 * math.pi / orbit.n, "gp": row["gp"], "passes": passes(orbit, now, where)[:12]}


def show(sg, rows):
    now, where = datetime.now(timezone.utc).replace(microsecond=0, second=0), place(sg)
    return {"satellites": [view(q, where, now) for q in rows if q["gp"]], "where": where}


def build(sg):
    fresh, problem = {}, None
    for row in tracked(sg):
        if row["gp"] and 0 <= time.time() - row["got"] < KEEP:
            continue
        try:
            found = ask(sg, "CATNR", row["id"])
            if found:
                fresh[row["id"]] = found[0]
        except ValueError as error:
            problem = error                                # keep the last orbit
    with LOCK:                                             # the choice may have changed during the download
        rows = tracked(sg)
        for q in rows:
            if q["id"] in fresh:
                q.update(gp=fresh[q["id"]], got=time.time())
        if fresh:
            write(sg, rows)
        if not any(q["gp"] for q in rows):
            raise problem or ValueError("CelesTrak has no orbit for these satellites")
        return show(sg, rows)


def search(sg, args):
    """Satellites by name or NORAD number."""
    text = " ".join(str(args.get("text") or "").split())[:40]
    key = text.lower()
    query = NICKNAMES.get(key, text)
    if query.isascii() and query.isdigit():
        if not 1 <= int(query) <= 999_999_999:
            raise ValueError("This is not a NORAD number")
    elif len(query) < 3:
        raise ValueError("Write at least 3 letters, or a NORAD number")
    elif key in FAMILIES:
        raise ValueError("Too many satellites have this name. Write the full name with its number, for example STARLINK-1008")
    if key not in SEARCHES or time.time() - SEARCHES[key][0] > KEEP:
        here = [q["gp"] for q in tracked(sg) if query.isdigit() and q["id"] == int(query) and q["gp"]]
        rows = [{"OBJECT_NAME": query, "NORAD_CAT_ID": query, **q} for q in here] or ask(sg, "CATNR" if query.isdigit() else "NAME", query)
        junk = lambda n: " DEB" in n or " R/B" in n        # pieces and old rockets last
        rows.sort(key=lambda q: (junk(q["OBJECT_NAME"]), not q["OBJECT_NAME"].lower().startswith(key), len(q["OBJECT_NAME"]), q["OBJECT_NAME"]))
        SEARCHES[key] = time.time(), len(rows), rows[:8]
        FOUND.update({int(q["NORAD_CAT_ID"]): (time.time(), q) for q in rows[:8]})
    _, count, rows = SEARCHES[key]
    return {"count": count, "found": [{"id": int(q["NORAD_CAT_ID"]), "name": q["OBJECT_NAME"], "high": too_high(q)} for q in rows]}


def change(sg, function):
    with LOCK:
        rows = function(tracked(sg))
        data = show(sg, rows)                              # stops here if the orbit cannot be used
        write(sg, rows)
        entry = sg.ADDONS.state["satellite"]
        updated = entry["updated"]
        sg.ADDONS.save("satellite", sg.ADDONS.modules["satellite"], entry, data)
        entry["updated"] = updated or entry["updated"]     # the other orbits did not change
        return entry["data"]


def track(sg, args):
    """Show a satellite, first in the list and on the globe."""
    number = int(sg.in_range(args.get("id"), 1, 999_999_999) or 0)
    if not number:
        raise ValueError("This is not a NORAD number")
    new = None
    if all(q["id"] != number for q in tracked(sg)):
        mine = saved_orbits(sg).get(number)
        got, gp = FOUND.get(number) or ((0, mine["gp"]) if mine else (0, None))
        if gp is None:
            rows = ask(sg, "CATNR", number)
            if not rows:
                raise ValueError(f"CelesTrak has no satellite with NORAD number {number}")
            got, gp = time.time(), rows[0]
        if too_high(gp):
            raise ValueError("This satellite is too high for the tracker. It works for low orbits only.")
        new = {"id": number, "name": mine["name"] if mine else str(gp.get("OBJECT_NAME") or number), "gp": gp, "got": got}

    def first(rows):
        row = next((q for q in rows if q["id"] == number), new)
        if row is None:
            raise ValueError("This satellite is no longer in the list")
        rows = [row] + [q for q in rows if q["id"] != number]
        if len(rows) > MOST:
            raise ValueError(f"The page shows at most {MOST} satellites. Remove one first.")
        return rows
    return change(sg, first)


def remove(sg, args):
    def rest(rows):
        left = [q for q in rows if q["id"] != sg.in_range(args.get("id"), 1, 999_999_999)]
        if not any(q["gp"] for q in left):
            raise ValueError("Keep at least one satellite")
        return left
    return change(sg, rest)


def find(sg, args):
    """A message for the user is an answer here, not an error of the program."""
    try:
        return search(sg, args)
    except ValueError as message:
        return {"problem": str(message)}


def cities(sg, args):
    return {"cities": [[k, v[3]] for k, v in CITIES.items()]}


ACTIONS = {"place": set_place, "cities": cities, "search": find, "track": track, "remove": remove}


REFERENCE = {"EPOCH": "2019-12-09T16:38:29.363424", "INCLINATION": 51.6439, "RA_OF_ASC_NODE": 211.2001, "ARG_OF_PERICENTER": 17.6667,
             "MEAN_ANOMALY": 85.6398, "ECCENTRICITY": .0007417, "MEAN_MOTION": 15.50103472, "MEAN_MOTION_DOT": .00001764}


def check(sg):
    # Example from the documentation of the Python sgp4 library
    when = datetime(2019, 12, 9, 12, tzinfo=timezone.utc) + timedelta(days=.362605)
    p = Orbit(REFERENCE).inertial(when)
    error = math.dist(p, (-6102.44, -986.33, -2820.31))
    now = datetime(2019, 12, 9, 12, tzinfo=timezone.utc)
    a, b = (passes(Orbit(REFERENCE), now, dict(lat=CITIES[c][0], lon=CITIES[c][1])) for c in ("Athens, Greece", "Stockholm, Sweden"))
    return [["The list of cities is complete and valid", len(CITIES) > 400 and all(abs(q[0]) <= 90 and abs(q[1]) <= 180 for q in CITIES.values())],
            ["The tracker refuses orbits that its model cannot follow", too_high({"MEAN_MOTION": 1.0027}) and not too_high(REFERENCE)],
            ["Another city gives other passes", bool(a) and a != b],
            [f"Satellite position agrees with SGP4 ({error:.0f} km apart)", error < 25]]


if __name__ == "__main__":
    from _run_alone import run
    run(__file__)
