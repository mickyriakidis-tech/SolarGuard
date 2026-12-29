"""Everything the dashboard shows for one set of inputs."""
from sgcore.settings import *
from sgcore.physics import *
from sgcore.decision import *
from sgcore.twin import *
from sgcore.trainer import TRAINER

SCENARIOS = {
    "quiet": {"name": "Quiet Sun", "v": 380, "n": 5, "bz": -1, "bt": 4.8, "dst": -8, "batt": 86, "unc": .05},
    "elevated": {"name": "Elevated wind", "v": 520, "n": 7, "bz": -7, "bt": 9, "dst": -28, "batt": 86, "unc": .10},
    "storm": {"name": "Solar storm", "v": 760, "n": 18, "bz": -15, "bt": 20, "dst": -65, "batt": 82, "unc": .12},
    "sensor": {"name": "Sensor fault", "v": 650, "n": 6, "bz": None, "bt": 11, "dst": -15, "batt": 80, "unc": .42},
    "battery": {"name": "Critical battery", "v": 760, "n": 15, "bz": -14, "bt": 18, "dst": -50, "batt": 12, "unc": .10},
}


def evaluate(state: dict) -> dict:
    g = lambda k: number(state.get(k))
    v, n, bz, bt, by = g("v"), g("n"), g("bz"), g("bt"), g("by")
    dst, unc = g("dst"), clamp(g("unc") if g("unc") is not None else .10, 0, 1)
    battery = clamp(g("batt") if g("batt") is not None else 86.0, 0, 100)
    age = max(0.0, g("age") or 0.0)
    policy = state.get("policy") if state.get("policy") in VALID_ACTIONS else ""
    inputs = {"v": v, "bz": bz, "n": n, "bt": bt, "uncertainty": unc, "age": age}
    A = assess(**inputs, battery=battery)
    if by is None and bt is not None and bz is not None:
        by = math.sqrt(max(bt * bt - bz * bz, 0))
    valid = not A["invalid"]
    P = dynamic_pressure(n, v) if valid and n is not None and v is not None else None
    coupling = valid and v is not None and bz is not None and by is not None
    kp = in_range(state.get("kp"), 0, 9)
    K = kp if kp is not None else estimate_kp(v, n, by, bz) if coupling and n is not None else None
    D = {**A, "conf": A["confidence"], "v": v, "n": n, "bz": bz, "bt": bt, "dst": dst, "batt": battery, "age": age,
         "level": None if A["risk"] is None else "HIGH" if A["risk"] >= 70 else "MEDIUM" if A["risk"] >= 35 else "LOW",
         "P": P, "K": K, "kpMeasured": kp is not None, "newell": newell_index(v, by, bz) if coupling else None,
         "E": v * max(-bz, 0) * 1e-3 if valid and v is not None and bz is not None else None,
         "comp": 25 * (4 - len(A["missing"])), "F": None, "dbm": None, "sens": [], "heat": []}
    D["r0"] = ((10.22 + 1.29 * math.tanh(.184 * (bz + 8.14))) * P ** (-1 / 6.6)) if P and bz is not None else None
    if P and bz is not None and dst is not None:
        a, b = dst_forecast(v, n, bz, dst)
        z = TRAINER.results["z"] if TRAINER.results else 2.3
        half, widest = [0.0], 0.0
        for i in range(1, 25):
            widest = max(widest, abs(a[i] - b[i]) / 2)
            half.append(z * (3 + widest) * math.sqrt(max(i, 3) / 3))
        D["F"] = {"A": a, "B": b, "mean": [(p + q) / 2 for p, q in zip(a, b)], "half": half}
    if v is not None and valid:
        D["dbm"] = dbm_report(clamp(g("cme") or 1000.0, 300, 3000), v)
    if A["risk"] is not None:
        now = A["risk"]
        for label, dv, db in (("Speed +100 km/s", 100, 0), ("Speed −100 km/s", -100, 0), ("Bz 5 nT more southward", 0, -5),
                              ("Bz 5 nT less southward", 0, 5)):
            D["sens"].append([label, sum(risk_parts(v + dv, bz + db)) - now])
    D["heat"] = [[round(sum(risk_parts(x, y))) for x in range(300, 861, 80)] for y in (4, 0, -4, -8, -12, -16, -20)]
    D["twin"] = simulate_twin(inputs, battery, policy)
    D["twinNormal"] = simulate_twin(inputs, battery, "NORMAL")
    D["meta"] = [[label, *meta_route(A["quality"], A["uncertainty"], task)] for label, task in
                 (("CME travel time", "cme"), ("24-hour pattern", "pattern"), ("Explanation", "explain"), ("Decision", "decide"))]
    return D
