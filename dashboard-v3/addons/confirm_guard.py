"""
ADDITION 14: the confirmation test, on storms that no forecast has seen
Data file: solarguard_data/addons/confirm_guard.json

QUESTION
  Is the improved guard really better, or was it lucky on the 44 storms of 2010-2024?

RULES (fixed before looking at any result)
  Storms    1964-2000 and 2025 until today. None of these years was used to train a model,
            to choose a forecast or to set a limit.
  Models    the same two forecasts as in "Improved guard", trained on 2001-2009.
  Limits    set once from 2010-2024 and then frozen, in two ways:
              promise   at most 10% of storms missed (conformal risk control)
              budget    warnings in 1% of the quiet hours
  Main test the price of a storm: the share of quiet hours that must be flagged to catch it,
            capped at 20%, averaged over the five faults. It needs no limit, so a strict or a
            loose limit cannot decide the result. Both forecasts are compared storm by storm
            with a sign-flip test, which counts every storm once, not five times.
  Confirmed only if the new price is lower with p < 0.05 AND the new guard does not clearly
            break its 10% promise for any fault. Everything else is "not confirmed".
The test runs once. All faults and all periods are reported.
Run it alone:  python addons/confirm_guard.py
"""
import json
import math
import time

import numpy as np

TITLE = "Confirmation test"
REFRESH = None
VERSION = 1
PERIODS = (("1964-1994", 1964, 1994), ("1995-2000", 1995, 2000), ("2025 until now", 2025, None))
BUDGET, CAP, FLIPS = .01, .2, 20000


