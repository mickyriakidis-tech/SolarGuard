import csv
from pathlib import Path

OUT_VALID = Path("day20_results.csv")
OUT_REJECTED = Path("day20_rejected.csv")

def evaluate_sample(solar_wind: float, imf_bz, uncertainty: float, energy: float) -> dict:
    if imf_bz is None:
        return {
            "risk_score": 0.0,
            "confidence": "INVALID",
            "decision": "LIMITED",
            "requires_human_review": True
        }

    w_risk = min(50.0, max(0.0, (solar_wind - 300.0) / 10.0))
    bz_risk = min(50.0, max(0.0, abs(min(0.0, float(imf_bz))) * 2.5))
    risk_score = round(w_risk + bz_risk, 2)

    if uncertainty > 0.35:
        return {"risk_score": risk_score, "confidence": "LOW", "decision": "LIMITED", "requires_human_review": True}
    if energy < 15.0 and risk_score >= 70.0:
        return {"risk_score": risk_score, "confidence": "HIGH", "decision": "LIMITED", "requires_human_review": True}
    if risk_score >= 70.0:
        return {"risk_score": risk_score, "confidence": "HIGH", "decision": "PROTECTIVE", "requires_human_review": True}
    if risk_score >= 35.0:
        return {"risk_score": risk_score, "confidence": "HIGH", "decision": "LIMITED", "requires_human_review": False}
    return {"risk_score": risk_score, "confidence": "HIGH", "decision": "NORMAL", "requires_human_review": False}

def run_day20_integrated():
    inputs = [
        {"id": "D20_01", "solar_wind": 395.0, "imf_bz": -2.0, "uncertainty": 0.05, "energy": 85.0},
        {"id": "D20_02", "solar_wind": 760.0, "imf_bz": -15.0, "uncertainty": 0.10, "energy": 80.0},
        {"id": "D20_03", "solar_wind": 680.0, "imf_bz": None, "uncertainty": 0.12, "energy": 75.0},
        {"id": "D20_04", "solar_wind": -200.0, "imf_bz": -5.0, "uncertainty": 0.10, "energy": 70.0},
    ]

    valid_rows = []
    rejected_rows = []
    counts = {"NORMAL": 0, "PROTECTIVE": 0, "LIMITED": 0}

    for row in inputs:
        w, bz = row["solar_wind"], row["imf_bz"]
        if not isinstance(w, (int, float)) or w < 0 or w > 3000:
            rejected_rows.append({"id": row["id"], "reason": "Out-of-bounds solar wind"})
            continue

        res = evaluate_sample(w, bz, uncertainty=row["uncertainty"], energy=row["energy"])
        action = res["decision"]
        counts[action] = counts.get(action, 0) + 1

        valid_rows.append({
            "id": row["id"],
            "solar_wind": w,
            "imf_bz": bz,
            "risk_score": res["risk_score"],
            "confidence": res["confidence"],
            "action": action,
            "human_review": res["requires_human_review"]
        })

    if valid_rows:
        with open(OUT_VALID, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(valid_rows[0].keys()))
            writer.writeheader()
            writer.writerows(valid_rows)

    with open(OUT_REJECTED, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "reason"])
        writer.writeheader()
        writer.writerows(rejected_rows)

    print("Day 20 Integrated Pipeline Summary:", counts)

if __name__ == "__main__":
    run_day20_integrated()