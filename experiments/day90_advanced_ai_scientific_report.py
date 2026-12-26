import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

# ============================================================
# DAY 90 - ADVANCED AI SCIENTIFIC REPORT
# PART 1 OF 2
# File: day90_advanced_ai_scientific_report.py
# ============================================================

from pathlib import Path
from datetime import datetime, timezone
import json
import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILES = {
    "inventory": (
        OUTPUT_DIR / "day90_scientific_artifact_inventory_2.csv"
    ),
    "results_summary": (
        OUTPUT_DIR / "day90_scientific_results_summary_2.csv"
    ),
    "report": (
        OUTPUT_DIR / "day90_advanced_ai_scientific_report_2.txt"
    )
}


# ============================================================
# 2. SCIENTIFIC ARTIFACT REGISTRY
# ============================================================

ARTIFACTS = {
    "Day 71 Integration Audit": [
        "day71_integration_audit_2.csv",
        "day71_integration_report_2.txt"
    ],
    "Day 72 Physics Validation": [
        "day72_physics_validation_2.csv",
        "day72_physics_report_2.txt"
    ],
    "Day 73 Digital Twin Validation": [
        "day73_twin_validation_2.csv",
        "day73_twin_report_2.txt"
    ],
    "Day 74 Confidence Gate Evaluation": [
        "day74_gate_evaluation_2.csv",
        "day74_gate_report_2.txt"
    ],
    "Day 75 Scientific Comparison": [
        "day75_scientific_comparison_2.csv",
        "day75_scientific_report_2.txt"
    ],
    "Day 76 Sensitivity Analysis": [
        "day76_sensitivity_summary_2.csv",
        "day76_sensitivity_analysis_2.png"
    ],
    "Day 77 Scientific Handoff": [
        "day77_scientific_handoff_2.csv",
        "day77_scientific_handoff_2.txt"
    ],
    "Day 78 CNN Dataset": [
        "day78_cnn_dataset_2.npz",
        "day78_cnn_metadata_2.json",
        "day78_cnn_dataset_summary_2.csv"
    ],
    "Day 79 CNN Training": [
        "day79_cnn_model_2.keras",
        "day79_cnn_training_history_2.csv",
        "day79_cnn_metrics_2.csv"
    ],
    "Day 80 CNN Evaluation": [
        "day80_cnn_evaluation_metrics_2.csv",
        "day80_cnn_predictions_2.csv",
        "day80_cnn_evaluation_report_2.txt"
    ],
    "Day 81 LLM Architecture": [
        "day81_llm_context_2.json",
        "day81_llm_source_status_2.csv",
        "day81_llm_architecture_report_2.txt"
    ],
    "Day 82 Scientific Chat": [
        "day82_chat_history_2.json"
    ],
    "Day 83 Explainable AI": [
        "day83_explanations_2.csv",
        "day83_explainable_ai_report_2.txt"
    ],
    "Day 84 Hybrid Integration": [
        "day84_hybrid_integration_status_2.csv",
        "day84_hybrid_ai_summary_2.csv",
        "day84_hybrid_integration_report_2.txt"
    ],
    "Day 85 Hybrid Integration Audit": [
        "day85_hybrid_audit_2.csv",
        "day85_hybrid_audit_report_2.txt"
    ],
    "Day 86 CNN Temporal Analysis": [
        "day86_temporal_results_2.csv",
        "day86_temporal_summary_2.csv",
        "day86_temporal_report_2.txt"
    ],
    "Day 87 Independent Labels": [
        "day87_independent_labels_input_2.csv",
        "day87_independently_labeled_data_2.csv",
        "day87_label_audit_2.csv",
        "day87_independent_labels_report_2.txt"
    ],
    "Day 88 LLM Grounding": [
        "day88_grounding_test_cases_2.csv",
        "day88_grounding_results_2.csv",
        "day88_grounding_report_2.txt"
    ],
    "Day 89 Hybrid Evaluation": [
        "day89_model_comparison_2.csv",
        "day89_decision_audit_2.csv",
        "day89_hybrid_evaluation_report_2.txt"
    ]
}


