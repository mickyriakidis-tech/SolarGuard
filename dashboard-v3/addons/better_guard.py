"""
ADDITION 13: a stronger forecast for the guard, chosen without looking at the test storms
Data file: solarguard_data/addons/better_guard.json

QUESTION
  Can the guard miss fewer storms, or flag fewer quiet hours, with a better forecast?

WHAT IS NEW
  Trees   boosted decision trees that read physics numbers: energy flowing in from the
          solar wind, pressure, and how fast Dst is changing
  Kp      a storm index from ground stations. It still arrives when every satellite sensor
          is silent. Only finished 3-hour blocks are used, so no future data.

RULES (fixed before looking at any result)
  1. Four candidates compete on 2001-2009 only. Each hour there is predicted by a model that did not see its year.
  2. One winner is chosen for all faults. If nothing beats the present forecast, nothing changes.
  3. The winner is trained on 2001-2009 and tested on 2010-2024 with the same storms, faults,
     limits and promise as the safety experiment. Every fault is reported, better or worse.
The safety experiment and its results are not changed.
Run it alone:  python addons/better_guard.py
"""
import json
import math
import time

import numpy as np

TITLE = "Improved guard"
REFRESH = None
VERSION = 1
ROUNDS, DEPTH, RATE, BINS, LEAF = 160, 4, .07, 32, 40
CANDIDATES = {"Present forecast (CNN)": (1, 0, 0), "CNN and trees": (.5, .5, 0),
              "CNN and trees with Kp": (.5, 0, .5), "Trees with Kp": (0, 0, 1)}
SHARES = (.005, .01, .02, .05)


class Trees:
    """Gradient boosted regression trees in plain numpy."""

    def __init__(self, seed=0):
        self.rng, self.trees = np.random.default_rng(seed), []

    def codes(self, F):
        return np.stack([np.searchsorted(e, F[:, j], "right") for j, e in enumerate(self.edges)], 1)

    def fit(self, F, y):
        self.edges = [np.unique(np.quantile(F[:, j], np.linspace(0, 1, BINS + 1)[1:-1])) for j in range(F.shape[1])]
        C, self.base = self.codes(F), float(y.mean())
        left = y - self.base
        for _ in range(ROUNDS):
            rows = self.rng.random(len(y)) < .7
            cols = self.rng.choice(C.shape[1], max(1, C.shape[1] // 2), replace=False)
            c, g, node = C[rows], left[rows], np.zeros(int(rows.sum()), int)
            splits = []
            for level in range(DEPTH):
                k = 2 ** level
                best, feature, cut = np.zeros(k), np.zeros(k, int), np.full(k, BINS)     # cut = BINS keeps all rows left
                for j in cols:
                    key = node * BINS + c[:, j]
                    S = np.bincount(key, g, k * BINS).reshape(k, BINS).cumsum(1)
                    N = np.bincount(key, minlength=k * BINS).reshape(k, BINS).cumsum(1)
                    s, n = S[:, -1:], N[:, -1:]
                    gain = S ** 2 / (N + 1) + (s - S) ** 2 / (n - N + 1) - s ** 2 / (n + 1)
                    gain[(N < LEAF) | (n - N < LEAF)] = 0
                    q = gain.argmax(1)
                    top = gain[np.arange(k), q]
                    win = top > best
                    best[win], feature[win], cut[win] = top[win], j, q[win]
                splits.append((feature, cut))
                node = node * 2 + (c[np.arange(len(c)), feature[node]] > cut[node])
            size = 2 ** DEPTH
            leaf = RATE * np.bincount(node, g, size) / (np.bincount(node, minlength=size) + 1)
            self.trees.append((splits, leaf))
            left = left - self.one(C, splits, leaf)
        return self

    @staticmethod
    def one(C, splits, leaf):
        node, r = np.zeros(len(C), int), np.arange(len(C))
        for feature, cut in splits:
            node = node * 2 + (C[r, feature[node]] > cut[node])
        return leaf[node]

    def predict(self, F):
        C = self.codes(F)
        return self.base + sum(self.one(C, s, v) for s, v in self.trees)


def back(x, h):
    """The value h hours earlier."""
    return x if h == 0 else np.concatenate([np.full(h, np.nan), x[:-h]])


def over(x, hours, how):
    """Mean, lowest or highest of the last `hours` hours, this hour included."""
    w = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.full(hours - 1, np.nan), x]), hours)
    return getattr(w, how)(1)


