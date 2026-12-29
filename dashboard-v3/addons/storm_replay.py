"""
ADDITION 1: replay of real geomagnetic storms
Data file: solarguard_data/addons/storm_replay.json

The models here are trained only on hours BEFORE 20 April 2024, so they have
never seen the storms of May and October 2024. At each hour they use only what
was already measured at that hour.
Run it alone:  python addons/storm_replay.py
"""
from datetime import datetime, timedelta, timezone

import numpy as np

TITLE = "Storm replay"
REFRESH = None                    # built once, then read from the data file
VERSION = 1
UTC = timezone.utc
TRAIN_END = datetime(2024, 4, 20, tzinfo=UTC)
STORMS = [("May 2024", datetime(2024, 5, 9, 12, tzinfo=UTC), datetime(2024, 5, 14, tzinfo=UTC)),
          ("October 2024", datetime(2024, 10, 9, 12, tzinfo=UTC), datetime(2024, 10, 13, tzinfo=UTC))]


def carry_forward(x, limit=6):
    """Fill gaps with the last known value for up to `limit` hours. Uses no future data."""
    out, age = x.copy(), np.zeros(len(x), int)
    for i in range(1, len(x)):
        if np.isnan(out[i]):
            age[i] = age[i - 1] + 1
            if age[i] <= limit:
                out[i] = out[i - 1]
    return out, age


def wait_for_training(sg):
    """Let the main program finish its own download first."""
    import time
    while sg.TRAINER.busy:
        time.sleep(2)


def build(sg):
    wait_for_training(sg)
    if sg.TRAIN_YEARS[0] > 2023 or sg.TRAIN_YEARS[-1] < 2024:
        raise RuntimeError("TRAIN_YEARS must include 2023 and 2024")
    try:
        data = sg.load_omni()
    except Exception:
        raise RuntimeError("Needs the NASA OMNI files, which could not be downloaded") from None
    start = datetime(sg.TRAIN_YEARS[0], 1, 1, tzinfo=UTC)
    H, W = sg.HORIZON, sg.WINDOW
    filled = [carry_forward(data[k]) for k in sg.FEATURES]
    X, age = np.stack([f[0] for f in filled], 1), np.stack([f[1] for f in filled], 1)
    y, cut = data["dst"], int((TRAIN_END - start).total_seconds() // 3600)

    good = ~np.isnan(X).any(1)
    run = np.convolve(good, np.ones(W), "full")[:len(good)] == W        # 24 complete hours
    idx = np.arange(W - 1, cut - H)
    idx = idx[run[idx] & ~np.isnan(y[idx + H])]
    split = int(len(idx) * .85)
    tr, va = idx[:split - W], idx[split:]
    mu, sd = np.nanmean(X[:tr[-1]], 0), np.nanstd(X[:tr[-1]], 0)
    win = lambda i: np.stack([(X[i - j] - mu) / sd for j in range(W - 1, -1, -1)], 1)
    pt, pv = sg.physics_ahead(X, tr), sg.physics_ahead(X, va)
    nets = [sg.CNN1D(1, 40 + s).fit(win(tr), y[tr + H] - pt, win(va), y[va + H] - pv) for s in range(3)]
    predict = lambda i: sg.physics_ahead(X, i) + np.mean([n.predict(win(i)) for n in nets], 0)
    half90 = float(np.quantile(np.abs(predict(va) - y[va + H]), .9))

    storms = []
    for name, begin, end in STORMS:
        a, b = (int((t - start).total_seconds() // 3600) for t in (begin, end))
        hours = np.arange(a, b)
        ok = run[hours]
        pred, phys = np.full(len(hours), np.nan), np.full(len(hours), np.nan)
        if ok.any():
            pred[ok], phys[ok] = predict(hours[ok]), sg.physics_ahead(X, hours[ok])
        frames = []
        for i, h in enumerate(hours):
            v, n, bz, bt, dst = (sg.number(q) for q in X[h])
            stale = int(max(age[h, 0], age[h, 2]))
            A = sg.assess(v, bz, .08 + .05 * min(stale, 6), 86, n, bt, 60 * stale)
            frames.append({"t": (start + timedelta(hours=int(h))).strftime("%d %b %H:00"), "v": v, "n": n, "bz": bz, "bt": bt,
                           "dst": sg.number(y[h]), "kp": sg.number(data["kp"][h]), "stale": stale, "risk": A["risk"], "conf": A["confidence"],
                           "mode": A["mode"], "review": A["review"], "pred": sg.number(pred[i]), "phys": sg.number(phys[i]),
                           "actual": sg.number(y[h + H])})
        obs = y[hours + H]
        both = ok & ~np.isnan(obs)
        rmse = lambda p: float(np.sqrt(np.mean((p[both] - obs[both]) ** 2))) if both.any() else None
        lead = {}
        for level in (-50, -100, -200):
            real = [h for h in range(a, b + H) if y[h] <= level]
            warned = [hours[i] for i in range(len(hours)) if ok[i] and pred[i] <= level]
            lead[str(level)] = {"reached": bool(real), "lead": int(real[0] - warned[0]) if real and warned else None}
        first = next((i for i, f in enumerate(frames) if f["mode"] == "PROTECTIVE"), None)
        main = next((i for i, f in enumerate(frames) if f["dst"] is not None and f["dst"] <= -100), None)
        storms.append({"name": name, "frames": frames, "lead": lead, "hybrid": rmse(pred), "physics": rmse(phys),
                       "same": rmse(X[hours, 4]), "inside": float(np.mean(np.abs(pred[both] - obs[both]) <= half90)) if both.any() else None,
                       "low": float(np.nanmin(y[a:b])), "lowPred": sg.number(np.nanmin(pred)) if ok.any() else None,
                       "protective": None if first is None or main is None else main - first,
                       "missing": int((~ok).sum())})
    return {"storms": storms, "half": half90, "trainEnd": TRAIN_END.strftime("%d %b %Y"), "trainHours": int(len(tr)), "horizon": H}


def check(sg):
    x, age = carry_forward(np.array([1., np.nan, np.nan, 5.]), 1)
    return [["Storm replay fills gaps without future data", x[1] == 1 and np.isnan(x[2]) and x[3] == 5]]


if __name__ == "__main__":
    from _run_alone import run
    run(__file__)
