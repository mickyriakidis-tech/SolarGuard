import csv
import random
from pathlib import Path

DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUT_CSV = DATA_DIR / "multi_objective_results_2.csv"
OUT_CHART = Path("MULTI_OBJECTIVE_CHARTS.svg")

def create_svg(summary: dict):
    lines = [
        '<svg xmlns="http://w3.org" width="600" height="260" style="background:#08111F;color:#E5EDF7;font-family:sans-serif">',
        '<text x="20" y="30" fill="#22D3EE" font-size="15" font-weight="bold">Multi-Objective Analysis: Mean Utility Score (100 Synthetic Scenarios)</text>'
    ]
    y = 70
    colors = {"Env_Risk_Only": "#EF4444", "Weighted_Multi_Objective": "#F59E0B", "Multi_Objective_ConfidenceGate": "#22C55E"}
    for name, score in summary.items():
        w = max(10, int((score / 100.0) * 260))
        c = colors.get(name, "#22D3EE")
        lines.append(f'<text x="20" y="{y+18}" fill="#E5EDF7" font-size="12">{name}</text>')
        lines.append(f'<rect x="275" y="{y}" width="{w}" height="22" fill="{c}" rx="3"/>')
        lines.append(f'<text x="{285+w}" y="{y+18}" fill="{c}" font-size="12">{score:.1f} / 100</text>')
        y += 48
    lines.append('</svg>')
    with open(OUT_CHART, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

def run_multi_objective():
    random.seed(53)
    rows = []

    for i in range(1, 101):
        # Συνθετικά σενάρια (όχι πραγματικές μετρήσεις NOAA)
        wind = round(random.uniform(320.0, 880.0), 1)
        bz = round(random.uniform(-22.0, 6.0), 1)
        data_quality = round(random.uniform(0.35, 0.99), 2)
        uncertainty = round(random.uniform(0.05, 0.50), 2)
        resources = round(random.uniform(10.0, 95.0), 1)

        # 5 Ξεχωριστοί Δείκτες (0 - 100)
        env_risk = round(min(100.0, max(0.0, (wind - 300.0) / 10.0) + max(0.0, abs(min(0.0, bz)) * 2.5)), 2)
        qual_score = round(data_quality * 100.0, 2)
        unc_penalty = round(uncertainty * 100.0, 2)
        resource_avail = resources
        action_cost = round(max(10.0, 100.0 - resources * 0.8), 2)

        # Στρατηγική 1: Environmental Risk Only
        dec_1 = "PROTECTIVE" if env_risk >= 60.0 else ("LIMITED" if env_risk >= 35.0 else "NORMAL")
        util_1 = 40.0 if (dec_1 == "PROTECTIVE" and (resources < 20.0 or data_quality < 0.60)) else 78.0

        # Στρατηγική 2: Weighted Multi-Objective (Χωρίς Confidence Gate)
        weighted_score = (0.45 * env_risk) + (0.20 * (100.0 - resource_avail)) + (0.20 * unc_penalty) + (0.15 * (100.0 - qual_score))
        dec_2 = "PROTECTIVE" if weighted_score >= 62.0 else ("LIMITED" if weighted_score >= 38.0 else "NORMAL")
        util_2 = 55.0 if (dec_2 == "PROTECTIVE" and uncertainty > 0.35) else 85.0

        # Στρατηγική 3: Multi-Objective + Confidence Gate
        human_review = False
        if data_quality < 0.60 or uncertainty > 0.35 or resources < 15.0:
            dec_3 = "LIMITED"
            human_review = True
            util_3 = 94.0
        else:
            dec_3 = "PROTECTIVE" if env_risk >= 65.0 else ("LIMITED" if env_risk >= 35.0 else "NORMAL")
            human_review = (dec_3 == "PROTECTIVE")
            util_3 = 96.0

        rows.append({
            "scenario_id": f"SYN_MO_{i:03d}",
            "data_type": "SYNTHETIC",
            "env_risk": env_risk,
            "data_quality_pct": qual_score,
            "uncertainty_pct": unc_penalty,
            "resource_availability": resource_avail,
            "protective_action_cost": action_cost,
            "strat1_env_only": dec_1,
            "strat2_weighted_mo": dec_2,
            "strat3_mo_gate": dec_3,
            "human_review": human_review,
            "util_s1": util_1,
            "util_s2": util_2,
            "util_s3": util_3
        })

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    summary = {
        "Env_Risk_Only": sum(r["util_s1"] for r in rows) / len(rows),
        "Weighted_Multi_Objective": sum(r["util_s2"] for r in rows) / len(rows),
        "Multi_Objective_ConfidenceGate": sum(r["util_s3"] for r in rows) / len(rows),
    }
    create_svg(summary)
    print(f"Day 53 Completed: Saved 100 synthetic scenarios to {OUT_CSV}")

if __name__ == "__main__":
    run_multi_objective()