def finished_kp(kp):
    """Kp of the newest 3-hour block that has ended. Hour 0 is the start of a block."""
    t = np.arange(len(kp))
    last = np.where(t % 3 == 2, t, t - t % 3 - 1)
    return np.where(last >= 0, kp[np.maximum(last, 0)], np.nan)


def table(X, kp, lost, outage):
    """Numbers known at each hour. A lost sensor gives only what it measured before the outage."""
    v, n, bz, bt, dst = X.T
    late = lambda *need: outage if set(need) & set(lost) else 0
    out = []

    def add(x, wait, spans=(3, 6, 24)):
        x = back(x, wait)
        out.extend([x, x - back(x, 3)] + [over(x, s, "mean") for s in spans])
    south = np.maximum(-bz, 0)
    flow = v * south * 1e-3                                   # electric field that feeds the storm
    press = 1.6726e-6 * n * v ** 2
    for x, need in ((v, 0), (n, 1), (bz, 2), (bt, 3)):
        add(x, late(need))
    add(flow, late(0, 2))
    add(press, late(0, 1))
    out += [over(back(bz, late(2)), 12, "min"), over(back(bt, late(3)), 12, "max"), over(back(flow, late(0, 2)), 12, "max")]
    add(dst, 0)
    out += [dst - back(dst, h) for h in (1, 6, 12)] + [over(dst, 24, "min"), over(dst, 24, "max")]
    if kp is not None:
        k = finished_kp(kp)
        out += [k, back(k, 3), k - back(k, 3), over(k, 12, "max"), over(k, 24, "mean")]
    F = np.stack(out, 1)
    return np.where(np.isnan(F), -9999.0, F)                  # the trees treat "unknown" as its own value


def price(alarms, quiet):
    """How many quiet hours must be flagged to catch a storm? Mean over storms, each capped at 20%."""
    q = np.sort(quiet)
    return float(np.mean(np.minimum(np.searchsorted(q, alarms, "right") / len(q), .2)))


