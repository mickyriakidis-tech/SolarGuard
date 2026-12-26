from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

INV_CSV = OUTPUT_DIR / "day68_integration_inventory_2.csv"
RES_CSV = OUTPUT_DIR / "day68_integration_results_2.csv"
OUTPUT_REPORT = OUTPUT_DIR / "day68_integration_report_2.txt"

SUBSYSTEMS = [
    ("NOAA Data Pipeline", "experiments/day60_noaa_provider.py"),
    ("Data Validation", "experiments/day62_telemetry_backend.py"),
    ("DBM Physics Model", "experiments/space_weather_physics.py"),
    ("CME Scenario Analysis", "experiments/day63_historical_processing.py"),
    ("Spacecraft Digital Twin", "experiments/day65_digital_twin_integration.py"),
    ("Resource Simulation", "experiments/multi_spacecraft_simulation.py"),
    ("Hybrid Risk Assessment", "experiments/day64_forecast_risk.py"),
    ("Decision Confidence Gate", "experiments/day66_decision_gate.py"),
    ("Streamlit Dashboard", "dashboard/app.py"),
]

def evaluate_confidence_gate(quality: float, uncertainty: float, risk: float) -> dict:
    if quality < 0.60:
        return {"confidence": "INVALID", "decision": "DEFER_TO_HUMAN", "human_review": True}
    if uncertainty > 0.35:
        return {"confidence": "LOW", "decision": "DEFER_TO_HUMAN", "human_review": True}
    if uncertainty > 0.20:
        return {"confidence": "MEDIUM", "decision": "LIMITED_WITH_CAVEATS", "human_review": True}
    return {
        "confidence": "HIGH",
        "decision": "PROTECTIVE" if risk >= 70.0 else ("LIMITED" if risk >= 35.0 else "NORMAL"),
        "human_review": risk >= 70.0
    }

def run_day68_validation():
    inv_rows = []
    for name, rel_path in SUBSYSTEMS:
        exists = (PROJECT_DIR / rel_path).exists()
        inv_rows.append({"subsystem": name, "expected_path": rel_path, "exists": exists, "status": "PRESENT" if exists else "MISSING"})
    pd.DataFrame(inv_rows).to_csv(INV_CSV, index=False)

    gate_cases = [
        ("CASE_HIGH", 0.96, 0.08, 75.0, "HIGH", False),
        ("CASE_MEDIUM", 0.90, 0.28, 50.0, "MEDIUM", True),
        ("CASE_LOW", 0.85, 0.44, 75.0, "LOW", True),
        ("CASE_INVALID", 0.30, 0.10, 75.0, "INVALID", True),
    ]
    res_rows = []
    for cid, q, u, r, exp_conf, exp_rev in gate_cases:
        out = evaluate_confidence_gate(q, u, r)
        passed = (out["confidence"] == exp_conf) and (out["human_review"] == exp_rev)
        res_rows.append({
            "test_case": cid, "quality": q, "uncertainty": u, "risk_score": r,
            "expected_confidence": exp_conf, "actual_confidence": out["confidence"],
            "decision": out["decision"], "human_review": out["human_review"],
            "status": "PASS" if passed else "FAIL"
        })
    pd.DataFrame(res_rows).to_csv(RES_CSV, index=False)

    present_cnt = sum(1 for x in inv_rows if x["exists"])
    pass_cnt = sum(1 for x in res_rows if x["status"] == "PASS")
    report = [
        "=== DAY 68: FINAL SYSTEM INTEGRATION VALIDATION REPORT ===",
        f"Executed (UTC): {datetime.now(timezone.utc).isoformat()}",
        f"1. Subsystems Inventory: {present_cnt}/{len(inv_rows)} modules located",
        f"2. Confidence Gate Abstention & Routing Tests: {pass_cnt}/{len(res_rows)} PASSED"
    ]
    with open(OUTPUT_REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(report))

    print(f"Day 68 Completed: Modules={present_cnt}/{len(inv_rows)} | Gate Tests={pass_cnt}/{len(res_rows)} PASS")

if __name__ == "__main__":
    run_day68_validation()