# ============================================================
# 3. GENERAL FILE INSPECTION
# ============================================================

def inspect_artifacts():

    records = []

    for day_name, filenames in ARTIFACTS.items():

        for filename in filenames:

            path = OUTPUT_DIR / filename

            exists = path.exists()
            readable = False
            row_count = None
            file_size_bytes = None
            file_type = path.suffix.lower()

            if exists:

                file_size_bytes = path.stat().st_size

                if file_type == ".csv":

                    try:
                        dataframe = pd.read_csv(path)

                        readable = True
                        row_count = len(dataframe)

                    except Exception:
                        readable = False

                elif file_type == ".json":

                    try:
                        with open(
                            path,
                            "r",
                            encoding="utf-8"
                        ) as file:

                            json.load(file)

                        readable = True

                    except Exception:
                        readable = False

                elif file_type in [
                    ".txt",
                    ".png",
                    ".keras",
                    ".npz"
                ]:

                    readable = file_size_bytes > 0

                else:

                    readable = file_size_bytes > 0

            if not exists:
                status = "MISSING"
            elif not readable:
                status = "UNREADABLE_OR_EMPTY"
            else:
                status = "AVAILABLE"

            records.append({
                "project_stage": day_name,
                "file_name": filename,
                "file_type": file_type,
                "exists": exists,
                "readable": readable,
                "row_count": row_count,
                "file_size_bytes": file_size_bytes,
                "artifact_status": status
            })

    return pd.DataFrame(records)


# ============================================================
# 4. LOAD REPORT TEXT
# ============================================================

def load_text_report(filename):

    path = OUTPUT_DIR / filename

    if not path.exists():
        return None

    try:

        return path.read_text(
            encoding="utf-8"
        )

    except Exception as error:

        print(
            f"Could not read report {filename}: {error}"
        )

        return None


# ============================================================
# 5. EXTRACT REPORT SECTIONS
# ============================================================

def extract_report_sections(text):

    if not text:
        return []

    sections = []
    current_section = None
    current_lines = []

    for line in text.splitlines():

        stripped = line.strip()

        is_heading = (
            len(stripped) > 2
            and stripped[0].isdigit()
            and "." in stripped[:4]
            and stripped.split(".", 1)[0].isdigit()
        )

        if is_heading:

            if current_section is not None:

                sections.append({
                    "heading": current_section,
                    "content": "\n".join(current_lines).strip()
                })

            current_section = stripped
            current_lines = []

        elif current_section is not None:

            current_lines.append(line)

    if current_section is not None:

        sections.append({
            "heading": current_section,
            "content": "\n".join(current_lines).strip()
        })

    return sections


# ============================================================
# 6. LOAD AVAILABLE SCIENTIFIC SUMMARIES
# ============================================================

def load_csv_summary(filename):

    path = OUTPUT_DIR / filename

    if not path.exists():
        return None

    try:

        return pd.read_csv(path)

    except Exception:

        return None


def summarize_numeric_columns(dataframe):

    if dataframe is None or dataframe.empty:
        return {}

    summary = {}

    numeric_columns = dataframe.select_dtypes(
        include="number"
    ).columns

    for column in numeric_columns:

        values = dataframe[column].dropna()

        if values.empty:
            continue

        summary[column] = {
            "count": int(values.count()),
            "mean": float(values.mean()),
            "minimum": float(values.min()),
            "maximum": float(values.max())
        }

    return summary


# ============================================================
# 7. BUILD SCIENTIFIC RESULTS SUMMARY
# ============================================================

def build_results_summary():

    sources = {
        "CNN Evaluation": "day80_cnn_evaluation_metrics_2.csv",
        "CNN Temporal Analysis": "day86_temporal_summary_2.csv",
        "Independent Labels": "day87_label_summary_2.csv",
        "LLM Grounding": "day88_grounding_summary_2.csv",
        "Hybrid Model Comparison": "day89_model_comparison_2.csv",
        "Decision Audit": "day89_decision_audit_2.csv",
        "Hybrid Integration": "day84_hybrid_ai_summary_2.csv"
    }

    records = []

    for stage, filename in sources.items():

        dataframe = load_csv_summary(filename)

        if dataframe is None:

            records.append({
                "stage": stage,
                "source_file": filename,
                "availability": "MISSING",
                "row_count": 0,
                "numeric_columns": 0
            })

            continue

        numeric_columns = len(
            dataframe.select_dtypes(
                include="number"
            ).columns
        )

        records.append({
            "stage": stage,
            "source_file": filename,
            "availability": "AVAILABLE",
            "row_count": len(dataframe),
            "numeric_columns": numeric_columns
        })

    return pd.DataFrame(records)