def sign_flip(d, seed=1):
    """Two-sided p value: how often would random signs give a mean difference this large?"""
    d = np.asarray(d, float)
    if not len(d) or not np.any(d):
        return 1.0
    rng, real, hits = np.random.default_rng(seed), abs(d.sum()), 0
    for _ in range(FLIPS // 1000):
        hits += int((np.abs(rng.choice([-1.0, 1.0], (1000, len(d))) @ d) >= real - 1e-12).sum())
    return (hits + 1) / (FLIPS + 1)


def decide(old_price, new_price, p, verdicts):
    if new_price < old_price and p < .05 and "Broken" not in verdicts:
        return "Confirmed"
    if new_price > old_price and p < .05:
        return "Worse"
    return "Not confirmed"


def build(sg):
    entry = sg.ADDONS.state.get("confirm_guard", {})
    say = lambda text: entry.update(status=text)
    say("Waiting for the improved guard")
    path = sg.ADDONS.data_dir / "safe_models.json"
    for _ in range(1440):
        G, B = (sg.ADDONS.modules.get(n) for n in ("safe_gate", "better_guard"))
        old = sg.ADDONS.data("better_guard")
        if G and B and old and path.exists() and not sg.TRAINER.busy:
            break
        time.sleep(5)
    else:
        raise RuntimeError("Needs the finished test of the improved guard")
    if not old["changed"]:
        raise RuntimeError("There is no new forecast to confirm")
    M, mix = json.loads(path.read_text(encoding="utf-8")), B.CANDIDATES[old["winner"]]
    mu, sd, W, H = np.array(M["mu"]), np.array(M["sd"]), sg.WINDOW, G.WARN
    today, absent = sg.datetime.now(sg.timezone.utc).year, []

    def load(first, last, needed):
        """One unbroken stretch of years."""
        parts, years = [], []
        for y in range(first, last + 1):
            say(f"Reading NASA data, {y}")
            try:
                part = sg.load_omni((y,))
            except Exception as error:
                if needed or (isinstance(error, OSError) and y < today):
                    raise RuntimeError(f"The NASA OMNI file for {y} could not be downloaded") from None
                absent.append(y)                              # a year without usable solar wind stays a gap
                n = 24 * (366 if y % 4 == 0 else 365)
                part = {k: np.full(n, np.nan) for k in sg.OMNI_WORDS}
            parts.append(part)
            years.append(np.full(len(part["v"]), y))
        raw = {k: np.concatenate([p[k] for p in parts]) for k in (*sg.FEATURES, "kp")}
        X = np.stack([G.carry_forward(raw[k]) for k in sg.FEATURES], 1)
        dst, T = raw["dst"], len(X)
        full = np.convolve(~np.isnan(X).any(1), np.ones(W), "full")[:T] == W
        lowest = np.min(np.stack([np.append(dst[h:], np.full(h, np.nan)) for h in range(1, H + 1)]), 0)
        idx = np.arange(W, T - H)
        idx = idx[full[idx] & ~np.isnan(lowest[idx])]
        known = np.zeros(T, bool)
        known[idx] = True
        year = np.concatenate(years)
        near = (lowest <= G.STORM) | (dst <= G.STORM)
        starts = [h for h in G.storms_in(dst) if h > W]
        return {"X": X, "kp": G.carry_forward(raw["kp"]), "dst": dst, "year": year, "lowest": lowest, "idx": idx, "near": near, "all": starts,
                "storms": [h for h in starts if known[h - H:h].any()]}

    def cnn(S, nets, rows, lost):
        out = []
        for s in range(0, len(rows), 20000):
            w = np.stack([(S["X"][rows[s:s + 20000] - j] - mu) / sd for j in range(W - 1, -1, -1)], 1)
            w[:, -G.OUTAGE:, list(lost)] = 0
            out.append(np.mean([n.predict(w) for n in nets], 0))
        return np.concatenate(out) if out else np.zeros(0)

    known = load(G.FIRST_YEAR, G.LAST_YEAR, True)
    fresh = [load(1964, 2000, False), load(2025, max(today, 2025), False)]
    train = known["idx"][known["year"][known["idx"]] <= G.TRAIN_LAST]
    train = train[(known["lowest"][train] <= -40) | (np.random.default_rng(600).random(len(train)) < .2)]

    def score(S, rows, storms, forecast):
        """The strongest alarm in the 6 hours before each storm, and the forecasts in quiet hours."""
        p = np.full(len(S["X"]), np.nan)
        p[rows] = forecast
        return np.array([np.nanmin(p[h - H:h]) for h in storms]), p[rows[~S["near"][rows]]]

    recent = known["idx"][known["year"][known["idx"]] > G.TRAIN_LAST]
    recent_storms = [h for h in known["storms"] if known["year"][h] > G.TRAIN_LAST and np.isin(np.arange(h - H, h), recent).any()]
    fold = np.array([known["year"][h] <= G.FOLD_LAST for h in recent_storms])
    rows, prices, agree = [], {"before": [], "after": []}, True
    period = np.array([next(i for i, (_, a, b) in enumerate(PERIODS) if a <= S["year"][h] <= (b or 9999)) for S in fresh for h in S["storms"]])
    if len(period) < 20:
        raise RuntimeError("Too few unseen storms were found")
    split = {name: {"storms": int((period == i).sum()), "before": 0, "after": 0} for i, (name, _, _) in enumerate(PERIODS)}
    for q, m in enumerate(M["faults"]):
        lost, nets = tuple(m["lost"]), sg.TRAINER.unpack(m["nets"])
        say(f"Training the frozen models again, fault {q + 1} of {len(M['faults'])}")
        kinds = [j for j in (0, 1) if mix[1 + j]]
        tables = lambda S: {j: B.table(S["X"], S["kp"] if j else None, lost, G.OUTAGE) for j in kinds}
        F = tables(known)
        trees = {j: [B.Trees(700 + s).fit(F[j][train], known["lowest"][train]) for s in range(2)] for j in kinds}

        def both(S, F, idx):
            c = cnn(S, nets, idx, lost)
            return {"before": c, "after": mix[0] * c + sum(mix[1 + j] * np.mean([t.predict(F[j][idx]) for t in trees[j]], 0) for j in kinds)}
        past = {k: score(known, recent, recent_storms, p) for k, p in both(known, F, recent).items()}
        say(f"Testing on unseen storms, fault {q + 1} of {len(M['faults'])}")
        seen = [(S, both(S, tables(S), S["idx"])) for S in fresh]
        row = {"fault": m["fault"]}
        for k in ("before", "after"):
            a0, q0 = past[k]
            # the models must be the same ones: repeat the earlier test and compare
            l0 = [G.limit_for(a0[fold != g], G.ALPHA) for g in (True, False)]
            agree &= int((a0 > np.where(fold, *l0)).sum()) == old["rows"][q][k]["missed"]
            pieces = [score(S, S["idx"], S["storms"], p[k]) for S, p in seen]
            a, quiet = (np.concatenate([z[i] for z in pieces]) for i in (0, 1))
            promise, budget = G.limit_for(a0, G.ALPHA), float(np.quantile(q0, BUDGET))
            miss = a > promise
            each = np.minimum(np.searchsorted(np.sort(quiet), a, "right") / len(quiet), CAP)
            prices[k].append(each)
            for i, (name, _, _) in enumerate(PERIODS):
                split[name][k] += int(miss[period == i].sum())
            row[k] = {"missed": int(miss.sum()), "flags": float((quiet <= promise).mean()), "range": G.interval(int(miss.sum()), len(a)),
                      "verdict": G.verdict(int(miss.sum()), len(a), G.ALPHA), "budgetMissed": int((a > budget).sum()),
                      "budgetFlags": float((quiet <= budget).mean()), "price": float(each.mean())}
        rows.append(row)
    if not agree:
        raise RuntimeError("The models do not repeat the earlier test, so the confirmation test was stopped")
    x, y = (np.mean(prices[k], 0) for k in ("before", "after"))
    p = sign_flip(x - y)
    return {"rows": rows, "storms": len(period), "found": sum(len(S["all"]) for S in fresh), "hours": int(sum(len(S["idx"]) for S in fresh)),
            "periods": [{"name": k, **v} for k, v in split.items()], "absent": absent, "before": float(x.mean()), "after": float(y.mean()), "p": p,
            "better": int((y < x).sum()), "worse": int((y > x).sum()), "verdict": decide(x.mean(), y.mean(), p, [r["after"]["verdict"] for r in rows]),
            "alpha": G.ALPHA, "budget": BUDGET, "winner": old["winner"]}


def check(sg):
    r = np.random.default_rng(5)
    chance = np.mean([sign_flip(r.normal(size=40), s) < .05 for s in range(200)])
    return [["The confirmation test finds a real difference", sign_flip(np.full(30, .1)) < .001 and sign_flip(np.zeros(9)) == 1],
            [f"Without a difference it is wrong about 5% of the time ({100 * chance:.1f}%)", chance < .11],
            ["It is confirmed only if both rules hold", [decide(2, 1, .01, ["Kept"]), decide(2, 1, .2, ["Kept"]), decide(2, 1, .01, ["Broken"]), decide(1, 2, .01, ["Kept"])]
             == ["Confirmed", "Not confirmed", "Not confirmed", "Worse"]]]


if __name__ == "__main__":
    from _run_alone import run
    run(__file__)
