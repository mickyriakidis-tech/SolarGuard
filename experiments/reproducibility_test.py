import csv
import platform
import random
import sys
from pathlib import Path

DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUT_CSV = DATA_DIR / "reproducibility_results_2.csv"

SEED = 42
CODE_VERSION = "SolarGuard_2.0_v55"

def run_pipeline_batch(seed_val: int) -> list[dict]:
    random.seed(seed_val)
    batch_results = []
    for i in range(1, 101):
        wind = round(random.uniform(300.0, 900.0), 2)
        bz = round(random.uniform(-20.0, 5.0), 2)
        quality = round(random.uniform(0.50, 1.00), 2)
        uncertainty = round(random.uniform(0.05, 0.45), 2)

        # Εκπαιδευτικός δείκτης κινδύνου (0-100)
        risk_score = round(min(100.0, max(0.0, (wind - 300.0) / 10.0) + max(0.0, abs(min(0.0, bz)) * 2.5)), 2)

        if quality < 0.60 or uncertainty > 0.35:
            decision = "LIMITED"
            human_review = True
        elif risk_score >= 70.0:
            decision = "PROTECTIVE"
            human_review = True
        elif risk_score >= 35.0:
            decision = "LIMITED"
            human_review = False
        else:
            decision = "NORMAL"
            human_review = False

        batch_results.append({
            "scenario_id": f"REP_SYN_{i:03d}",
            "seed": seed_val,
            "code_version": CODE_VERSION,
            "python_version": platform.python_version(),
            "solar_wind": wind,
            "imf_bz": bz,
            "data_quality": quality,
            "uncertainty": uncertainty,
            "risk_score": risk_score,
            "decision": decision,
            "human_review": human_review
        })
    return batch_results

def run_reproducibility_validation():
    run_1 = run_pipeline_batch(SEED)
    run_2 = run_pipeline_batch(SEED)

    # Έλεγχος ταύτισης όλων των σεναρίων, scores και αποφάσεων
    differences = 0
    for r1, r2 in zip(run_1, run_2):
        if r1 != r2:
            differences += 1

    assert differences == 0, f"Reproducibility check failed! Found {differences} differences."

    # Υπολογισμός βασικών μετρικών
    mean_risk = sum(r["risk_score"] for r in run_1) / len(run_1)
    review_rate = (sum(1 for r in run_1 if r["human_review"]) / len(run_1)) * 100.0

    output_rows = []
    for r1, r2 in zip(run_1, run_2):
        row = dict(r1)
        row["run2_risk_score"] = r2["risk_score"]
        row["run2_decision"] = r2["decision"]
        row["identical_match"] = (r1 == r2)
        output_rows.append(row)

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(output_rows[0].keys()))
        writer.writeheader()
        writer.writerows(output_rows)

    print(f"Day 55 Reproducibility Test PASSED (100/100 exact matches, differences={differences}).")
    print(f"Mean Educational Risk Score: {mean_risk:.2f} | Human Review Rate: {review_rate:.1f}% | Saved to {OUT_CSV}")

if __name__ == "__main__":
    run_reproducibility_validation()