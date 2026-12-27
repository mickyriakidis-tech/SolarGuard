from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
import json

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

DEPENDENCY_FILE = OUTPUT_DIR / "day93_dependency_map_2.csv"
READINESS_FILE = OUTPUT_DIR / "day93_integration_readiness_2.json"
REPORT_FILE = OUTPUT_DIR / "day93_integration_report_2.txt"

DEPENDENCIES = [
    {
        "module": "NOAA Data Pipeline",
        "day": 29,
        "inputs": [],
        "outputs": [
            "day29_noaa_unified_data_2.csv"
        ],
        "depends_on": []
    },
    {
        "module": "Data Validation",
        "day": 30,
        "inputs": [
            "day29_noaa_unified_data_2.csv"
        ],
        "outputs": [
            "day30_validation_results_2.csv",
            "day30_validation_summary_2.csv"
        ],
        "depends_on": ["NOAA Data Pipeline"]
    },
    {
        "module": "DBM Foundation",
        "day": 31,
        "inputs": [],
        "outputs": [
            "day31_dbm_parameters_2.json"
        ],
        "depends_on": []
    },
    {
        "module": "DBM Simulation",
        "day": 32,
        "inputs": [
            "day31_dbm_parameters_2.json"
        ],
        "outputs": [
            "day32_dbm_simulation_2.csv"
        ],
        "depends_on": ["DBM Foundation"]
    },
    {
        "module": "CME Scenarios",
        "day": 33,
        "inputs": [],
        "outputs": [
            "day33_cme_scenarios_2.csv",
            "day33_cme_summary_2.csv"
        ],
        "depends_on": ["DBM Foundation"]
    },
    {
        "module": "Physics Integration",
        "day": 36,
        "inputs": [
            "day32_dbm_simulation_2.csv",
            "day29_noaa_unified_data_2.csv"
        ],
        "outputs": [
            "day36_integrated_dbm_results_2.csv"
        ],
        "depends_on": [
            "DBM Simulation",
            "NOAA Data Pipeline"
        ]
    },
    {
        "module": "Digital Twin Profile",
        "day": 37,
        "inputs": [],
        "outputs": [
            "day37_spacecraft_profile_2.json"
        ],
        "depends_on": []
    },
    {
        "module": "Digital Twin Simulation",
        "day": 38,
        "inputs": [
            "day37_spacecraft_profile_2.json"
        ],
        "outputs": [
            "day38_resource_simulation_2.csv"
        ],
        "depends_on": ["Digital Twin Profile"]
    },
    {
        "module": "Hybrid Risk Assessment",
        "day": 39,
        "inputs": [
            "day36_integrated_dbm_results_2.csv",
            "day38_resource_simulation_2.csv",
            "day30_validation_summary_2.csv"
        ],
        "outputs": [
            "day39_hybrid_risk_results_2.csv"
        ],
        "depends_on": [
            "Physics Integration",
            "Digital Twin Simulation",
            "Data Validation"
        ]
    },
    {
        "module": "Confidence Gate",
        "day": 49,
        "inputs": [
            "day39_hybrid_risk_results_2.csv"
        ],
        "outputs": [
            "day49_confidence_gate_results_2.csv"
        ],
        "depends_on": ["Hybrid Risk Assessment"]
    },
    {
        "module": "CNN Training",
        "day": 79,
        "inputs": [
            "day78_cnn_dataset_2.npz"
        ],
        "outputs": [
            "day79_space_weather_cnn.keras",
            "day79_cnn_metadata_2.json"
        ],
        "depends_on": ["CNN Dataset Preparation"]
    },
    {
        "module": "CNN Evaluation",
        "day": 80,
        "inputs": [
            "day79_space_weather_cnn.keras"
        ],
        "outputs": [
            "day80_cnn_evaluation_metrics_2.csv"
        ],
        "depends_on": ["CNN Training"]
    },
    {
        "module": "LLM Context",
        "day": 81,
        "inputs": [
            "day39_hybrid_risk_results_2.csv",
            "day49_confidence_gate_results_2.csv"
        ],
        "outputs": [
            "day81_llm_context_2.json"
        ],
        "depends_on": [
            "Hybrid Risk Assessment",
            "Confidence Gate"
        ]
    },
    {
        "module": "Scientific Chat",
        "day": 82,
        "inputs": [
            "day81_llm_context_2.json"
        ],
        "outputs": [
            "day82_chat_history_2.json"
        ],
        "depends_on": ["LLM Context"]
    },
    {
        "module": "Hybrid AI Evaluation",
        "day": 89,
        "inputs": [
            "day80_cnn_evaluation_metrics_2.csv",
            "day88_grounding_results_2.csv",
            "day49_confidence_gate_results_2.csv"
        ],
        "outputs": [
            "day89_model_comparison_2.csv",
            "day89_decision_audit_2.csv"
        ],
        "depends_on": [
            "CNN Evaluation",
            "LLM Grounding Evaluation",
            "Confidence Gate"
        ]
    },
    {
        "module": "Final Scientific Report",
        "day": 90,
        "inputs": [
            "day89_model_comparison_2.csv",
            "day89_decision_audit_2.csv"
        ],
        "outputs": [
            "day90_advanced_ai_scientific_report_2.txt",
            "day90_scientific_results_summary_2.csv"
        ],
        "depends_on": ["Hybrid AI Evaluation"]
    }
]


def check_file(filename):
    path = OUTPUT_DIR / filename

    return {
        "exists": path.exists(),
        "size_bytes": path.stat().st_size if path.exists() else None
    }


