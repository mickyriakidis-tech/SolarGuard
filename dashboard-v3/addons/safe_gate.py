"""
ADDITION 9: a gate with a measured safety promise, tested with broken sensors
Data file: solarguard_data/addons/safe_gate.json

QUESTION
  Can a system that knows when its evidence is weak miss fewer dangerous storms,
  even when a sensor fails, without asking a person all the time?

DESIGN (fixed before looking at any result)
  Storm     an event with Dst at or below -100 nT
  Forecast  a 1D-CNN reads 24 hours and predicts the lowest Dst of the next 6 hours
  Warning   a storm counts as caught if the system raises a flag 1 to 6 hours before it starts
  Flag      the forecast is at or below a limit. The system then protects or asks a person.
  Limit     set from past storms by conformal risk control: at most ALPHA of storms missed
  Faults    the newest 12 hours of a sensor are missing
  Years     2001-2009 train the forecast. 2010-2018 and 2019-2024 take turns: one sets
            the limit and the other tests it, so every storm is tested once.
Since version 2 it also keeps its models for the page Sensor Guard:
  safe_models.json   the forecast for every fault, with limits set from all storms
  "demo"             the two strongest storms of the last year, hour by hour, for every fault
Neither changes the experiment.
Run it alone:  python addons/safe_gate.py
"""
import json
import math
from datetime import datetime, timedelta, timezone

import numpy as np

TITLE = "Safety experiment"
REFRESH = None                       # runs once, then uses the data file
VERSION = 2
FIRST_YEAR, LAST_YEAR = 2001, 2024
TRAIN_LAST, FOLD_LAST = 2009, 2018
STORM, WARN, OUTAGE = -100.0, 6, 12
ALPHAS, ALPHA = (.05, .10, .20), .10
NETS = 2
FAULTS = {"All sensors work": (), "Bz and Bt lost": (2, 3), "Density lost": (1,), "Speed and density lost": (0, 1),
          "All solar wind lost": (0, 1, 2, 3)}


def carry_forward(x, limit=6):
    """Fill gaps with the last known value for up to `limit` hours. Uses no future data."""
    out, age = x.copy(), 0
    for i in range(1, len(x)):
        age = age + 1 if np.isnan(x[i]) else 0
        if age and age <= limit:
            out[i] = out[i - 1]
    return out


def storms_in(dst):
    """First hour of every storm. Hours less than 48 apart belong to one storm."""
    hours = np.flatnonzero(dst <= STORM)
    return [int(h) for i, h in enumerate(hours) if i == 0 or h - hours[i - 1] > 48]


def limit_for(scores, alpha):
    """Conformal risk control for missed storms.

    `scores` holds the most alarming forecast before each past storm. The limit is
    the lowest one that keeps (missed + 1) / (storms + 1) at or below alpha.
    """
    allowed = math.floor(alpha * (len(scores) + 1) + 1e-9) - 1
    if allowed < 0:
        return math.inf                       # too few storms for this promise: flag always
    return float(np.sort(scores)[::-1][allowed])


def interval(k, n, z=1.96):
    """Wilson 95% interval for a share."""
    if not n:
        return [0, 1]
    p, d = k / n, 1 + z * z / n
    m, r = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0, m - r), min(1, m + r)]


def verdict(k, n, alpha):
    """Is the number of missed storms compatible with the promise?"""
    if not n:
        return "No storms"
    tail = sum(math.comb(n, i) * alpha ** i * (1 - alpha) ** (n - i) for i in range(k, n + 1))
    return "Broken" if tail < .05 else "Kept" if k / n <= alpha else "Unclear"