# ============================================================
# 8. PROJECT ARCHITECTURE DESCRIPTION
# ============================================================

def architecture_description():

    return [
        "SPACE WEATHER DATA",
        "Historical and available solar wind observations.",
        "",
        "PHYSICS MODEL",
        "Simplified Drag-Based Model for simulated CME propagation.",
        "",
        "DIGITAL TWIN",
        "Hypothetical spacecraft resource simulation.",
        "",
        "CNN",
        "Time-series pattern classification using prepared input windows.",
        "",
        "RISK ASSESSMENT",
        "Prototype combination of environmental and resource indicators.",
        "",
        "DECISION CONFIDENCE GATE",
        "Evidence sufficiency assessment and human-review signaling.",
        "",
        "EXPLAINABILITY",
        "Structured explanations of available prototype outputs.",
        "",
        "AI ASSISTANT",
        "Local context-aware rule-based chat prototype.",
        "",
        "HUMAN REVIEW",
        "Final authority remains with the human reviewer."
    ]

# ============================================================
# DAY 90 - ADVANCED AI SCIENTIFIC REPORT
# PART 2 OF 2
# Continue directly after Part 1
# ============================================================

# ============================================================
# 9. ADDITIONAL ARTIFACTS
# ============================================================

ARTIFACTS["Day 87 Independent Labels"].append(
    "day87_label_summary_2.csv"
)


# ============================================================
# 10. CALCULATE ARTIFACT STATISTICS
# ============================================================

def calculate_artifact_statistics(inventory):

    total = len(inventory)

    available = int(
        (inventory["artifact_status"] == "AVAILABLE").sum()
    )

    missing = int(
        (inventory["artifact_status"] == "MISSING").sum()
    )

    unreadable = int(
        (
            inventory["artifact_status"]
            == "UNREADABLE_OR_EMPTY"
        ).sum()
    )

    percentage = (
        available / total * 100
        if total > 0
        else 0.0
    )

    return {
        "total_artifacts": total,
        "available_artifacts": available,
        "missing_artifacts": missing,
        "unreadable_artifacts": unreadable,
        "artifact_availability_percentage": percentage
    }


# ============================================================
# 11. IDENTIFY IMPORTANT SCIENTIFIC GAPS
# ============================================================

def identify_scientific_gaps(inventory, results_summary):

    gaps = []

    def artifact_available(filename):

        matches = inventory[
            inventory["file_name"] == filename
        ]

        if matches.empty:
            return False

        return bool(
            (
                matches["artifact_status"]
                == "AVAILABLE"
            ).any()
        )

    if not artifact_available(
        "day87_independent_labels_2.csv"
    ) and not artifact_available(
        "day87_independently_labeled_data_2.csv"
    ):

        gaps.append(
            "Independent space-weather labels are unavailable."
        )

    if not artifact_available(
        "day80_cnn_evaluation_metrics_2.csv"
    ):

        gaps.append(
            "CNN evaluation metrics are unavailable."
        )

    if not artifact_available(
        "day84_hybrid_ai_summary_2.csv"
    ):

        gaps.append(
            "The unified hybrid integration summary is unavailable."
        )

    if not artifact_available(
        "day89_model_comparison_2.csv"
    ):

        gaps.append(
            "The comparative model evaluation is unavailable."
        )

    if not artifact_available(
        "day88_grounding_results_2.csv"
    ):

        gaps.append(
            "LLM grounding evaluation results are unavailable."
        )

    if not artifact_available(
        "day89_decision_audit_2.csv"
    ):

        gaps.append(
            "Decision Confidence Gate audit results are unavailable."
        )

    if not gaps:
        gaps.append(
            "No missing critical artifact was detected by this inventory."
        )

    return gaps


