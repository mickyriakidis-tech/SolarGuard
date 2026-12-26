from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
import json

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

RESULT_FILE = OUTPUT_DIR / "day92_compatibility_results_2.csv"
REPORT_FILE = OUTPUT_DIR / "day92_compatibility_report_2.txt"

MODULES = [
    {
        "name": "NOAA Unified Data",
        "file": "day29_noaa_unified_data_2.csv",
        "required": ["time_tag", "speed", "bz_gsm"],
        "numeric": ["speed", "bz_gsm"],
        "time": ["time_tag"]
    },
    {
        "name": "NOAA Validation",
        "file": "day30_validation_results_2.csv",
        "required": ["time_tag"],
        "numeric": ["speed", "bz_gsm", "age_minutes"],
        "time": ["time_tag"]
    },
    {
        "name": "DBM Simulation",
        "file": "day32_dbm_simulation_2.csv",
        "required": ["time_hours", "velocity_km_s"],
        "numeric": [
            "time_hours",
            "velocity_km_s",
            "distance_solar_radii"
        ],
        "time": []
    },
    {
        "name": "CME Scenarios",
        "file": "day33_cme_scenarios_2.csv",
        "required": [],
        "numeric": [
            "time_hours",
            "velocity_km_s",
            "distance_km"
        ],
        "time": []
    },
    {
        "name": "Integrated DBM",
        "file": "day36_integrated_dbm_results_2.csv",
        "required": ["time_hours"],
        "numeric": [
            "time_hours",
            "velocity_km_s",
            "distance_solar_radii",
            "distance_km"
        ],
        "time": []
    },
    {
        "name": "Spacecraft Resources",
        "file": "day38_resource_simulation_2.csv",
        "required": [],
        "numeric": [
            "battery_wh",
            "memory_used_mb",
            "cpu_usage_percent",
            "radiation_index"
        ],
        "time": []
    },
    {
        "name": "Hybrid Risk",
        "file": "day39_hybrid_risk_results_2.csv",
        "required": [],
        "numeric": [
            "risk_score",
            "cme_risk",
            "energy_risk",
            "memory_risk",
            "radiation_risk"
        ],
        "time": []
    },
    {
        "name": "CNN Evaluation",
        "file": "day80_cnn_evaluation_metrics_2.csv",
        "required": [],
        "numeric": [
            "accuracy",
            "precision",
            "recall",
            "f1_score"
        ],
        "time": []
    },
    {
        "name": "Explainable AI",
        "file": "day83_explanations_2.csv",
        "required": [],
        "numeric": [],
        "time": []
    },
    {
        "name": "Hybrid Evaluation",
        "file": "day89_model_comparison_2.csv",
        "required": [],
        "numeric": [],
        "time": []
    }
]


def inspect_module(module):
    path = OUTPUT_DIR / module["file"]

    result = {
        "module": module["name"],
        "file": module["file"],
        "exists": path.exists(),
        "readable": False,
        "row_count": None,
        "column_count": None,
        "missing_required_columns": "",
        "missing_numeric_columns": "",
        "missing_time_columns": "",
        "invalid_numeric_values": "",
        "invalid_time_values": "",
        "duplicate_rows": None,
        "status": "MISSING",
        "details": ""
    }

    if not path.exists():
        result["details"] = "Input file does not exist."
        return result

    try:
        data = pd.read_csv(path)

        result["readable"] = True
        result["row_count"] = len(data)
        result["column_count"] = len(data.columns)

        missing_required = [
            column for column in module["required"]
            if column not in data.columns
        ]

        missing_numeric = [
            column for column in module["numeric"]
            if column not in data.columns
        ]

        missing_time = [
            column for column in module["time"]
            if column not in data.columns
        ]

        result["missing_required_columns"] = ", ".join(
            missing_required
        )

        result["missing_numeric_columns"] = ", ".join(
            missing_numeric
        )

        result["missing_time_columns"] = ", ".join(
            missing_time
        )

        invalid_numeric = []

        for column in module["numeric"]:
            if column not in data.columns:
                continue

            original = data[column]
            converted = pd.to_numeric(
                original,
                errors="coerce"
            )

            invalid_count = int(
                (original.notna() & converted.isna()).sum()
            )

            if invalid_count > 0:
                invalid_numeric.append(
                    f"{column}:{invalid_count}"
                )

        result["invalid_numeric_values"] = ", ".join(
            invalid_numeric
        )

        invalid_time = []

        for column in module["time"]:
            if column not in data.columns:
                continue

            parsed = pd.to_datetime(
                data[column],
                errors="coerce",
                utc=True
            )

            invalid_count = int(
                (data[column].notna() & parsed.isna()).sum()
            )

            if invalid_count > 0:
                invalid_time.append(
                    f"{column}:{invalid_count}"
                )

        result["invalid_time_values"] = ", ".join(
            invalid_time
        )

        result["duplicate_rows"] = int(
            data.duplicated().sum()
        )

        if len(data) == 0:
            result["status"] = "EMPTY"
        elif missing_required:
            result["status"] = "MISSING_REQUIRED_COLUMNS"
        elif missing_time or missing_numeric:
            result["status"] = "SCHEMA_INCOMPLETE"
        elif invalid_numeric or invalid_time:
            result["status"] = "DATA_TYPE_ISSUES"
        else:
            result["status"] = "STRUCTURALLY_COMPATIBLE"

        result["details"] = (
            f"Columns found: {', '.join(map(str, data.columns))}"
        )

    except Exception as error:
        result["status"] = "READ_ERROR"
        result["details"] = str(error)

    return result

