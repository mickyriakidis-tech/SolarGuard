"""
ADDITION 5: storm damage in the Digital Twin
Data file: solarguard_data/addons/storm_damage.json

Your twin charges energy for protection but shows no benefit from it. This adds
the missing side: a chance of faults that grows with the storm, and air drag.
Every number in ASSUMPTIONS is hypothetical. Change them and compare.
Run it alone:  python addons/storm_damage.py
"""
import math

import numpy as np

TITLE = "Storm damage model"
REFRESH = None
VERSION = 1
ASSUMPTIONS = {
    "fault_quiet": 0.002,         # chance of a fault per step in Normal mode at Kp 0
    "fault_growth": 0.55,         # the chance grows by exp(0.55 x Kp)
    "fault_max": 0.60,
    "exposure": {"NORMAL": 1.0, "LIMITED": 0.6, "PROTECTIVE": 0.15},     # share of the risk left in each mode
    "fault_energy": 12.0,         # % of battery lost while recovering from one fault
    "fault_loss": 0.04,           # chance that one fault ends the mission
    "science": {"NORMAL": 1.0, "LIMITED": 0.5, "PROTECTIVE": 0.0},       # useful work per step
    "density": 3e-13,             # air density at 550 km in kg/m3, quiet conditions
    "area_mass": 0.022,           # drag coefficient x area / mass, m2/kg
}
POLICIES = [("Follow the gate", ""), ("Always Normal", "NORMAL"), ("Always Limited", "LIMITED"), ("Always Protective", "PROTECTIVE")]


def fault_chance(kp, mode, scale=1.0):
    A = ASSUMPTIONS
    return min(A["fault_max"], A["fault_quiet"] * scale * math.exp(A["fault_growth"] * kp)) * A["exposure"][mode]


def drag_drop(kp, hours=1.0):
    """Metres of altitude lost at 550 km."""
    a = 6928e3
    return ASSUMPTIONS["density"] * (1 + .35 * kp) * ASSUMPTIONS["area_mass"] * math.sqrt(3.986004e14 * a) * 3600 * hours


def simulate(sg, steps, battery, policy, scale=1.0, runs=3000, seed=7):
    """Monte Carlo: many spacecraft with the same weather and different luck."""
    rng = np.random.default_rng(seed)
    energy, alive = np.full(runs, float(battery)), np.ones(runs, bool)
    science, faults, low, mean = np.zeros(runs), np.zeros(runs), np.full(runs, float(battery)), [float(battery)]
    for v, bz, n, bt, unc, kp in steps:
        if policy:
            modes = np.full(runs, policy)
        else:                                       # the gate depends on battery only through the 15% rule
            high = sg.assess(v, bz, unc, 80, n, bt)["mode"]
            modes = np.where(energy < sg.MIN_BATTERY, "LIMITED", high)
        for mode in sg.VALID_ACTIONS:
            here = alive & (modes == mode)
            if not here.any():
                continue
            energy[here] += (0 if mode == "PROTECTIVE" else sg.SOLAR_CHARGE) - sg.CONSUMPTION[mode][0]
            hit = here & (rng.random(runs) < fault_chance(kp, mode, scale))
            faults += hit
            energy[hit] -= ASSUMPTIONS["fault_energy"]
            science[here & ~hit] += ASSUMPTIONS["science"][mode]
            alive[hit & (rng.random(runs) < ASSUMPTIONS["fault_loss"])] = False
        energy = np.clip(energy, 0, 100)
        alive &= energy > 0
        low = np.minimum(low, energy)
        mean.append(float(energy.mean()))
    return {"survive": float(alive.mean()), "faults": float(faults.mean()), "science": float(np.where(alive, science, 0).mean() / len(steps)),
            "energy": mean, "low": float((low < sg.MIN_BATTERY).mean())}


def weather(sg, state, storm):
    if storm:
        return [(v, bz, 10.0, abs(bz) * 1.2 + 2, unc, sg.estimate_kp(v, 10, abs(bz) * .5, bz)) for v, bz, _, unc in sg.STORM]
    D = sg.evaluate(state)
    kp = D["K"] if D["K"] is not None else 4.0        # assumed when it cannot be estimated
    return [(D["v"], D["bz"], D["n"], D["bt"], D["uncertainty"], kp)] * 12


def compare(sg, args):
    state = args.get("state") if isinstance(args.get("state"), dict) else sg.SCENARIOS["storm"]
    storm = bool(args.get("storm"))
    steps = weather(sg, state, storm)
    battery = sg.clamp(sg.number(state.get("batt")) or 86.0, 0, 100)
    out = [{"name": name, **simulate(sg, steps, battery, mode)} for name, mode in POLICIES]
    scales = [.1, .25, .5, 1, 2, 4]
    sweep = [[s, simulate(sg, steps, battery, "", s, 1500)["survive"], simulate(sg, steps, battery, "NORMAL", s, 1500)["survive"],
              simulate(sg, steps, battery, "PROTECTIVE", s, 1500)["survive"]] for s in scales]
    return {"policies": out, "sweep": sweep, "kp": max(q[5] for q in steps), "drop": sum(drag_drop(q[5]) for q in steps),
            "quietDrop": drag_drop(1) * len(steps), "battery": battery}


def build(sg):
    return {"assumptions": ASSUMPTIONS, "storm": compare(sg, {"storm": True}),
            "scenarios": {k: compare(sg, {"state": s}) for k, s in sg.SCENARIOS.items()}}


ACTIONS = {"compare": compare}


def check(sg):
    return [["Protection lowers the chance of a fault", fault_chance(7, "PROTECTIVE") < fault_chance(7, "LIMITED") < fault_chance(7, "NORMAL")],
            ["Air drag grows in a storm", drag_drop(8) > drag_drop(1) > 0]]


if __name__ == "__main__":
    from _run_alone import run
    run(__file__)
