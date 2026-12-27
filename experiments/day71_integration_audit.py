import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

from pathlib import Path
import json

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

FILES = {
    "NOAA": "day29_noaa_unified_data_2.csv",
    "VALIDATION": "day30_validation_results_2.csv",
    "DBM": "day36_integrated_dbm_results_2.csv",
    "CME_SCENARIOS": "day33_cme_scenarios_2.csv",
    "SPACECRAFT_PROFILE": "day37_spacecraft_profile_2.json",
    "RESOURCES": "day38_resource_simulation_2.csv",
    "RISK": "day39_hybrid_risk_results_2.csv",
    "CONFIDENCE": "day49_decision_gate_results_2.csv",
    "DECISION_HISTORY": "day49_decision_history_2.csv"
}

REQUIRED_COLUMNS = {
    "NOAA": ["time_tag", "speed", "bz_gsm"],
    "VALIDATION": ["valid_record"],
    "DBM": ["time_hours", "velocity_km_s"],
    "CME_SCENARIOS": [],
    "RESOURCES": [],
    "RISK": [],
    "CONFIDENCE": [],
    "DECISION_HISTORY": []
}


def inspect_file(name, filename):
    path = OUTPUT_DIR / filename

    result = {
        "module": name,
        "filename": filename,
        "exists": path.exists(),
        "readable": False,
        "row_count": 0,
        "missing_columns": "",
        "status": "MISSING"
    }

    if not path.exists():
        return result

    try:
        if path.suffix.lower() == ".json":
            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)

            result["readable"] = isinstance(data, dict)
            result["status"] = (
                "READABLE" if result["readable"]
                else "INVALID_JSON_STRUCTURE"
            )
            return result

        df = pd.read_csv(path)

        result["readable"] = True
        result["row_count"] = len(df)

        required = REQUIRED_COLUMNS.get(name, [])

        missing = [
            column for column in required
            if column not in df.columns
        ]

        result["missing_columns"] = ", ".join(missing)

        if missing:
            result["status"] = "SCHEMA_MISMATCH"
        elif df.empty:
            result["status"] = "EMPTY"
        else:
            result["status"] = "READABLE"

    except Exception as error:
        result["status"] = "READ_ERROR"
        result["missing_columns"] = str(error)

    return result

def run_audit():
    results = []

    for name, filename in FILES.items():
        results.append(
            inspect_file(name, filename)
        )

    audit = pd.DataFrame(results)

    audit_path = OUTPUT_DIR / "day71_integration_audit_2.csv"
    audit.to_csv(audit_path, index=False)

    readable_count = int(
        (audit["status"] == "READABLE").sum()
    )

    missing_count = int(
        (audit["status"] == "MISSING").sum()
    )

    report_path = OUTPUT_DIR / "day71_integration_report_2.txt"

    with open(report_path, "w", encoding="utf-8") as file:
        file.write("SOLARGUARD INTEGRATION AUDIT\n")
        file.write("=" * 50 + "\n\n")

        file.write(f"Modules inspected: {len(audit)}\n")
        file.write(f"Readable files: {readable_count}\n")
        file.write(f"Missing files: {missing_count}\n\n")

        file.write("MODULE DETAILS\n")

        for _, row in audit.iterrows():
            file.write(
                f"{row['module']}: {row['status']}\n"
            )

            if row["missing_columns"]:
                file.write(
                    f"Details: {row['missing_columns']}\n"
                )

        file.write(
            "\nThis report checks file availability and basic schemas. "
            "It does not establish scientific validity.\n"
        )

    print(audit.to_string(index=False))
    print(f"\nAudit saved: {audit_path}")
    print(f"Report saved: {report_path}")


if __name__ == "__main__":
    run_audit()