# ============================================================
# 12. EXTRACT SELECTED PREVIOUS REPORTS
# ============================================================

def collect_previous_reports():

    report_files = [
        "day72_physics_report_2.txt",
        "day73_twin_report_2.txt",
        "day74_gate_report_2.txt",
        "day80_cnn_evaluation_report_2.txt",
        "day83_explainable_ai_report_2.txt",
        "day84_hybrid_integration_report_2.txt",
        "day86_temporal_report_2.txt",
        "day87_independent_labels_report_2.txt",
        "day88_grounding_report_2.txt",
        "day89_hybrid_evaluation_report_2.txt"
    ]

    collected = {}

    for filename in report_files:

        text = load_text_report(filename)

        if text is not None:

            collected[filename] = text

    return collected


# ============================================================
# 13. BUILD FINAL SCIENTIFIC REPORT
# ============================================================

def generate_final_report(
    inventory,
    results_summary,
    statistics,
    gaps,
    previous_reports
):

    lines = []

    lines.append(
        "SOLARGUARD - ADVANCED AI SCIENTIFIC REPORT"
    )

    lines.append("=" * 75)

    lines.append(
        f"Generated UTC: "
        f"{datetime.now(timezone.utc).isoformat()}"
    )

    lines.append("")

    lines.append("1. PROJECT OVERVIEW")
    lines.append("-" * 75)

    lines.append(
        "SolarGuard is an educational space-weather "
        "research and decision-support prototype."
    )

    lines.append(
        "Its architecture combines physical simulation, "
        "spacecraft resource simulation, machine learning, "
        "risk assessment and explainable decision support."
    )

    lines.append(
        "It is not an operational spacecraft controller."
    )

    lines.append("")
    lines.append("2. SYSTEM ARCHITECTURE")
    lines.append("-" * 75)

    lines.extend(
        architecture_description()
    )

    lines.append("")
    lines.append("3. ARTIFACT INVENTORY")
    lines.append("-" * 75)

    lines.append(
        f"Total registered artifacts: "
        f"{statistics['total_artifacts']}"
    )

    lines.append(
        f"Available artifacts: "
        f"{statistics['available_artifacts']}"
    )

    lines.append(
        f"Missing artifacts: "
        f"{statistics['missing_artifacts']}"
    )

    lines.append(
        f"Unreadable or empty artifacts: "
        f"{statistics['unreadable_artifacts']}"
    )

    lines.append(
        f"Artifact availability: "
        f"{statistics['artifact_availability_percentage']:.2f}%"
    )

    lines.append(
        "Artifact availability is a file inventory measure, "
        "not a scientific validation score."
    )

    lines.append("")
    lines.append("4. SCIENTIFIC RESULTS FILES")
    lines.append("-" * 75)

    if results_summary.empty:

        lines.append(
            "No scientific result summaries were found."
        )

    else:

        lines.append(
            results_summary.to_string(index=False)
        )

    lines.append("")
    lines.append("5. IMPORTANT SCIENTIFIC GAPS")
    lines.append("-" * 75)

    lines.extend(
        f"- {gap}" for gap in gaps
    )

    lines.append("")
    lines.append("6. PREVIOUS REPORT AVAILABILITY")
    lines.append("-" * 75)

    if previous_reports:

        for filename in previous_reports:
            lines.append(
                f"Available: {filename}"
            )

    else:

        lines.append(
            "No previous scientific reports were available."
        )

    lines.append("")
    lines.append("7. SCIENTIFIC INTERPRETATION")
    lines.append("-" * 75)

    lines.append(
        "The Physics layer provides simulated CME propagation "
        "under simplified model assumptions."
    )

    lines.append(
        "The Digital Twin represents a hypothetical spacecraft "
        "and its simulated resources."
    )

    lines.append(
        "The CNN performs time-series pattern classification. "
        "Its scientific value depends on independent labels "
        "and evaluation on an appropriate test set."
    )

    lines.append(
        "The Risk Assessment combines prototype indicators "
        "and must not be interpreted as a calibrated probability."
    )

    lines.append(
        "The Confidence Gate evaluates evidence sufficiency "
        "and may require human review."
    )

    lines.append(
        "The AI Assistant currently uses a local rule-based "
        "prototype and structured context."
    )

    lines.append("")
    lines.append("8. LIMITATIONS")
    lines.append("-" * 75)

    limitations = [
        "The spacecraft profile is hypothetical.",
        "The Digital Twin is not a validated physical replica.",
        "The DBM implementation uses simplified assumptions.",
        "The model parameters have not been independently calibrated.",
        "CNN heuristic labels are not independent scientific ground truth.",
        "Independent labels require documented sources and review.",
        "Temporal test results do not alone establish generalization.",
        "The risk score is not a calibrated probability.",
        "The Confidence Gate is not an autonomous authority.",
        "The local assistant is not a fully connected external LLM.",
        "Automated grounding checks cannot replace expert review.",
        "No real spacecraft is controlled or protected by this prototype."
    ]

    lines.extend(
        f"- {item}" for item in limitations
    )

    lines.append("")
    lines.append("9. RECOMMENDED NEXT RESEARCH STEPS")
    lines.append("-" * 75)

    recommendations = [
        "Complete independent labeling using documented scientific sources.",
        "Evaluate the CNN against a timestamp-matched independent test set.",
        "Compare Physics-only and Physics-plus-CNN on a common benchmark.",
        "Test Decision Gate behavior across missing and conflicting data.",
        "Validate risk indicators against clearly defined reference outcomes.",
        "Expand the Digital Twin resource model with justified assumptions.",
        "Connect a real LLM only with controlled, auditable data access.",
        "Perform human review of scientific explanations and recommendations."
    ]

    lines.extend(
        f"- {item}" for item in recommendations
    )

    lines.append("")
    lines.append("10. FINAL PROJECT STATUS")
    lines.append("-" * 75)

    lines.append(
        "The AI extension has a structured prototype architecture "
        "and a collection of evaluation tools."
    )

    lines.append(
        "Scientific readiness must be determined from the actual "
        "experimental results, independent labels and validation."
    )

    lines.append(
        "The available file inventory alone cannot establish "
        "model accuracy, operational readiness or real-world protection."
    )

    lines.append("")
    lines.append("END OF SCIENTIFIC REPORT")

    with open(
        OUTPUT_FILES["report"],
        "w",
        encoding="utf-8"
    ) as file:

        file.write("\n".join(lines))


