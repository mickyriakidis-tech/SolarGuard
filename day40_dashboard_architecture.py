import json
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd


# ============================================================
# SOLARGUARD - DAY 40
# Dashboard Architecture and Data Contract
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_DIR / "outputs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------
# 1. Expected project data files
# ------------------------------------------------------------

FILE_SPECS = {
    "NOAA Unified Data": {
        "path": "day29_noaa_unified_data_2.csv",
        "type": "csv",
        "required_columns": ["time_tag", "speed", "bz_gsm"],
        "dashboard_section": "Space Weather Overview"
    },
    "Data Validation Results": {
        "path": "day30_validation_results_2.csv",
        "type": "csv",
        "required_columns": [
            "valid_timestamp",
            "valid_speed",
            "valid_bz",
            "valid_record"
        ],
        "dashboard_section": "Data Quality"
    },
    "Data Validation Summary": {
        "path": "day30_validation_summary_2.csv",
        "type": "csv",
        "required_columns": [],
        "dashboard_section": "Data Quality"
    },
    "DBM Simulation": {
        "path": "day32_dbm_simulation_2.csv",
        "type": "csv",
        "required_columns": [
            "time_hours",
            "velocity_km_s"
        ],
        "dashboard_section": "CME Propagation"
    },
    "CME Scenarios": {
        "path": "day33_cme_scenarios_2.csv",
        "type": "csv",
        "required_columns": [],
        "dashboard_section": "CME Scenario Analysis"
    },
    "Physics Validation": {
        "path": "day34_physics_validation_2.csv",
        "type": "csv",
        "required_columns": [],
        "dashboard_section": "Physics Validation"
    },
    "DBM Testing Summary": {
        "path": "day35_dbm_testing_summary_2.csv",
        "type": "csv",
        "required_columns": [],
        "dashboard_section": "Model Performance"
    },
    "Integrated DBM Results": {
        "path": "day36_integrated_dbm_results_2.csv",
        "type": "csv",
        "required_columns": [
            "time_hours",
            "velocity_km_s",
            "distance_km"
        ],
        "dashboard_section": "CME Propagation"
    },
    "NOAA Context Summary": {
        "path": "day36_noaa_context_summary_2.csv",
        "type": "csv",
        "required_columns": [],
        "dashboard_section": "Space Weather Context"
    },
    "Spacecraft Profile": {
        "path": "day37_spacecraft_profile_2.json",
        "type": "json",
        "required_columns": [],
        "dashboard_section": "Digital Twin"
    },
    "Resource Simulation": {
        "path": "day38_resource_simulation_2.csv",
        "type": "csv",
        "required_columns": [
            "scenario",
            "time_hours"
        ],
        "dashboard_section": "Spacecraft Resources"
    },
    "Resource Summary": {
        "path": "day38_resource_summary_2.csv",
        "type": "csv",
        "required_columns": [],
        "dashboard_section": "Spacecraft Resources"
    },
    "Hybrid Risk Results": {
        "path": "day39_hybrid_risk_results_2.csv",
        "type": "csv",
        "required_columns": [],
        "dashboard_section": "Risk Analysis"
    },
    "Risk Comparison": {
        "path": "day39_risk_comparison_2.csv",
        "type": "csv",
        "required_columns": [],
        "dashboard_section": "Risk Analysis"
    }
}


# ------------------------------------------------------------
# 2. Dashboard architecture
# ------------------------------------------------------------

DASHBOARD_SECTIONS = [
    {
        "id": "overview",
        "name": "Mission Overview",
        "description": "General system status and latest available observations.",
        "data_sources": [
            "NOAA Unified Data",
            "Data Validation Summary",
            "Hybrid Risk Results"
        ]
    },
    {
        "id": "space_weather",
        "name": "Space Weather",
        "description": "Solar wind, IMF Bz and historical observations.",
        "data_sources": [
            "NOAA Unified Data",
            "NOAA Context Summary"
        ]
    },
    {
        "id": "cme_analysis",
        "name": "CME Analysis",
        "description": "Simplified DBM propagation and scenario comparisons.",
        "data_sources": [
            "DBM Simulation",
            "CME Scenarios",
            "Integrated DBM Results"
        ]
    },
    {
        "id": "data_quality",
        "name": "Data Quality",
        "description": "Input validation, missing values and timestamp checks.",
        "data_sources": [
            "Data Validation Results",
            "Data Validation Summary"
        ]
    },
    {
        "id": "digital_twin",
        "name": "Digital Twin",
        "description": "Hypothetical spacecraft configuration and simulated resources.",
        "data_sources": [
            "Spacecraft Profile",
            "Resource Simulation",
            "Resource Summary"
        ]
    },
    {
        "id": "risk_analysis",
        "name": "Risk Analysis",
        "description": "Hybrid risk assessment and decision-support outputs.",
        "data_sources": [
            "Hybrid Risk Results",
            "Risk Comparison"
        ]
    },
    {
        "id": "experiments",
        "name": "Experiments",
        "description": "Model testing, validation and scientific comparisons.",
        "data_sources": [
            "Physics Validation",
            "DBM Testing Summary",
            "CME Scenarios"
        ]
    },
    {
        "id": "reports",
        "name": "Reports",
        "description": "Generated reports and experiment summaries.",
        "data_sources": []
    }
]


