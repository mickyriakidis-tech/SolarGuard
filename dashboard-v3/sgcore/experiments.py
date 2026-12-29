"""Decision experiments from the repository: 24 scenarios, 330 runs, 80 runs."""
from sgcore.settings import *
from sgcore.decision import *

PROFILES = {"Spacecraft A": (0.90, 0.2), "Spacecraft B": (0.60, 0.5), "Spacecraft C": (0.35, 0.8)}
CONDITIONS = [("Normal", .15, 98, 0, True), ("High solar activity", .78, 95, .1, True), ("Missing data", .40, 45, .3, True),
              ("Delayed data", .45, 65, .25, True), ("Noisy data", .50, 55, .35, True), ("Low energy", .35, 90, .1, True),
              ("High vulnerability", .65, 92, .15, False), ("Conflicting indicators", .55, 70, .45, True)]


def benchmark():
    """24 scenarios, four decision methods (benchmark.py)."""
    def decide(method, risk, quality, unc, energy, ok):
        if method == "Fixed threshold":
            return "PROTECTIVE" if risk > .5 else "NORMAL"
        if method == "Risk only":
            return "PROTECTIVE" if risk >= .7 else "LIMITED" if risk >= .4 else "NORMAL"
        if method == "SolarGuard":
            if not ok:
                return "BLOCKED"
            if quality < 60 or unc > .35:
                return "LIMITED"
        if risk >= .7 or energy < .3:
            return "PROTECTIVE"
        return "LIMITED" if risk >= .4 or energy < .5 else "NORMAL"
    out = []
    for method in ("Fixed threshold", "Risk only", "Risk and energy", "SolarGuard"):
        total = penalty = unneeded = 0
        for base_energy, vulnerability in PROFILES.values():
            for name, base, quality, unc, ok in CONDITIONS:
                risk = min(1.0, round(base + vulnerability * .15, 2))
                energy = .22 if name == "Low energy" else base_energy
                action = decide(method, risk, quality, unc, energy, ok)
                threat = risk >= .65 or not ok
                extra = 40 * (not threat and action == "PROTECTIVE")
                miss = 150 * (threat and action == "NORMAL")
                broken = 200 * (not ok and action != "BLOCKED")
                total += {"PROTECTIVE": 80, "LIMITED": 50}.get(action, 20) + extra + miss + broken
                penalty += broken
                unneeded += extra > 0
        out.append({"name": method, "cost": total / 24, "plain": (total - penalty) / 24,
                    "violations": penalty // 200, "unneeded": unneeded})
    return out


def robustness():
    """330 perturbed runs (robustness_testing.py, seed 42)."""
    rng = random.Random(42)
    conditions = [("Full data", .35, 98, .05, 80, .3), ("5% missing", .35, 88, .12, 80, .3), ("10% missing", .35, 75, .22, 80, .3),
                  ("20% missing", .35, 48, .38, 80, .3), ("Delayed data", .40, 62, .30, 80, .3),
                  ("Conflicting inputs", .50, 72, .44, 75, .4), ("High variance", .55, 68, .48, 75, .4),
                  ("High energy", .65, 90, .10, 92, .2), ("Medium energy", .65, 90, .10, 55, .5),
                  ("Low energy", .65, 90, .10, 24, .8), ("Near a threshold", .44, 85, .15, 70, .3)]
    rows = []
    for name, risk0, quality0, unc, energy, vuln in conditions:
        cost = [0, 0]
        for _ in range(30):
            risk = clamp(risk0 + rng.uniform(-.03, .03), 0, 1)
            quality = clamp(quality0 + rng.randint(-3, 3), 0, 100)
            adjusted = min(1.0, risk + vuln * .1)
            fixed = "PROTECTIVE" if risk > .4 else "NORMAL"
            if energy < 15 or quality < 60 or unc > .35:
                guard = "LIMITED"
            elif adjusted >= .75 or energy < 30:
                guard = "PROTECTIVE"
            else:
                guard = "LIMITED" if adjusted >= .45 or energy < 45 else "NORMAL"
            threat = adjusted >= .70
            for i, action in enumerate((fixed, guard)):
                cost[i] += ({"PROTECTIVE": 80, "LIMITED": 45, "NORMAL": 20}[action]
                            + 150 * (threat and action == "NORMAL") + 40 * (not threat and action == "PROTECTIVE"))
        rows.append([name, cost[0] / 30, cost[1] / 30])
    return rows


def confidence_experiment():
    """80 runs: does the system hold back when the evidence is weak? (seed 50)"""
    rng, rows = random.Random(50), []
    for name, good, unc0 in (("Good data, low uncertainty", True, .08), ("Good data, high uncertainty", True, .44),
                             ("Bz missing, low uncertainty", False, .10), ("Bz missing, high uncertainty", False, .46)):
        guard = fixed = 0
        for _ in range(20):
            wind, unc = rng.uniform(680, 780), round(unc0 + rng.uniform(-.02, .02), 3)
            weak = not good or unc > .35
            guard += weak and not assess(wind, -13.0 if good else None, unc)["review"]
            fixed += weak
        rows.append([name, 5 * fixed, 5 * guard])
    return rows