# ============================================================
# 14. MAIN EXECUTION
# ============================================================

def main():

    print("=" * 75)
    print("SOLARGUARD - DAY 90")
    print("ADVANCED AI SCIENTIFIC REPORT")
    print("=" * 75)

    print("\nInspecting project artifacts...")

    inventory = inspect_artifacts()

    statistics = calculate_artifact_statistics(
        inventory
    )

    print("\nCollecting scientific result summaries...")

    results_summary = build_results_summary()

    print("\nIdentifying scientific gaps...")

    gaps = identify_scientific_gaps(
        inventory,
        results_summary
    )

    print("\nCollecting previous reports...")

    previous_reports = collect_previous_reports()

    print("\nGenerating final scientific report...")

    inventory.to_csv(
        OUTPUT_FILES["inventory"],
        index=False
    )

    results_summary.to_csv(
        OUTPUT_FILES["results_summary"],
        index=False
    )

    generate_final_report(
        inventory,
        results_summary,
        statistics,
        gaps,
        previous_reports
    )

    print("\nARTIFACT STATISTICS")
    print("-" * 75)

    for key, value in statistics.items():
        print(f"{key}: {value}")

    print("\nSCIENTIFIC GAPS")
    print("-" * 75)

    for gap in gaps:
        print(f"- {gap}")

    print("\nFINAL OUTPUT FILES")
    print("-" * 75)

    for name, path in OUTPUT_FILES.items():
        print(f"{name}: {path}")

    print("\nDay 90 report generation completed.")
    print("Review all scientific limitations before presenting results.")


if __name__ == "__main__":
    main()
