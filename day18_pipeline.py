import csv
from pathlib import Path

OUT_CSV = Path("day18_results.csv")

def safe_float(val):
    try:
        return float(val)
    except (TypeError, ValueError):
        return None

def run_day18_pipeline():
    raw_samples = [
        {"id": "S1", "solar_wind": "410.0", "imf_bz": "-2.5"},
        {"id": "S2", "solar_wind": "740.0", "imf_bz": "-14.0"},
        {"id": "S3", "solar_wind": "abc", "imf_bz": "-5.0"},
        {"id": "S4", "solar_wind": "580.0", "imf_bz": None},
    ]

    processed = []
    for item in raw_samples:
        w = safe_float(item["solar_wind"])
        bz = safe_float(item["imf_bz"])
        if w is None or bz is None or w < 0 or w > 3000:
            status = "REJECTED"
            risk = 0.0
        else:
            status = "VALID"
            risk = round(min(100.0, max(0.0, (w - 300.0) / 10.0) + max(0.0, abs(min(0.0, bz)) * 2.5)), 2)

        processed.append({
            "sample_id": item["id"],
            "status": status,
            "solar_wind": w,
            "imf_bz": bz,
            "risk_score": risk
        })

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["sample_id", "status", "solar_wind", "imf_bz", "risk_score"])
        writer.writeheader()
        writer.writerows(processed)

    print(f"Day 18 Pipeline Completed: {len(processed)} samples processed -> {OUT_CSV}")

if __name__ == "__main__":
    run_day18_pipeline()