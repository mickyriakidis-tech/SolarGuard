"""
ADDITION 11: a team adds its own satellite
Data files: solarguard_data/my_satellites.json (what the team typed) and addons/my_satellites.json

Level 1  the public NORAD number: the orbit comes from CelesTrak
Level 2  a profile: size, battery limits, sensitive instruments, who decides
Level 3  telemetry from a CSV file: battery and temperature

Everything stays on this computer. Only the NORAD number is sent, to CelesTrak.
SolarGuard never asks for command access. It advises, and a person decides.
"""
import csv
import io
import json
import math
import threading
import time
from datetime import datetime, timedelta, timezone

TITLE = "My satellites"
REFRESH = 125                              # CelesTrak updates every two hours
VERSION = 1
LIMIT, MAX_ROWS = 10, 1500
FRESH = 24                                 # hours for which a battery value may be used
URL = "https://celestrak.org/NORAD/elements/gp.php?CATNR={id}&FORMAT=JSON"
AREA = {"1U": .015, "2U": .025, "3U": .035, "6U": .06, "12U": .09, "16U": .11}          # average area in m2, approximate
MASS = {"1U": 1.3, "2U": 2.6, "3U": 4.0, "6U": 10.0, "12U": 20.0, "16U": 26.0}          # typical mass in kg
# Air density in kg/m3 at each height in km for average solar activity. Real values vary several times over.
AIR = {250: 6e-11, 300: 2e-11, 400: 3e-12, 500: 6e-13, 600: 1.5e-13, 700: 4e-14, 800: 1.5e-14, 900: 7e-15}
LOCK = threading.RLock()


def file(sg):
    return sg.DATA_DIR / "my_satellites.json"


def read(sg):
    try:
        rows = json.loads(file(sg).read_text(encoding="utf-8"))
        return rows if isinstance(rows, list) else []
    except (OSError, ValueError):
        return []


def write(sg, rows):
    sg.DATA_DIR.mkdir(exist_ok=True)
    temp = file(sg).with_suffix(".tmp")
    temp.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    temp.replace(file(sg))


def fetch(sg, norad):
    text = sg.download(URL.format(id=norad)).decode("utf-8", "replace")
    try:
        gp = json.loads(text)[0]
        float(gp["MEAN_MOTION"]), gp["EPOCH"]
        return gp
    except (ValueError, KeyError, IndexError, TypeError):
        raise ValueError(f"CelesTrak has no satellite with NORAD number {norad}") from None


def air(height):
    keys = sorted(AIR)
    if not keys[0] <= height <= keys[-1]:
        return None
    for a, b in zip(keys, keys[1:]):
        if height <= b:
            t = (height - a) / (b - a)
            return math.exp((1 - t) * math.log(AIR[a]) + t * math.log(AIR[b]))


def loss_per_day(height, area, mass, kp):
    """Metres of height lost in one day. A rough estimate: circular orbit, drag coefficient 2.2."""
    rho = air(height)
    if rho is None or not area or not mass:
        return None
    return rho * (1 + .35 * kp) * 2.2 * area / mass * math.sqrt(3.986004e14 * (6371e3 + height * 1e3)) * 86400


def anomaly(lat, lon):
    """Inside the South Atlantic Anomaly, as a simple box. More particles hit a satellite here."""
    return -45 <= lat <= 0 and -80 <= lon <= 20


def position(sg, gp, now):
    """Ground track for the map, and the next passages through the South Atlantic Anomaly."""
    module = sg.ADDONS.modules.get("satellite")
    if module is None or 1440 / float(gp["MEAN_MOTION"]) > 225:       # the orbit model is for low orbits only
        return None
    orbit, start, track, inside, since = module.Orbit(gp), now - timedelta(minutes=50), [], [], None
    for minute in range(-50, 1440):
        t = now + timedelta(minutes=minute)
        lat, lon, height = module.ground(module.rotate(orbit.inertial(t), t))
        if minute < 300:
            track.append([round(lat, 2), round(lon, 2), round(height, 1)])
        if minute >= 0:
            if anomaly(lat, lon):
                since = since or t
            elif since:
                inside.append([since.isoformat(), t.isoformat()])
                since = None
    return {"from": start.isoformat(), "track": track, "anomaly": inside[:6], "epoch": orbit.epoch.isoformat()}