# ------------------------------------------------------------
# 3. File inspection
# ------------------------------------------------------------

def inspect_csv(file_path, required_columns):
    result = {
        "exists": False,
        "readable": False,
        "row_count": 0,
        "columns": [],
        "missing_columns": [],
        "error": ""
    }

    if not file_path.exists():
        result["error"] = "File not found."
        return result

    result["exists"] = True

    try:
        dataframe = pd.read_csv(file_path)

        result["readable"] = True
        result["row_count"] = len(dataframe)
        result["columns"] = dataframe.columns.astype(str).tolist()

        result["missing_columns"] = [
            column
            for column in required_columns
            if column not in dataframe.columns
        ]

    except Exception as error:
        result["error"] = str(error)

    return result


def inspect_json(file_path):
    result = {
        "exists": False,
        "readable": False,
        "top_level_keys": [],
        "error": ""
    }

    if not file_path.exists():
        result["error"] = "File not found."
        return result

    result["exists"] = True

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError("JSON root must be an object.")

        result["readable"] = True
        result["top_level_keys"] = list(data.keys())

    except Exception as error:
        result["error"] = str(error)

    return result


# ------------------------------------------------------------
# 4. Build inventory
# ------------------------------------------------------------

def build_inventory():
    inventory = []

    for dataset_name, specification in FILE_SPECS.items():

        file_path = OUTPUT_DIR / specification["path"]
        file_type = specification["type"]

        if file_type == "csv":
            inspection = inspect_csv(
                file_path,
                specification["required_columns"]
            )

        elif file_type == "json":
            inspection = inspect_json(file_path)

        else:
            inspection = {
                "exists": False,
                "readable": False,
                "error": "Unsupported file type."
            }

        exists = inspection.get("exists", False)
        readable = inspection.get("readable", False)

        missing_columns = inspection.get("missing_columns", [])

        if not exists:
            status = "MISSING"

        elif not readable:
            status = "UNREADABLE"

        elif missing_columns:
            status = "SCHEMA_MISMATCH"

        else:
            status = "AVAILABLE"

        inventory.append({
            "dataset": dataset_name,
            "filename": specification["path"],
            "file_type": file_type,
            "dashboard_section": specification["dashboard_section"],
            "status": status,
            "exists": exists,
            "readable": readable,
            "row_count": inspection.get("row_count", None),
            "columns": ", ".join(inspection.get("columns", [])),
            "missing_columns": ", ".join(missing_columns),
            "error": inspection.get("error", "")
        })

    return pd.DataFrame(inventory)


# ------------------------------------------------------------
# 5. Build dashboard data contract
# ------------------------------------------------------------

def build_data_contract(inventory):
    datasets = []

    for dataset_name, specification in FILE_SPECS.items():

        matching_rows = inventory[
            inventory["dataset"] == dataset_name
        ]

        status = (
            matching_rows.iloc[0]["status"]
            if not matching_rows.empty
            else "UNKNOWN"
        )

        datasets.append({
            "name": dataset_name,
            "filename": specification["path"],
            "type": specification["type"],
            "required_columns": specification["required_columns"],
            "dashboard_section": specification["dashboard_section"],
            "current_status": status
        })

    contract = {
        "project": "SolarGuard",
        "document": "Dashboard Data Contract",
        "version": "1.0",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "data_directory": "outputs",
        "dashboard_sections": DASHBOARD_SECTIONS,
        "datasets": datasets,
        "design_rules": [
            "Dashboard components must read data from project output files.",
            "Missing datasets must not be replaced with invented measurements.",
            "Synthetic scenarios must be clearly labeled as simulations.",
            "Historical observations and simulated model outputs must remain distinguishable.",
            "Data quality problems must be visible to the user.",
            "Unavailable information must be displayed as unavailable.",
            "The dashboard is read-only and must not control real spacecraft.",
            "Decision recommendations must not be presented as autonomous commands."
        ]
    }

    return contract


# ------------------------------------------------------------
# 6. Calculate readiness
# ------------------------------------------------------------