def evaluate_module(module):
    input_results = {
        filename: check_file(filename)
        for filename in module["inputs"]
    }

    output_results = {
        filename: check_file(filename)
        for filename in module["outputs"]
    }

    missing_inputs = [
        filename
        for filename, status in input_results.items()
        if not status["exists"]
    ]

    existing_outputs = [
        filename
        for filename, status in output_results.items()
        if status["exists"]
    ]

    missing_outputs = [
        filename
        for filename, status in output_results.items()
        if not status["exists"]
    ]

    if missing_inputs:
        status = "INPUTS_MISSING"
    elif not module["outputs"]:
        status = "NO_OUTPUTS_DEFINED"
    elif not missing_outputs:
        status = "OUTPUTS_AVAILABLE"
    elif existing_outputs:
        status = "PARTIAL_OUTPUTS"
    else:
        status = "OUTPUTS_MISSING"

    return {
        "module": module["module"],
        "day": module["day"],
        "inputs": input_results,
        "outputs": output_results,
        "missing_inputs": missing_inputs,
        "missing_outputs": missing_outputs,
        "status": status
    }

def build_dependency_map():
    rows = []

    for module in DEPENDENCIES:
        for dependency in module["depends_on"]:
            rows.append({
                "module": module["module"],
                "day": module["day"],
                "relationship": "DEPENDS_ON",
                "related_module": dependency,
                "file": ""
            })

        for filename in module["inputs"]:
            rows.append({
                "module": module["module"],
                "day": module["day"],
                "relationship": "INPUT",
                "related_module": "",
                "file": filename
            })

        for filename in module["outputs"]:
            rows.append({
                "module": module["module"],
                "day": module["day"],
                "relationship": "OUTPUT",
                "related_module": "",
                "file": filename
            })

    return pd.DataFrame(rows)


def identify_unresolved_dependencies():
    known_modules = {
        module["module"]
        for module in DEPENDENCIES
    }

    unresolved = []

    for module in DEPENDENCIES:
        for dependency in module["depends_on"]:
            if dependency not in known_modules:
                unresolved.append({
                    "module": module["module"],
                    "missing_dependency_definition": dependency
                })

    return unresolved


def run():
    module_results = [
        evaluate_module(module)
        for module in DEPENDENCIES
    ]

    dependency_map = build_dependency_map()

    unresolved = identify_unresolved_dependencies()

    dependency_map.to_csv(
        DEPENDENCY_FILE,
        index=False
    )

    total_modules = len(module_results)

    ready = sum(
        item["status"] == "OUTPUTS_AVAILABLE"
        for item in module_results
    )

    partial = sum(
        item["status"] == "PARTIAL_OUTPUTS"
        for item in module_results
    )

    blocked = sum(
        item["status"] == "INPUTS_MISSING"
        for item in module_results
    )

    readiness = {
        "project": "SolarGuard",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "modules_inspected": total_modules,
        "modules_with_all_outputs": ready,
        "modules_with_partial_outputs": partial,
        "modules_blocked_by_missing_inputs": blocked,
        "unresolved_dependency_definitions": unresolved,
        "modules": module_results,
        "limitations": [
            "File existence does not prove successful execution.",
            "The dependency map is based on the planned architecture.",
            "Some modules may use additional files not listed here.",
            "Scientific compatibility requires separate validation.",
            "The dashboard must not interpret missing data as zero.",
            "The system remains a research decision-support prototype."
        ]
    }

    with open(
        READINESS_FILE,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(readiness, file, indent=4)

    report = [
        "SOLARGUARD INTEGRATION READINESS REPORT",
        "=" * 50,
        f"Created UTC: {readiness['created_utc']}",
        "",
        f"Modules inspected: {total_modules}",
        f"All outputs available: {ready}",
        f"Partial outputs: {partial}",
        f"Blocked by missing inputs: {blocked}",
        "",
        "MODULE STATUS",
        "-" * 50
    ]

    for item in module_results:
        report.append(
            f"Day {item['day']} | {item['module']} | "
            f"{item['status']}"
        )

        if item["missing_inputs"]:
            report.append(
                "Missing inputs: "
                + ", ".join(item["missing_inputs"])
            )

        if item["missing_outputs"]:
            report.append(
                "Missing outputs: "
                + ", ".join(item["missing_outputs"])
            )

    report.extend([
        "",
        "UNRESOLVED DEPENDENCY DEFINITIONS",
        "-" * 50
    ])

    if unresolved:
        for item in unresolved:
            report.append(
                f"{item['module']} requires a dependency definition: "
                f"{item['missing_dependency_definition']}"
            )
    else:
        report.append("No unresolved dependency definitions.")

    report.extend([
        "",
        "INTEGRATION ORDER",
        "-" * 50,
        "1. NOAA data and validation",
        "2. Physics and DBM",
        "3. Digital Twin",
        "4. Hybrid Risk Assessment",
        "5. Decision Confidence Gate",
        "6. CNN inference and evaluation",
        "7. LLM context and explanation",
        "8. Hybrid evaluation",
        "9. Final dashboard integration",
        "",
        "FINAL INTERPRETATION",
        "-" * 50,
        "This report checks file-level integration readiness.",
        "It does not prove that all modules execute correctly.",
        "Missing dependencies must be resolved before integration.",
        "All synthetic and hypothetical data must remain labeled.",
        "Human review remains necessary for uncertain decisions."
    ])

    REPORT_FILE.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("SolarGuard integration readiness check completed.")
    print(f"Modules inspected: {total_modules}")
    print(f"All outputs available: {ready}")
    print(f"Partial outputs: {partial}")
    print(f"Blocked modules: {blocked}")
    print(f"Dependency map: {DEPENDENCY_FILE}")
    print(f"Readiness report: {REPORT_FILE}")


if __name__ == "__main__":
    run()
