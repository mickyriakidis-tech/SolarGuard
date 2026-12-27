import csv
import time
from pathlib import Path

DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUT_CSV = DATA_DIR / "adaptive_strategy_results.csv"
OUT_CHART = Path("ADAPTIVE_STRATEGY_COMPARISON.svg")

def evaluate_strategy(strategy: str, wind: float, bz: float | None, quality: float, uncertainty: float, energy: float) -> dict:
    t0 = time.perf_counter()

    # Υπολογισμός βασικού δείκτη κινδύνου (0-100)
    w_val = wind if wind is not None else 400.0
    b_val = bz if bz is not None else 0.0
    risk = min(100.0, max(0.0, (w_val - 300.0) / 10.0) + max(0.0, abs(min(0.0, b_val)) * 2.5))

    human_review = False
    violation = False

    if strategy == "Strategy_A_Fixed":
        # Σταθερά όρια χωρίς προσαρμογή σε πόρους, ποιότητα ή αβεβαιότητα
        decision = "PROTECTIVE" if risk >= 55.0 else ("LIMITED" if risk >= 35.0 else "NORMAL")
        if decision == "PROTECTIVE" and energy < 20.0:
            violation = True

    elif strategy == "Strategy_B_Adaptive":
        # Προσαρμοστικά όρια ανάλογα με τους πόρους (energy), αλλά ΧΩΡΙΣ Confidence Gate
        threshold = 75.0 if energy < 30.0 else 55.0
        decision = "PROTECTIVE" if risk >= threshold else ("LIMITED" if risk >= 35.0 else "NORMAL")
        if decision == "PROTECTIVE" and energy < 15.0:
            violation = True

    else: # Strategy_C_Adaptive_ConfidenceGate
        # Προσαρμοστικά όρια + Confidence Gate (ποιότητα & αβεβαιότητα)
        if quality < 0.60 or uncertainty > 0.35 or bz is None:
            decision = "LIMITED"
            human_review = True
        else:
            threshold = 75.0 if energy < 30.0 else 65.0
            if energy < 15.0:
                decision = "LIMITED"
                human_review = True
            elif risk >= threshold:
                decision = "PROTECTIVE"
                human_review = True
            elif risk >= 35.0:
                decision = "LIMITED"
            else:
                decision = "NORMAL"

    latency_ms = round((time.perf_counter() - t0) * 1000, 4)
    return {"decision": decision, "human_review": human_review, "latency_ms": latency_ms, "violation": violation}

def create_chart(stats: dict):
    lines = [
        '<svg xmlns="http://w3.org" width="600" height="250" style="background:#08111F;color:#E5EDF7;font-family:sans-serif">',
        '<text x="20" y="30" fill="#22D3EE" font-size="15" font-weight="bold">Adaptive Decision Testing: False Recommendation Rate (%)</text>'
    ]
    y = 65
    colors = {"Strategy_A_Fixed": "#EF4444", "Strategy_B_Adaptive": "#F59E0B", "Strategy_C_Adaptive_ConfidenceGate": "#22C55E"}
    for strat, rate in stats.items():
        w = max(8, int((rate / 100.0) * 240))
        c = colors.get(strat, "#22D3EE")
        lines.append(f'<text x="20" y="{y+18}" fill="#E5EDF7" font-size="12">{strat}</text>')
        lines.append(f'<rect x="280" y="{y}" width="{w}" height="22" fill="{c}" rx="3"/>')
        lines.append(f'<text x="{290+w}" y="{y+18}" fill="{c}" font-size="12">{rate:.1f}%</text>')
        y += 45
    lines.append('</svg>')
    with open(OUT_CHART, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

def run_adaptive_experiment():
    scenarios = [
        ("1_Normal_Conditions", 380.0, -2.0, 0.96, 0.05, 85.0, "NORMAL"),
        ("2_Increased_Solar_Wind", 760.0, -10.0, 0.94, 0.10, 85.0, "PROTECTIVE"),
        ("3_Strong_Negative_Bz", 540.0, -18.0, 0.92, 0.12, 25.0, "LIMITED"),
        ("4_Reduced_Data_Quality", 680.0, None, 0.30, 0.15, 85.0, "LIMITED"),
        ("5_High_Uncertainty", 720.0, -12.0, 0.90, 0.45, 85.0, "LIMITED"),
        ("6_Conflicting_Measurements", 780.0, 4.0, 0.55, 0.40, 12.0, "LIMITED"),
    ]

    strategies = ["Strategy_A_Fixed", "Strategy_B_Adaptive", "Strategy_C_Adaptive_ConfidenceGate"]
    rows = []

    for strat in strategies:
        for sc_name, w, bz, q, u, eng, expected_dec in scenarios:
            # Έλεγχος Decision Consistency με μικρή διαταραχή (+5 km/s)
            r1 = evaluate_strategy(strat, w, bz, q, u, eng)
            r2 = evaluate_strategy(strat, w + 5.0, bz, q, u, eng)
            consistent = (r1["decision"] == r2["decision"])
            false_rec = (r1["decision"] != expected_dec)

            rows.append({
                "strategy": strat,
                "scenario": sc_name,
                "decision": r1["decision"],
                "expected": expected_dec,
                "false_recommendation": false_rec,
                "decision_consistent": consistent,
                "human_review": r1["human_review"],
                "latency_ms": r1["latency_ms"],
                "resource_violation": r1["violation"]
            })

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    false_rates = {}
    for strat in strategies:
        s_rows = [r for r in rows if r["strategy"] == strat]
        fr = (sum(1 for r in s_rows if r["false_recommendation"]) / len(s_rows)) * 100
        false_rates[strat] = fr

    create_chart(false_rates)
    print(f"Day 51 Completed: False Recommendation Rates -> {false_rates}")

if __name__ == "__main__":
    run_adaptive_experiment()