def build(sg):
    entry = sg.ADDONS.state.get("better_guard", {})
    say = lambda text: entry.update(status=text)
    say("Waiting for the safety experiment")
    path = sg.ADDONS.data_dir / "safe_models.json"
    for _ in range(720):
        G = sg.ADDONS.modules.get("safe_gate")                 # it may be loaded after this file
        if G and sg.ADDONS.data("safe_gate") and path.exists() and not sg.TRAINER.busy:
            break
        time.sleep(5)
    else:
        raise RuntimeError("Needs the finished safety experiment")
    old, M = sg.ADDONS.data("safe_gate"), json.loads(path.read_text(encoding="utf-8"))
    say("Reading NASA data")
    years = range(G.FIRST_YEAR, G.LAST_YEAR + 1)
    parts = [sg.load_omni((y,)) for y in years]
    year = np.concatenate([np.full(len(p["v"]), y) for y, p in zip(years, parts)])
    raw = {k: np.concatenate([p[k] for p in parts]) for k in (*sg.FEATURES, "kp")}
    X = np.stack([G.carry_forward(raw[k]) for k in sg.FEATURES], 1)
    kp, dst, T, W, H = G.carry_forward(raw["kp"]), raw["dst"], len(year), sg.WINDOW, G.WARN
    full = np.convolve(~np.isnan(X).any(1), np.ones(W), "full")[:T] == W
    lowest = np.min(np.stack([np.append(dst[h:], np.full(h, np.nan)) for h in range(1, H + 1)]), 0)
    idx = np.arange(W, T - H)
    idx = idx[full[idx] & ~np.isnan(lowest[idx])]
    early, later = idx[year[idx] <= G.TRAIN_LAST], idx[year[idx] > G.TRAIN_LAST]
    mu, sd = np.array(M["mu"]), np.array(M["sd"])
    near = (lowest <= G.STORM) | (dst <= G.STORM)
    starts = [h for h in G.storms_in(dst) if h > W]
    alarm = lambda p, h: float(np.nanmin(p[h - H:h])) if not np.isnan(p[h - H:h]).all() else math.inf

    def cnn(nets, rows, lost):
        out = []
        for s in range(0, len(rows), 20000):
            w = np.stack([(X[rows[s:s + 20000] - j] - mu) / sd for j in range(W - 1, -1, -1)], 1)
            w[:, -G.OUTAGE:, list(lost)] = 0
            out.append(np.mean([n.predict(w) for n in nets], 0))
        return np.concatenate(out)

    def some(rows, seed):                                     # most hours are quiet, so 20% of them is enough
        return rows[(lowest[rows] <= -40) | (np.random.default_rng(seed).random(len(rows)) < .2)]

    def new_cnn(rows, lost, seed):
        rows = some(rows, seed)
        a, b = rows[:int(len(rows) * .85)], rows[int(len(rows) * .85):]
        win = lambda i: np.stack([(X[i - j] - mu) / sd for j in range(W - 1, -1, -1)], 1)
        A, B = win(a), win(b)
        A[:, -G.OUTAGE:, list(lost)] = B[:, -G.OUTAGE:, list(lost)] = 0
        return sg.CNN1D(1, seed).fit(A, lowest[a], B, lowest[b], epochs=14, batch=128)

    def blank(rows, values):
        p = np.full(T, np.nan)
        p[rows] = values
        return p

    faults = [(m["fault"], tuple(m["lost"]), sg.TRAINER.unpack(m["nets"])) for m in M["faults"]]
    tables = lambda lost: [table(X, k, lost, G.OUTAGE) for k in (None, kp)]

    # 1. choose on 2001-2009, every hour predicted by models that did not see its year
    practice = [h for h in starts if year[h] <= G.TRAIN_LAST and np.isin(np.arange(h - H, h), early).any()]
    if len(practice) < 10:
        raise RuntimeError("Too few storms before 2010 to choose a forecast")
    calm = early[~near[early]]
    scores = {name: [] for name in CANDIDATES}
    for q, (fault, lost, _) in enumerate(faults):
        say(f"Choosing the forecast on {G.FIRST_YEAR}-{G.TRAIN_LAST}, fault {q + 1} of {len(faults)}")
        F, part = tables(lost), [np.full(T, np.nan) for _ in range(3)]
        for f in range(3):
            fit, out = early[year[early] % 3 != f], early[year[early] % 3 == f]
            part[0][out] = cnn([new_cnn(fit, lost, 300 + 10 * q + f)], out, lost)
            for j in (0, 1):
                r = some(fit, 400 + f)
                part[1 + j][out] = Trees(500 + f).fit(F[j][r], lowest[r]).predict(F[j][out])
        for name, mix in CANDIDATES.items():
            p = sum(w * x for w, x in zip(mix, part))
            scores[name].append(price(np.array([alarm(p, h) for h in practice]), p[calm]))
    table_ = [{"name": n, "score": float(np.mean(s)), "each": s} for n, s in scores.items()]
    winner = min(table_, key=lambda r: r["score"])["name"]
    mix = CANDIDATES[winner]

    # 2. one test on 2010-2024, exactly like the safety experiment
    storms = [h for h in starts if year[h] > G.TRAIN_LAST and np.isin(np.arange(h - H, h), later).any()]
    folds = [[h for h in storms if (year[h] <= G.FOLD_LAST) == (f == 0)] for f in (0, 1)]
    quiet = later[~near[later]]
    first = year[quiet] <= G.FOLD_LAST

    def test(p):
        a = {h: alarm(p, h) for h in storms}
        limits = [G.limit_for(np.array([a[h] for h in folds[1 - f]]), G.ALPHA) for f in (0, 1)]
        caught = [a[h] <= limits[0 if year[h] <= G.FOLD_LAST else 1] for h in storms]
        v = p[quiet]
        flags = ((v[first] <= limits[0]).sum() + (v[~first] <= limits[1]).sum()) / len(v)
        same = [sum(x > np.quantile(v, s) for x in a.values()) for s in SHARES]
        missed = caught.count(False)
        return {"missed": missed, "n": len(storms), "flags": float(flags), "range": G.interval(missed, len(storms)),
                "verdict": G.verdict(missed, len(storms), G.ALPHA), "same": same, "price": price(np.array(list(a.values())), v), "caught": caught}

    rows, agree = [], True
    for q, (fault, lost, nets) in enumerate(faults):
        say(f"Testing the winner on {G.TRAIN_LAST + 1}-{G.LAST_YEAR}, fault {q + 1} of {len(faults)}")
        c = cnn(nets, later, lost)
        F = tables(lost)
        r = some(early, 600)
        extra = [np.mean([Trees(700 + s).fit(F[j][r], lowest[r]).predict(F[j][later]) for s in range(2)], 0) if mix[1 + j] else 0 for j in (0, 1)]
        before, after = test(blank(later, c)), test(blank(later, mix[0] * c + mix[1] * extra[0] + mix[2] * extra[1]))
        agree &= before["missed"] == old["results"][q]["full"]["missed"]
        up = sum(b and not a for a, b in zip(before["caught"], after["caught"]))
        down = sum(a and not b for a, b in zip(before["caught"], after["caught"]))
        for z in (before, after):
            z.pop("caught")
        rows.append({"fault": fault, "before": before, "after": after, "gained": up, "lost": down})
    return {"candidates": table_, "winner": winner, "changed": winner != next(iter(CANDIDATES)), "practice": len(practice), "storms": len(storms),
            "rows": rows, "shares": SHARES, "alpha": G.ALPHA, "agree": bool(agree), "years": [G.FIRST_YEAR, G.TRAIN_LAST, G.LAST_YEAR]}


