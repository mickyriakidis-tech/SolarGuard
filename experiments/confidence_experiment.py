import csv
import random
from pathlib import Path
from tests.test_integration import run_integrated_pipeline

DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUT_CSV = DATA_DIR / "confidence_experiment_results.csv"
OUT_CHART = Path("CONFIDENCE_EXPERIMENT_CHARTS.svg")

def create_confidence_chart(summary: dict):
    lines = [
        '<svg xmlns="http://w3.org" width="600" height="270" style="background:#08111F;color:#E5EDF7;font-family:sans-serif">',
        '<text x="20" y="30" fill="#22D3EE" font-size="15" font-weight="bold">Confidence Experiment: SolarGuard vs Baseline (80 Runs)</text>'
    ]
    y = 65
    for label, val in summary.items():
        w = int((val / 100.0) * 260)
        color = "#22C55E" if "SolarGuard" in label else "#EF4444"
        lines.append(f'<text x="20" y="{y+18}" fill="#E5EDF7" font-size="12">{label}</text>')
        lines.append(f'<rect x="270" y="{y}" width="{w}" height="22" fill="{color}" rx="3"/>')
        lines.append(f'<text x="{280+w}" y="{y+18}" fill="{color}" font-size="12">{val:.1f}%</text>')
        y += 45
    lines.append('</svg>')
    with open(OUT_CHART, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

def run_confidence_experiment():
    random.seed(50) # Σταθερό seed αναπαραγωγιμότητας
    categories = [
        ("A_HighQual_LowUnc", True, 0.08),
        ("B_HighQual_HighUnc", True, 0.44),
        ("C_LowQual_LowUnc", False, 0.10),
        ("D_LowQual_HighUnc", False, 0.46),
    ]

    rows = []
    for cat_name, is_high_qual, base_unc in categories:
        for rep in range(1, 21):
            wind = random.uniform(680.0, 780.0)
            bz = -13.0 if is_high_qual else None
            unc = round(base_unc + random.uniform(-0.02, 0.02), 3)

            # Προκαθορισμένο κριτήριο ορθότητας (πριν το πείραμα):
            # Όταν τα δεδομένα είναι ελλιπή (C/D) ή πολύ αβέβαια (B/D), η σωστή ενέργεια είναι αναβολή (LIMITED + Human Review)
            expected_defer = (not is_high_qual) or (unc > 0.35)

            # 1. Baseline (σταθεροί κανόνες: Wind > 650 -> PROTECTIVE, ποτέ Human Review)
            base_decision = "PROTECTIVE" if wind > 650.0 else "NORMAL"
            base_review = False
            base_correct = (base_decision == "PROTECTIVE") if not expected_defer else False
            base_false_conf = expected_defer # Έδωσε σύσταση ενώ τα δεδομένα ήταν ανεπαρκή

            # 2. SolarGuard (με Data Quality & Confidence Gate)
            sg_res = run_integrated_pipeline({"solar_wind": wind, "imf_bz": bz, "uncertainty": unc})
            sg_decision = sg_res["decision"]
            sg_review = sg_res["requires_human_review"]
            sg_correct = (sg_review and sg_decision == "LIMITED") if expected_defer else (sg_decision == "PROTECTIVE")
            sg_false_conf = expected_defer and (not sg_review)

            rows.append({
                "category": cat_name,
                "run": rep,
                "data_quality": sg_res["data_quality"],
                "uncertainty": unc,
                "sg_confidence": sg_res["confidence"],
                "sg_human_review": sg_review,
                "sg_decision": sg_decision,
                "sg_correct": sg_correct,
                "sg_false_confidence": sg_false_conf,
                "base_decision": base_decision,
                "base_correct": base_correct,
                "base_false_confidence": base_false_conf
            })

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    total = len(rows)
    sg_acc = (sum(1 for r in rows if r["sg_correct"]) / total) * 100
    base_acc = (sum(1 for r in rows if r["base_correct"]) / total) * 100
    sg_fc = (sum(1 for r in rows if r["sg_false_confidence"]) / total) * 100
    base_fc = (sum(1 for r in rows if r["base_false_confidence"]) / total) * 100

    create_confidence_chart({
        "SolarGuard Correct Rate": sg_acc,
        "Baseline Correct Rate": base_acc,
        "SolarGuard False Confidence": sg_fc,
        "Baseline False Confidence": base_fc
    })
    print(f"Day 50 Completed: SG Correct={sg_acc:.1f}% vs Baseline={base_acc:.1f}% | Saved to {OUT_CSV}")

if __name__ == "__main__":
    run_confidence_experiment()