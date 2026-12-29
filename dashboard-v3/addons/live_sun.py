"""
ADDITION 3: the Sun and the aurora now
Data file: solarguard_data/addons/live_sun.json (and files/sun.jpg)

X-rays, flares and protons from the NOAA GOES satellites, the NOAA OVATION
aurora forecast, and the latest picture from NASA's Solar Dynamics Observatory.
Run it alone:  python addons/live_sun.py
"""
import json
import math

TITLE = "Live Sun and aurora"
REFRESH = 10
VERSION = 1
GOES = "https://services.swpc.noaa.gov/json/goes/primary/"
OVATION = "https://services.swpc.noaa.gov/json/ovation_aurora_latest.json"
SUN = "https://sdo.gsfc.nasa.gov/assets/img/latest/latest_512_0193.jpg"


def flare_class(flux):
    """GOES class from X-ray flux in W/m2, for example 1.2e-5 is M1.2."""
    if not flux or flux <= 0:
        return None
    for letter, base in (("X", 1e-4), ("M", 1e-5), ("C", 1e-6), ("B", 1e-7)):
        if flux >= base:
            return f"{letter}{flux / base:.1f}"
    return f"A{flux / 1e-8:.1f}"


def scale(value, limits):
    """NOAA scale 0 to 5."""
    return 0 if value is None else sum(value >= q for q in limits)


R_LIMITS = (1e-5, 5e-5, 1e-4, 1e-3, 2e-3)     # radio blackouts, from X-rays
S_LIMITS = (10, 100, 1e3, 1e4, 1e5)            # radiation storms, from protons above 10 MeV
G_LIMITS = (4.67, 5.67, 6.67, 7.67, 9)         # geomagnetic storms, from Kp


def build(sg):
    out, problems = {}, []

    def part(label, function):
        try:
            function()
        except Exception as error:
            problems.append(f"{label}: {type(error).__name__}")

    def rows(name):
        data = json.loads(sg.download(GOES + name))
        if not isinstance(data, list) or not data:
            raise ValueError("empty")
        return data

    def xrays():
        pts = [(r["time_tag"][11:16], sg.number(r.get("flux"))) for r in rows("xrays-6-hour.json") if r.get("energy") == "0.1-0.8nm"]
        pts = [q for q in pts if q[1] and q[1] > 0]
        out["xray"] = {"t": [q[0] for q in pts[::2]], "log": [round(math.log10(q[1]), 3) for q in pts[::2]],
                       "now": pts[-1][1], "class": flare_class(pts[-1][1]), "peak": flare_class(max(q[1] for q in pts))}

    def flares():
        out["flares"] = [{"time": r.get("max_time") or r.get("begin_time"), "class": r.get("max_class")}
                         for r in rows("xray-flares-7-day.json") if r.get("max_class")][::-1][:40]

    def protons():
        pts = [sg.number(r.get("flux")) for r in rows("integral-protons-1-day.json") if r.get("energy") == ">=10 MeV"]
        out["protons"] = [q for q in pts if q is not None and q >= 0][-1]

    def aurora():
        data = json.loads(sg.download(OVATION, 60))
        cells = [(int(a), int(b), int(c)) for a, b, c in data["coordinates"] if c >= 4 and a % 3 == 0]
        out["aurora"] = {"time": data.get("Forecast Time"), "cells": cells[:4000],
                         "max": max((q[2] for q in data["coordinates"]), default=0),
                         "south": min((q[1] for q in data["coordinates"] if q[1] > 0 and q[2] >= 10), default=None)}

    def picture():
        raw = sg.download(SUN, 60)
        if raw[:2] != b"\xff\xd8":
            raise ValueError("not a picture")
        (sg.ADDONS.files / "sun.jpg").write_bytes(raw)
        out["picture"] = True

    for label, function in (("X-rays", xrays), ("Flares", flares), ("Protons", protons), ("Aurora", aurora), ("Sun picture", picture)):
        part(label, function)
    if not out:
        raise RuntimeError("NOAA and NASA could not be reached")
    live = sg.FEED.get()
    kp = live["state"].get("kp") if live.get("ok") else None
    out["scales"] = {"R": scale(out["xray"]["now"], R_LIMITS) if "xray" in out else None,
                     "S": scale(out["protons"], S_LIMITS) if "protons" in out else None,
                     "G": scale(kp, G_LIMITS) if kp is not None else None}
    out["problems"] = problems
    return out


def check(sg):
    return [["Flare classes match the GOES scale", (flare_class(1.2e-5), flare_class(3e-4), flare_class(5e-7)) == ("M1.2", "X3.0", "B5.0")],
            ["NOAA scales match the published limits", (scale(1e-5, R_LIMITS), scale(9, S_LIMITS), scale(5, G_LIMITS)) == (1, 0, 1)]]


if __name__ == "__main__":
    from _run_alone import run
    run(__file__)
