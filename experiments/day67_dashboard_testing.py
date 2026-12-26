import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs"
OUTPUT.mkdir(exist_ok=True)

checks = []

def check_file(filename):
    path = OUTPUT / filename

    if path.exists():
        checks.append({
            "file": filename,
            "exists": True,
            "status": "PASS",
            "rows": None
        })

        if filename.endswith(".csv"):
            try:
                df = pd.read_csv(path)
                checks[-1]["rows"] = len(df)

                if df.empty:
                    checks[-1]["status"] = "WARNING"
            except Exception as error:
                checks[-1]["status"] = "FAIL"
                checks[-1]["error"] = str(error)

    else:
        checks.append({
            "file": filename,
            "exists": False,
            "status": "FAIL",
            "rows": None
        })

required_files = [
    "day60_noaa_provider_2.csv",
    "day62_telemetry_2.csv",
    "day63_historical_timeline_2.csv",
    "day64_risk_analysis_2.csv",
    "day65_digital_twin_2.json",
    "day65_digital_twin_2.csv",
    "day66_decision_gate_2.json",
    "day66_decision_gate_2.csv"
]

for filename in required_files:
    check_file(filename)

# Check important output fields.
field_checks = []

risk_path = OUTPUT / "day64_risk_analysis_2.csv"

if risk_path.exists():
    risk_df = pd.read_csv(risk_path)

    for column in ["risk_score", "risk_category"]:
        field_checks.append({
            "dataset": "day64_risk_analysis_2.csv",
            "field": column,
            "status": (
                "PASS" if column in risk_df.columns else "FAIL"
            )
        })

gate_path = OUTPUT / "day66_decision_gate_2.json"

if gate_path.exists():
    try:
        with open(gate_path, "r", encoding="utf-8") as file:
            gate = json.load(file)

        for key in [
            "status",
            "recommended_action",
            "evidence_confidence",
            "explanation"
        ]:
            field_checks.append({
                "dataset": "day66_decision_gate_2.json",
                "field": key,
                "status": "PASS" if key in gate else "FAIL"
            })
    except Exception as error:
        field_checks.append({
            "dataset": "day66_decision_gate_2.json",
            "field": "JSON parsing",
            "status": "FAIL",
            "error": str(error)
        })

report = {
    "total_file_checks": len(checks),
    "passed": sum(c["status"] == "PASS" for c in checks),
    "warnings": sum(c["status"] == "WARNING" for c in checks),
    "failed": sum(c["status"] == "FAIL" for c in checks),
    "file_checks": checks,
    "field_checks": field_checks,
    "dashboard_ready": (
        all(c["status"] == "PASS" for c in checks)
        and all(c["status"] == "PASS" for c in field_checks)
    )
}

json_path = OUTPUT / "day67_dashboard_test_report_2.json"
csv_path = OUTPUT / "day67_dashboard_test_report_2.csv"

with open(json_path, "w", encoding="utf-8") as file:
    json.dump(report, file, indent=4, ensure_ascii=False)

pd.DataFrame(checks).to_csv(csv_path, index=False)

print("DAY 67 COMPLETED")
print(json.dumps(report, indent=4, ensure_ascii=False))