def build(sg):
    import time
    while sg.TRAINER.busy:
        time.sleep(2)
    entry = sg.ADDONS.state.get("safe_gate", {})
    say = lambda text: entry.update(status=text)
    years, parts = range(FIRST_YEAR, LAST_YEAR + 1), []
    for y in years:
        say(f"Reading NASA data, {y} (until {LAST_YEAR})")
        try:
            parts.append(sg.load_omni((y,)))
        except Exception:
            raise RuntimeError(f"The NASA OMNI file for {y} could not be downloaded") from None
    year = np.concatenate([np.full(len(p["v"]), y) for y, p in zip(years, parts)])
    raw = {k: np.concatenate([p[k] for p in parts]) for k in sg.FEATURES}
    X = np.stack([carry_forward(raw[k]) for k in sg.FEATURES], 1)
    dst, T, W = raw["dst"], len(year), sg.WINDOW

    good = ~np.isnan(X).any(1)
    full = np.convolve(good, np.ones(W), "full")[:T] == W
    lowest = np.min(np.stack([np.append(dst[h:], np.full(h, np.nan)) for h in range(1, WARN + 1)]), 0)
    idx = np.arange(W, T - WARN)
    idx = idx[full[idx] & ~np.isnan(lowest[idx])]
    train = idx[year[idx] <= TRAIN_LAST]
    later = idx[year[idx] > TRAIN_LAST]
    mu, sd = X[train].mean(0), X[train].std(0)

    def windows(i, lost, blind):
        """24-hour inputs. A lost sensor is frozen at its last value (blind) or removed (aware)."""
        w = np.stack([(X[i - j] - mu) / sd for j in range(W - 1, -1, -1)], 1)
        for c in lost:
            w[:, -OUTAGE:, c] = w[:, -OUTAGE - 1, c][:, None] if blind else 0
        return w

    def learn(lost, seed):
        rng = np.random.default_rng(seed)
        keep = (lowest[train] <= -40) | (rng.random(len(train)) < .2)       # most hours are quiet
        i = train[keep]
        cut = int(len(i) * .85)
        a, b = i[:cut], i[cut:]
        return sg.CNN1D(1, seed).fit(windows(a, lost, False), lowest[a], windows(b, lost, False), lowest[b], epochs=14, batch=128)

    def forecast(nets, lost, blind):
        out = np.full(T, np.nan)
        for s in range(0, len(later), 20000):
            i = later[s:s + 20000]
            w = windows(i, lost, blind)
            out[i] = np.mean([n.predict(w) for n in nets], 0)
        return out

    onsets = [h for h in storms_in(dst) if year[h] > TRAIN_LAST and h > W]
    usable = [h for h in onsets if np.isin(np.arange(h - WARN, h), later).any()]
    fold_of = lambda h: 0 if year[h] <= FOLD_LAST else 1
    folds = [[h for h in usable if fold_of(h) == f] for f in (0, 1)]
    if min(map(len, folds)) < 5:
        raise RuntimeError("Too few storms were found to run the experiment")
    near = np.zeros(T, bool)                          # hours that belong to a storm are not false alarms
    for h in np.flatnonzero(lowest <= STORM):
        near[h] = True
    near |= dst <= STORM
    quiet = [later[(year[later] <= FOLD_LAST) == (f == 0)] for f in (0, 1)]
    quiet = [q[~near[q]] for q in quiet]

    def alarm(p, h):
        q = p[h - WARN:h]
        return float(np.nanmin(q)) if not np.isnan(q).all() else math.inf

    def lead(p, h, limit):
        hit = [k for k in range(WARN, 0, -1) if p[h - k] <= limit]
        return hit[0] if hit else None

    def test(p, calibrated_on, alpha):
        """Cross-test: the limit always comes from the other group of years."""
        missed, flags, total, leads, limits, per = 0, 0, 0, [], [], []
        for f in (0, 1):
            limit = limit_for(np.array([alarm(calibrated_on, h) for h in folds[1 - f]]), alpha)
            limits.append(limit)
            for h in folds[f]:
                k = lead(p, h, limit)
                missed += k is None
                leads += [] if k is None else [k]
                per.append(k is not None)
            v = p[quiet[f]]
            flags += int((v <= limit).sum())
            total += len(v)
        return {"missed": missed, "n": len(usable), "range": interval(missed, len(usable)), "flags": flags / total,
                "lead": float(np.median(leads)) if leads else None, "limits": [None if math.isinf(q) else q for q in limits],
                "verdict": verdict(missed, len(usable), alpha), "caught": per}

    def fixed(lost):
        """Today's gate: fixed limits, and always a person when speed or Bz is missing."""
        if 0 in lost or 2 in lost:
            flag = np.ones(T, bool)
        else:
            risk = np.clip((X[:, 0] - 300) / 10, 0, 50) + np.clip(-X[:, 2], 0, None).clip(0, 20) * 2.5
            flag = risk >= sg.RISK_PROTECTIVE
        caught = [bool(flag[h - WARN:h].any()) for h in usable]
        first = [next((k for k in range(WARN, 0, -1) if flag[h - k]), None) for h in usable]
        q = np.concatenate(quiet)
        missed = caught.count(False)
        return {"missed": missed, "n": len(usable), "range": interval(missed, len(usable)), "flags": float(flag[q].mean()),
                "lead": float(np.median([k for k in first if k])) if any(first) else None, "caught": caught}

    say("Training the forecast with all sensors")
    base = [learn((), 60 + s) for s in range(NETS)]
    whole = forecast(base, (), True)
    results, promise, kept, runs = [], [], [], []
    for number, (name, lost) in enumerate(FAULTS.items()):
        say(f"Testing fault {number + 1} of {len(FAULTS)}: {name.lower()}")
        frozen = forecast(base, lost, True) if lost else whole
        row = {"fault": name, "today": fixed(lost), "blind": test(frozen, whole, ALPHA), "gate": test(frozen, frozen, ALPHA)}
        nets = [learn(lost, 70 + 10 * number + s) for s in range(NETS)] if lost else base
        own = forecast(nets, lost, False) if lost else whole
        kept.append({"fault": name, "lost": list(lost), "nets": sg.TRAINER.pack(nets),
                     "limit": limit_for(np.array([alarm(own, h) for h in usable]), ALPHA)})
        runs.append((name, lost, frozen, own))
        row["full"] = test(own, own, ALPHA)
        results.append(row)
        for alpha in ALPHAS:
            r = test(own, own, alpha)
            promise.append({"fault": name, "alpha": alpha, "missed": r["missed"], "n": r["n"], "flags": r["flags"], "verdict": r["verdict"]})
        curve = []
        for share in (.002, .005, .01, .02, .05, .1, .2, .4):
            q = np.concatenate(quiet)
            cutoff = np.quantile(own[q], share)
            curve.append([share, sum(lead(own, h, cutoff) is None for h in usable) / len(usable)])
        row["curve"] = curve

    lost_rows = results[1:]
    total = lambda key: sum(r[key]["missed"] for r in lost_rows)
    load = lambda key: float(np.mean([r[key]["flags"] for r in lost_rows]))
    # exact sign test on the storms where the blind and the full system disagree
    better = sum(b and not a for r in lost_rows[:1] for a, b in zip(r["blind"]["caught"], r["full"]["caught"]))
    worse = sum(a and not b for r in lost_rows[:1] for a, b in zip(r["blind"]["caught"], r["full"]["caught"]))
    m = better + worse
    p = min(1.0, 2 * sum(math.comb(m, i) for i in range(min(better, worse) + 1)) / 2 ** m) if m else 1.0
    storms = [{"date": (datetime(int(year[h]), 1, 1, tzinfo=timezone.utc).timestamp() + 3600 * int(h - np.searchsorted(year, year[h]))),
               "low": float(np.nanmin(dst[h:h + 48])), "caught": [bool(r["full"]["caught"][i]) for r in results]}
              for i, h in enumerate(usable)]
    # two storms, hour by hour, with the same limits as in the experiment
    old = lambda p: limit_for(np.array([alarm(p, h) for h in folds[0]]), ALPHA)
    value = lambda x: None if np.isnan(x) else round(float(x), 1)
    risk = np.clip((X[:, 0] - 300) / 10, 0, 50) + np.clip(-X[:, 2], 0, None).clip(0, 20) * 2.5
    demo = []
    last = [i for i, h in enumerate(usable) if year[h] == LAST_YEAR]
    for i in sorted(sorted(last, key=lambda i: storms[i]["low"])[:2]):
        h = usable[i]
        hours = range(h - 24, min(h + 37, T))
        demo.append({"start": storms[i]["date"], "low": storms[i]["low"], "onset": 24, "dst": [value(dst[q]) for q in hours],
                     "runs": [{"fault": n, "blind": [value(a[q]) for q in hours], "own": [value(b[q]) for q in hours],
                               "blindLimit": old(whole), "ownLimit": old(b), "always": 0 in lost or 2 in lost,
                               "rule": [bool(risk[q] >= sg.RISK_PROTECTIVE) for q in hours],
                               "caught": [results[k][key]["caught"][i] for key in ("today", "blind", "full")]}
                              for k, (n, lost, a, b) in enumerate(runs)]})
    sg.ADDONS.data_dir.mkdir(parents=True, exist_ok=True)
    MODELS(sg).write_text(json.dumps({"version": VERSION, "mu": mu.tolist(), "sd": sd.tolist(), "faults": kept}), encoding="utf-8")
    for r in results:
        for key in ("today", "blind", "gate", "full"):
            r[key].pop("caught")
    return {"results": results, "promise": promise, "alpha": ALPHA, "storms": storms, "demo": demo, "found": len(onsets), "used": len(usable),
            "folds": [len(f) for f in folds], "train": int(len(train)), "hours": int(len(later)), "outage": OUTAGE, "warn": WARN, "limit": STORM,
            "years": [FIRST_YEAR, TRAIN_LAST, FOLD_LAST, LAST_YEAR],
            "summary": {"blind": total("blind"), "full": total("full"), "chances": len(usable) * len(lost_rows), "blindLoad": load("blind"),
                        "fullLoad": load("full"), "todayLoad": load("today"), "better": better, "worse": worse, "p": p}}