def calculate_readiness(inventory):
    total_files = len(inventory)

    available_files = int(
        (inventory["status"] == "AVAILABLE").sum()
    )

    missing_files = int(
        (inventory["status"] == "MISSING").sum()
    )

    unreadable_files = int(
        (inventory["status"] == "UNREADABLE").sum()
    )

    schema_mismatches = int(
        (inventory["status"] == "SCHEMA_MISMATCH").sum()
    )

    readiness_percentage = (
        available_files / total_files * 100
        if total_files > 0
        else 0
    )

    critical_datasets = [
        "NOAA Unified Data",
        "Integrated DBM Results",
        "Spacecraft Profile",
        "Resource Simulation",
        "Hybrid Risk Results"
    ]

    critical_statuses = inventory[
        inventory["dataset"].isin(critical_datasets)
    ]

    critical_ready = (
        len(critical_statuses) == len(critical_datasets)
        and (critical_statuses["status"] == "AVAILABLE").all()
    )

    return {
        "total_files": total_files,
        "available_files": available_files,
        "missing_files": missing_files,
        "unreadable_files": unreadable_files,
        "schema_mismatches": schema_mismatches,
        "readiness_percentage": round(readiness_percentage, 2),
        "critical_datasets_ready": bool(critical_ready)
    }


# ------------------------------------------------------------
# 7. Generate readiness report
# ------------------------------------------------------------

def generate_report(inventory, readiness):
    report_path = OUTPUT_DIR / "day40_dashboard_readiness_report_2.txt"

    lines = [
        "SOLARGUARD - DASHBOARD READINESS REPORT",
        "=" * 55,
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "GENERAL SUMMARY",
        "-" * 55,
        f"Total expected files: {readiness['total_files']}",
        f"Available files: {readiness['available_files']}",
        f"Missing files: {readiness['missing_files']}",
        f"Unreadable files: {readiness['unreadable_files']}",
        f"Schema mismatches: {readiness['schema_mismatches']}",
        f"File availability: {readiness['readiness_percentage']}%",
        f"Critical datasets ready: {readiness['critical_datasets_ready']}",
        "",
        "FILE-BY-FILE INSPECTION",
        "-" * 55
    ]

    for _, row in inventory.iterrows():
        lines.extend([
            "",
            f"Dataset: {row['dataset']}",
            f"File: {row['filename']}",
            f"Status: {row['status']}",
            f"Rows: {row['row_count']}",
            f"Columns: {row['columns']}",
            f"Missing columns: {row['missing_columns']}",
            f"Error: {row['error']}"
        ])

    lines.extend([
        "",
        "ARCHITECTURE NOTES",
        "-" * 55,
        "1. The dashboard will use a modular architecture.",
        "2. Each section will read from its corresponding data source.",
        "3. Missing data must be reported, not fabricated.",
        "4. Simulated spacecraft data must be labeled as hypothetical.",
        "5. The dashboard will be read-only.",
        "6. This report checks file availability and basic schemas.",
        "7. File availability does not establish scientific validity.",
        "",
        "END OF REPORT"
    ])

    with open(report_path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines))


# ------------------------------------------------------------
# 8. Main execution
# ------------------------------------------------------------

def main():
    print("=" * 60)
    print("SOLARGUARD - DAY 40")
    print("Dashboard Architecture Preparation")
    print("=" * 60)

    inventory = build_inventory()

    inventory_path = (
        OUTPUT_DIR / "day40_dashboard_inventory_2.csv"
    )

    inventory.to_csv(inventory_path, index=False)

    contract = build_data_contract(inventory)

    contract_path = (
        OUTPUT_DIR / "day40_dashboard_data_contract_2.json"
    )

    with open(contract_path, "w", encoding="utf-8") as file:
        json.dump(contract, file, indent=4)

    readiness = calculate_readiness(inventory)

    readiness_path = (
        OUTPUT_DIR / "day40_dashboard_readiness_2.json"
    )

    with open(readiness_path, "w", encoding="utf-8") as file:
        json.dump(readiness, file, indent=4)

    generate_report(inventory, readiness)

    print("\nDATA INVENTORY")
    print("-" * 60)

    print(
        inventory[
            ["dataset", "status", "row_count"]
        ].to_string(index=False)
    )

    print("\nREADINESS SUMMARY")
    print("-" * 60)

    for key, value in readiness.items():
        print(f"{key}: {value}")

    print("\nGenerated files:")
    print(inventory_path)
    print(contract_path)
    print(readiness_path)
    print(OUTPUT_DIR / "day40_dashboard_readiness_report_2.txt")

    print("\nDay 40 completed.")
    print("Review the readiness report before starting Day 41.")


if __name__ == "__main__":
    main()