def create_report(results):
    total = len(results)

    counts = results["status"].value_counts().to_dict()

    compatible = counts.get("STRUCTURALLY_COMPATIBLE", 0)
    missing = counts.get("MISSING", 0)
    empty = counts.get("EMPTY", 0)
    read_errors = counts.get("READ_ERROR", 0)

    lines = [
        "SOLARGUARD MODULE COMPATIBILITY REPORT",
        "=" * 50,
        f"Created UTC: {datetime.now(timezone.utc).isoformat()}",
        "",
        f"Modules inspected: {total}",
        f"Structurally compatible: {compatible}",
        f"Missing files: {missing}",
        f"Empty files: {empty}",
        f"Read errors: {read_errors}",
        "",
        "STATUS DISTRIBUTION",
        "-" * 50
    ]

    for status, count in sorted(counts.items()):
        lines.append(f"{status}: {count}")

    lines.extend([
        "",
        "MODULE DETAILS",
        "-" * 50
    ])

    for _, row in results.iterrows():
        lines.append(
            f"{row['module']} | {row['status']}"
        )

        if row["missing_required_columns"]:
            lines.append(
                f"Missing required: {row['missing_required_columns']}"
            )

        if row["missing_numeric_columns"]:
            lines.append(
                f"Missing numeric: {row['missing_numeric_columns']}"
            )

        if row["missing_time_columns"]:
            lines.append(
                f"Missing time: {row['missing_time_columns']}"
            )

        if row["invalid_numeric_values"]:
            lines.append(
                f"Invalid numeric values: "
                f"{row['invalid_numeric_values']}"
            )

        if row["invalid_time_values"]:
            lines.append(
                f"Invalid timestamps: {row['invalid_time_values']}"
            )

        if row["details"]:
            lines.append(f"Details: {row['details']}")

        lines.append("")

    lines.extend([
        "INTERPRETATION",
        "-" * 50,
        "STRUCTURALLY_COMPATIBLE means the configured checks passed.",
        "It does not prove that two modules use identical units,",
        "scientific assumptions, time ranges or physical meanings.",
        "",
        "A missing optional column is not automatically a failure.",
        "Review the original module output before changing schemas.",
        "",
        "No original input files were modified."
    ])

    return "\n".join(lines)


def run():
    results = []

    for module in MODULES:
        results.append(inspect_module(module))

    results_df = pd.DataFrame(results)

    results_df.to_csv(
        RESULT_FILE,
        index=False
    )

    report = create_report(results_df)

    REPORT_FILE.write_text(
        report,
        encoding="utf-8"
    )

    print("SolarGuard compatibility check completed.")
    print(f"Modules inspected: {len(results_df)}")
    print(
        "Structurally compatible: "
        f"{int((results_df['status'] == 'STRUCTURALLY_COMPATIBLE').sum())}"
    )
    print(f"Results: {RESULT_FILE}")
    print(f"Report: {REPORT_FILE}")


if __name__ == "__main__":
    run()