def check(sg):
    r = np.random.default_rng(3)
    F = r.normal(size=(3000, 4))
    y = 10 * (F[:, 1] > .3) + 5 * (F[:, 2] > 0) * (F[:, 1] > .3)
    err = float(np.sqrt(np.mean((Trees(1).fit(F[:2000], y[:2000]).predict(F[2000:]) - y[2000:]) ** 2)))
    kp = np.repeat([1.0, 5.0, 9.0], 3)
    X = np.abs(r.normal(size=(80, 5))) + 1
    Z, K = X.copy(), np.repeat(np.arange(27.), 3)[:80]
    Z[41:] += 50                                              # change the future
    a, b = (table(q, K, (), 12)[:41] for q in (X, Z))
    Y = X.copy()
    Y[29:41, 2] += 50                                         # change only hours that a lost Bz sensor could not send
    c, d = (table(q, K, (2,), 12)[40] for q in (X, Y))
    return [["The boosted trees learn a known rule", err < 1.2],
            ["Kp is used only after its 3-hour block has ended", list(finished_kp(kp)[2:9]) == [1, 1, 1, 5, 5, 5, 9]],
            ["The improved guard uses no future data", bool(np.array_equal(a, b))],
            ["The improved guard ignores a silent sensor", bool(np.array_equal(c, d))]]


if __name__ == "__main__":
    from _run_alone import run
    run(__file__)