def view(sg, s, now):
    """One saved satellite, ready for the page."""
    out = {k: v for k, v in s.items() if k not in ("gp", "rows")}
    height, tilt = s.get("height"), s.get("tilt")
    if s.get("gp"):
        a = (398600.4418 * (86400 / float(s["gp"]["MEAN_MOTION"]) / (2 * math.pi)) ** 2) ** (1 / 3)
        height, tilt = a - 6371, float(s["gp"]["INCLINATION"])
        out.update(position(sg, s["gp"], now) or {})
    out.update(height=height, tilt=tilt, chart=[r[1] for r in (s.get("rows") or [])[-200:]],
               level=3 if s.get("rows") else 2 if s.get("size") else 1)
    return out


def refresh(sg):
    """Show the saved satellites again without downloading."""
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with LOCK:
        data = {"satellites": [view(sg, s, now) for s in read(sg)]}
        sg.ADDONS.save("my_satellites", sg.ADDONS.modules["my_satellites"], sg.ADDONS.state["my_satellites"], data)
    return data


def build(sg):
    fresh, missing = {}, False
    for s in read(sg):
        if s.get("norad"):
            try:
                fresh[s["id"]] = fetch(sg, s["norad"])
            except Exception:
                missing = True                             # keep the last orbit
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with LOCK:
        rows = read(sg)
        for s in rows:
            if s["id"] in fresh:
                s["gp"] = fresh[s["id"]]
        if fresh:
            write(sg, rows)
        return {"satellites": [view(sg, s, now) for s in rows], "old": missing}


def label(x, size=60):
    return " ".join(str(x or "").split())[:size]


def add(sg, args):
    norad, name = str(args.get("norad") or "").strip(), label(args.get("name"))
    s = {"id": f"{time.time_ns():x}", "name": name}
    if len(read(sg)) >= LIMIT:
        raise ValueError(f"SolarGuard keeps at most {LIMIT} satellites")
    if norad:
        if not norad.isascii() or not norad.isdigit() or not 1 <= int(norad) <= 999_999_999:
            raise ValueError("A NORAD number has only digits, for example 25544")
        if any(q.get("norad") == int(norad) for q in read(sg)):
            raise ValueError("This satellite is already in your list")
        try:
            gp = fetch(sg, int(norad))
        except ValueError:
            raise
        except Exception:
            raise ValueError("CelesTrak could not be reached. Check the internet connection.") from None
        s.update(norad=int(norad), gp=gp, name=name or label(gp.get("OBJECT_NAME")) or norad)
    else:
        s["height"], s["tilt"] = sg.in_range(args.get("height"), 160, 40000), sg.in_range(args.get("tilt"), 0, 180)
        if not name or s["height"] is None or s["tilt"] is None:
            raise ValueError("Write a name, a planned height from 160 to 40000 km and an inclination from 0 to 180 degrees")
    with LOCK:
        write(sg, [*read(sg), s])
    return {**refresh(sg), "id": s["id"]}


def change(sg, key, function):
    with LOCK:
        rows = read(sg)
        s = next((q for q in rows if q["id"] == key), None)
        if s is None:
            raise ValueError("This satellite is no longer in your list")
        function(s, rows)
        write(sg, rows)
    return refresh(sg)