def MODELS(sg):
    return sg.ADDONS.data_dir / "safe_models.json"


def pick(faults, lost):
    """The model for the smallest tested fault that includes every lost sensor."""
    fits = [m for m in faults if set(lost) <= set(m["lost"])]
    return min(fits, key=lambda m: len(m["lost"])) if fits else None


def now(sg, args):
    """The guard on the newest NOAA hours. `broken` lists sensors to switch off for a demonstration."""
    wrong = lambda text: {"ready": False, "message": text}
    try:
        M = json.loads(MODELS(sg).read_text(encoding="utf-8"))
        assert M["version"] == VERSION
    except (OSError, ValueError, KeyError, AssertionError):
        return wrong("The guard is ready when the safety experiment has finished.")
    live = sg.FEED.get()
    rows = {sg.parse_time(h["time"]): h for h in live["hourly"]}
    timed = [t for t, h in rows.items() if h.get("dst") is not None]
    if not timed:
        return wrong("No Dst values from NOAA. A person must decide.")
    W, end = sg.WINDOW, max(timed)
    end = min(end + timedelta(hours=6), max(rows))                 # Dst arrives later than the solar wind
    if (datetime.now(timezone.utc) - end).total_seconds() > 4 * 3600:
        return wrong("The newest NOAA data is more than 4 hours old. A person must decide.")
    raw = np.array([[np.nan if rows.get(end - timedelta(hours=W + 5 - i), {}).get(k) is None else rows[end - timedelta(hours=W + 5 - i)][k]
                     for k in sg.FEATURES] for i in range(W + 6)], float)
    X = np.stack([carry_forward(raw[:, c]) for c in range(5)], 1)[-W:]
    if np.isnan(X[:, 4]).any():
        return wrong("Dst has gaps in the last 24 hours. A person must decide.")
    gone = [c for c in range(4) if np.isnan(X[-1, c])]
    asked = [c for c in (args.get("broken") or []) if c in (0, 1, 2, 3)]
    m = pick(M["faults"], sorted({*gone, *asked}))
    w = (X - np.array(M["mu"])) / np.array(M["sd"])
    w[-OUTAGE:, m["lost"]] = 0
    if np.isnan(w).any():
        return wrong("Fewer than 24 usable hours have been collected so far. A person must decide.")
    lowest = float(np.mean([n.predict(w[None])[0] for n in sg.TRAINER.unpack(m["nets"])]))
    return {"ready": True, "fault": m["fault"], "real": bool(gone), "lowest": lowest, "limit": m["limit"],
            "warn": lowest <= m["limit"], "base": end.isoformat()}


ACTIONS = {"now": now}


def check(sg):
    scores = -np.arange(1.0, 20.0)                    # 19 storms, forecasts -1 to -19
    a, b = limit_for(scores, .05), limit_for(scores, .10)
    rng, missed = np.random.default_rng(1), 0
    for _ in range(4000):                             # the promise holds on average for similar storms
        s = rng.normal(size=30)
        missed += s[0] > limit_for(s[1:], .10)
    return [["The safety limit follows conformal risk control", a == -1 and b == -2 and math.isinf(limit_for(scores[:5], .05))],
            [f"The 10% promise holds in simulation ({missed / 40:.1f}% missed)", missed / 4000 < .115],
            ["The guard picks the model for the lost sensors", [pick([{"lost": list(q)} for q in FAULTS.values()], z)["lost"] for z in ([], [2], [0], [1, 2])]
             == [[], [2, 3], [0, 1], [0, 1, 2, 3]]],
            ["Storm events are separated correctly", storms_in(np.array([0, -120, 0, -110] + [0] * 60 + [-150.])) == [1, 64]]]


if __name__ == "__main__":
    from _run_alone import run
    run(__file__)
