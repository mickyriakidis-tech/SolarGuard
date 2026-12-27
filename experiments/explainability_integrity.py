import csv
from pathlib import Path

DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUT_CSV = DATA_DIR / "explainability_integrity_2.csv"
OUT_CHART = Path("EXPLAINABILITY_CHARTS.svg")

def audit_and_explain(scenario: dict) -> dict:
    triggered_rules = []
    integrity_issues = []

    # 1. Έλεγχος Πηγής Δεδομένων (Data Provenance)
    source = scenario.get("data_source", "")
    known_source = bool(source and source != "UNKNOWN")
    if not known_source:
        integrity_issues.append("Unknown data source")
        triggered_rules.append("RULE_PROVENANCE_FAIL")

    # 2. Έλεγχος Βασικών Πεδίων & Εγκυρότητας Τιμών
    wind = scenario.get("solar_wind")
    bz = scenario.get("imf_bz")
    missing_values = (wind is None) or (bz is None)
    invalid_values = False

    if missing_values:
        integrity_issues.append("Missing required telemetry field(s)")
        triggered_rules.append("RULE_MISSING_DATA")
    else:
        if not isinstance(wind, (int, float)) or not isinstance(bz, (int, float)) or wind < 0 or wind > 3000:
            invalid_values = True
            integrity_issues.append("Out-of-bounds or invalid telemetry type")
            triggered_rules.append("RULE_INVALID_VALUE")

    # 3. Ποιότητα Δεδομένων & Αβεβαιότητα
    uncertainty = float(scenario.get("uncertainty_level", 0.05))
    if not known_source or missing_values or invalid_values:
        data_quality = 0.0 if invalid_values else 0.30
    else:
        data_quality = float(scenario.get("data_quality", 0.95))

    # 4. Υπολογισμός Εκπαιδευτικού Δείκτη Κινδύνου (0 - 100)
    if missing_values or invalid_values:
        risk_score = 0.0
    else:
        w_part = min(50.0, max(0.0, (wind - 300.0) / 10.0))
        b_part = min(50.0, max(0.0, abs(min(0.0, bz)) * 2.5))
        risk_score = round(w_part + b_part, 2)

    # 5. Κατηγοριοποίηση Confidence & Απόφαση βάσει πραγματικών κανόνων
    human_review = False
    if not known_source or missing_values or invalid_values or data_quality < 0.60:
        confidence = "INVALID"
        decision = "LIMITED"
        human_review = True
        triggered_rules.append("RULE_CONFIDENCE_INVALID_DEFER")
    elif uncertainty > 0.35:
        confidence = "LOW"
        decision = "LIMITED"
        human_review = True
        triggered_rules.append("RULE_HIGH_UNCERTAINTY_GATE")
    elif risk_score >= 70.0:
        confidence = "HIGH"
        decision = "PROTECTIVE"
        human_review = True
        triggered_rules.append("RULE_HIGH_SOLAR_RISK_PROTECTIVE")
    elif risk_score >= 35.0:
        confidence = "HIGH" if uncertainty <= 0.20 else "MEDIUM"
        decision = "LIMITED"
        triggered_rules.append("RULE_MODERATE_RISK_LIMITED")
    else:
        confidence = "HIGH"
        decision = "NORMAL"
        triggered_rules.append("RULE_NOMINAL_PASS")

    # 6. Ελέγξιμη Αιτιολόγηση (βασισμένη αυστηρά στους κανόνες που ενεργοποιήθηκαν)
    explanation_text = (
        f"Rules triggered: {', '.join(triggered_rules)} | "
        f"Source: {source or 'NONE'} | Quality: {data_quality:.2f} | "
        f"Uncertainty: {uncertainty:.2f} | Human Review: {human_review}"
    )

    return {
        "scenario_id": scenario["scenario_id"],
        "data_source": source or "MISSING",
        "data_quality": data_quality,
        "missing_values": missing_values,
        "uncertainty_level": uncertainty,
        "risk_score": risk_score,
        "confidence": confidence,
        "decision": decision,
        "human_review": human_review,
        "integrity_passed": len(integrity_issues) == 0,
        "explanation": explanation_text
    }

def run_explainability_experiment():
    test_cases = [
        {"scenario_id": "EXP54_01_NOMINAL", "data_source": "SYNTHETIC_BENCHMARK_V1", "solar_wind": 390.0, "imf_bz": -2.0, "data_quality": 0.96, "uncertainty_level": 0.05},
        {"scenario_id": "EXP54_02_STORM", "data_source": "SYNTHETIC_BENCHMARK_V1", "solar_wind": 760.0, "imf_bz": -14.0, "data_quality": 0.94, "uncertainty_level": 0.10},
        {"scenario_id": "EXP54_03_MISSING_BZ", "data_source": "SYNTHETIC_BENCHMARK_V1", "solar_wind": 580.0, "imf_bz": None, "data_quality": 0.30, "uncertainty_level": 0.12},
        {"scenario_id": "EXP54_04_HIGH_UNC", "data_source": "SYNTHETIC_BENCHMARK_V1", "solar_wind": 690.0, "imf_bz": -11.0, "data_quality": 0.91, "uncertainty_level": 0.44},
        {"scenario_id": "EXP54_05_UNKNOWN_SRC", "data_source": "UNKNOWN", "solar_wind": 720.0, "imf_bz": -12.0, "data_quality": 0.90, "uncertainty_level": 0.10},
        {"scenario_id": "EXP54_06_CORRUPT_VAL", "data_source": "SYNTHETIC_BENCHMARK_V1", "solar_wind": -500.0, "imf_bz": -5.0, "data_quality": 0.0, "uncertainty_level": 0.20},
    ]

    results = [audit_and_explain(tc) for tc in test_cases]
    for r in results:
        assert len(r["explanation"]) > 0, "Every decision must have an auditable explanation"

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    # Δημιουργία SVG γραφήματος
    passed_cnt = sum(1 for r in results if r["integrity_passed"])
    flagged_cnt = len(results) - passed_cnt
    svg = f"""<svg xmlns="http://w3.org" width="560" height="220" style="background:#08111F;color:#E5EDF7;font-family:sans-serif">
    <text x="20" y="30" fill="#22D3EE" font-size="15" font-weight="bold">Explainability & Data Integrity Audit (6 Test Cases)</text>
    <text x="20" y="75" fill="#E5EDF7" font-size="12">Clean & Verified Cases</text>
    <rect x="230" y="58" width="{passed_cnt*60}" height="22" fill="#22C55E" rx="3"/>
    <text x="{240+passed_cnt*60}" y="75" fill="#22C55E" font-size="12">{passed_cnt} / 6</text>
    <text x="20" y="125" fill="#E5EDF7" font-size="12">Flagged Integrity / Gate Cases</text>
    <rect x="230" y="108" width="{flagged_cnt*60}" height="22" fill="#F59E0B" rx="3"/>
    <text x="{240+flagged_cnt*60}" y="125" fill="#F59E0B" font-size="12">{flagged_cnt} / 6 (100% Explained)</text>
    </svg>"""
    with open(OUT_CHART, "w", encoding="utf-8") as f:
        f.write(svg)

    print(f"Day 54 Completed: Saved auditable results to {OUT_CSV}")

if __name__ == "__main__":
    run_explainability_experiment()