def profile(sg, args):
    size = args.get("size")
    area = AREA.get(size) or (sg.in_range(args.get("area"), .001, 1000) if size == "Other" else None)
    if area is None:
        raise ValueError("For size Other, write the average area from 0.001 to 1000 m²" if size == "Other" else "Choose a size")
    mass = sg.in_range(args.get("mass"), .1, 20000)
    battery, low = args.get("battery"), sg.in_range(args.get("low"), 15, 90)
    if mass is None:
        raise ValueError("The mass must be from 0.1 to 20000 kg")
    if low is None:
        raise ValueError("The lowest safe battery must be from 15 to 90%")
    if battery not in (None, ""):
        battery = sg.in_range(battery, 0, 100)
        if battery is None:
            raise ValueError("The battery must be from 0 to 100%")
    else:
        battery = None
    new = {"name": label(args.get("name")), "size": size, "area": area, "mass": mass, "low": low, "decider": label(args.get("decider")),
           "instruments": [q for q in (label(x, 40) for x in str(args.get("instruments") or "").split(",")) if q][:8]}
    if not new["name"]:
        raise ValueError("Write a name")

    def save(s, rows):
        if battery != s.get("typed"):
            s.update(typed=battery, typedAt=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        s.update(new)
    return change(sg, args.get("id"), save)


def moment(sg, text):
    text = text.strip()
    try:
        x = float(text)
        return datetime.fromtimestamp(x / 1000 if x > 1e11 else x, timezone.utc) if x > 1e8 else None
    except (ValueError, OverflowError, OSError):
        return sg.parse_time(text)


def parse_csv(sg, text):
    """Rows of [time, battery %, temperature or None], oldest first."""
    lines = [q for q in text.lstrip("\ufeff").splitlines() if q.strip()]
    if len(lines) < 2:
        raise ValueError("The file has no rows")
    mark = max(";\t,", key=lines[0].count)
    table = list(csv.reader(io.StringIO("\n".join(lines)), delimiter=mark))
    head = [h.strip().lower() for h in table[0]]
    find = lambda yes, no=(): next((i for i, h in enumerate(head) if any(w in h for w in yes) and not any(w in h for w in no)), None)
    when, temp = find(("time", "date", "utc")), find(("temp",))
    battery = find(("batt", "soc", "charge"), ("volt", "curr", "temp", "_v", "(v)"))
    if when is None or battery is None:
        raise ValueError("The first row needs the column names time and battery. The column temperature is optional.")
    value = lambda row, i: None if i is None or i >= len(row) else sg.number(row[i].strip().rstrip("%").strip().replace(",", ".") or None)
    rows, bad = [], 0
    for row in table[1:]:
        t, b = moment(sg, row[when]) if when < len(row) else None, value(row, battery)
        if t is None or b is None or not 0 <= b <= 100 or t > datetime.now(timezone.utc) + timedelta(hours=1):
            bad += 1
            continue
        rows.append([t.isoformat(timespec="seconds"), b, sg.in_range(value(row, temp), -150, 200)])
    if not rows:
        raise ValueError("No row has a valid time and a battery from 0 to 100%")
    if len(rows) > 1 and max(r[1] for r in rows) <= 1:
        raise ValueError("The battery must be in percent, from 0 to 100, not from 0 to 1")
    return sorted(rows, key=lambda r: sg.parse_time(r[0]))[-MAX_ROWS:], bad


def telemetry(sg, args):
    rows, bad = parse_csv(sg, str(args.get("text") or ""))
    out = change(sg, args.get("id"), lambda s, all_: s.update(rows=rows, last=rows[-1], count=len(rows)))
    return {**out, "read": len(rows), "skipped": bad}


def remove(sg, args):
    return change(sg, args.get("id"), lambda s, rows: rows.remove(s))


def battery_of(sg, s, now):
    """The newest battery value that is recent enough, and where it comes from."""
    options = []
    if s.get("last"):
        options.append((sg.parse_time(s["last"][0]), s["last"][1], "telemetry"))
    if s.get("typed") is not None:
        options.append((sg.parse_time(s["typedAt"]), s["typed"], "typed by you"))
    options = [q for q in options if now - q[0] <= timedelta(hours=FRESH)]
    return max(options)[1:] if options else (None, "")


ORDER = ("NORMAL", "LIMITED", "PROTECTIVE")


def advise(sg, s, state, now=None, guard=None):
    """The gate of SolarGuard, then the limits of this satellite. Fixed rules, no language model."""
    now = now or datetime.now(timezone.utc)
    battery, source = battery_of(sg, s, now)
    D = sg.evaluate({**state, "batt": 86 if battery is None else battery})
    mode, review, why, do = D["mode"], D["review"], [], []
    kp, height, low = D["K"], s.get("height"), s.get("low") or 15
    if D["risk"] is None:
        why.append("Speed or Bz is missing, so there is no risk score. A person must decide.")
    else:
        why.append(f"Risk score {D['risk']:.0f} of 100, confidence {D['conf']}.")
    if battery is None:
        why.append("Its battery is not known, so battery limits were not checked.")
    else:
        why.append(f"Battery {battery:.0f}% ({source}), lowest safe value {low:.0f}%.")
        if D["blocked"] or (battery < low and mode == "PROTECTIVE"):
            mode, review = "LIMITED", True
            why.append("The battery is too low for PROTECTIVE mode.")
        elif battery < low and mode == "NORMAL":
            mode, review = "LIMITED", True
            why.append("The battery is below its safe value.")
    if guard and guard.get("ready") and guard.get("warn"):
        review = True
        why.append(f"The sensor guard expects Dst {guard['lowest']:.0f} nT within 6 hours. It is experimental.")
        mode = max(mode, "LIMITED", key=ORDER.index)
    sun = sg.ADDONS.data("live_sun") if state.get("live") else None
    particles = ((sun or {}).get("scales") or {}).get("S") or 0
    names = ", ".join(s.get("instruments") or []) or "sensitive instruments"
    if particles:
        review = True
        why.append(f"A radiation storm is in progress (NOAA S{particles}).")
    if mode == "PROTECTIVE":
        do += [f"Switch off: {names}.", "Postpone manoeuvres, software updates and other risky commands.",
               "Save important data to the ground.", "Plan extra contacts during the storm."]
    elif mode == "LIMITED":
        do += ["Postpone manoeuvres, software updates and other risky commands.",
               f"Switch off: {names}." if particles else f"Be ready to switch off: {names}."]
    else:
        do.append(f"Continue as planned, but switch off: {names}." if particles else "Continue as planned.")
    if kp is not None and kp >= 5 and height and height < 700:
        do.append("Update its orbit data more often, because air drag grows in a storm.")
    if mode != "NORMAL":
        do.append(f"Ask {s.get('decider') or 'the person in charge'} to decide.")
    area, k = s.get("area") or AREA.get(s.get("size")), 2 if kp is None else kp
    return {"id": s["id"], "mode": mode, "review": bool(review or mode != "NORMAL"), "why": why, "do": do, "battery": battery, "source": source,
            "loss": loss_per_day(height, area, s.get("mass"), k) if height else None,
            "quiet": loss_per_day(height, area, s.get("mass"), 1) if height else None}


def advice(sg, args):
    state = args.get("state") if isinstance(args.get("state"), dict) else {}
    guard = None
    if state.get("live"):
        try:
            guard = sg.ADDONS.act("safe_gate", "now", {})
        except Exception:
            pass                                           # the guard is optional
    return {"advice": [advise(sg, s, state, guard=guard) for s in (sg.ADDONS.data("my_satellites") or {}).get("satellites", [])]}


ACTIONS = {"add": add, "profile": profile, "telemetry": telemetry, "remove": remove, "advice": advice}


def check(sg):
    now = datetime.now(timezone.utc)
    stamp = lambda h: (now - timedelta(hours=h)).strftime("%Y-%m-%d %H:%M:%S")
    good, bad = parse_csv(sg, f"Time (UTC);Battery voltage;Battery %;Temp C\n{stamp(1)};7,9;55,5;12\n{stamp(2)};8,0;61;11\n{stamp(0)};8;900;1\n")
    storm = {**sg.SCENARIOS["storm"], "age": 0}
    s = {"id": "x", "name": "Test", "height": 500, "low": 40, "size": "3U", "mass": 4, "instruments": ["Camera"], "typed": None}
    full, weak, old = (advise(sg, {**s, "last": [(now - timedelta(hours=h)).isoformat(), b, None]}, storm, now) for h, b in ((1, 80), (1, 30), (90, 30)))
    lost = advise(sg, s, {**sg.SCENARIOS["sensor"], "age": 0}, now)
    return [["Telemetry with semicolons and decimal commas is read, wrong rows are skipped", [r[1] for r in good] == [61, 55.5] and bad == 1],
            ["A satellite's own battery limit stops PROTECTIVE mode", full["mode"] == "PROTECTIVE" and weak["mode"] == "LIMITED" and weak["review"]],
            ["Old battery values are not used", old["battery"] is None],
            ["A missing Bz sends your satellite to a person", lost["review"] and lost["mode"] == "LIMITED"],
            ["Drag estimate: more in a storm, less when higher", loss_per_day(400, .035, 4, 8) > loss_per_day(400, .035, 4, 1) > loss_per_day(600, .035, 4, 1)]]
