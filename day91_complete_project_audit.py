from pathlib import Path
import pandas as pd
import json
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

ARTIFACTS = [
    ("Day 29", "outputs/day29_noaa_unified_data_2.csv", "NOAA"),
    ("Day 30", "outputs/day30_validation_results_2.csv", "NOAA"),
    ("Day 31", "outputs/day31_dbm_parameters_2.json", "Physics"),
    ("Day 32", "outputs/day32_dbm_simulation_2.csv", "Physics"),
    ("Day 33", "outputs/day33_cme_scenarios_2.csv", "Physics"),
    ("Day 34", "outputs/day34_physics_validation_2.csv", "Physics"),
    ("Day 35", "outputs/day35_dbm_testing_summary_2.csv", "Physics"),
    ("Day 36", "outputs/day36_integrated_dbm_results_2.csv", "Physics"),
    ("Day 37", "outputs/day37_spacecraft_profile_2.json", "Digital Twin"),
    ("Day 38", "outputs/day38_resource_simulation_2.csv", "Digital Twin"),
    ("Day 39", "outputs/day39_hybrid_risk_results_2.csv", "Risk"),
    ("Day 40", "outputs/day40_project_readiness_2.json", "Architecture"),
    ("Day 49", "outputs/day49_confidence_gate_results_2.csv", "Decision Gate"),
    ("Day 50", "outputs/day50_integration_status_2.csv", "Dashboard"),
    ("Day 71", "outputs/day71_integration_audit_2.csv", "Validation"),
    ("Day 72", "outputs/day72_physics_validation_2.csv", "Validation"),
    ("Day 73", "outputs/day73_digital_twin_validation_2.csv", "Validation"),
    ("Day 74", "outputs/day74_confidence_gate_evaluation_2.csv", "Validation"),
    ("Day 75", "outputs/day75_scientific_comparison_2.csv", "Validation"),
    ("Day 76", "outputs/day76_dbm_sensitivity_2.csv", "Validation"),
    ("Day 77", "outputs/day77_scientific_handoff_2.csv", "Validation"),
    ("Day 78", "outputs/day78_cnn_dataset_2.npz", "CNN"),
    ("Day 79", "outputs/day79_cnn_training_history_2.csv", "CNN"),
    ("Day 80", "outputs/day80_cnn_evaluation_metrics_2.csv", "CNN"),
    ("Day 81", "outputs/day81_llm_context_2.json", "LLM"),
    ("Day 82", "outputs/day82_chat_history_2.json", "LLM"),
    ("Day 83", "outputs/day83_explanations_2.csv", "Explainability"),
    ("Day 84", "outputs/day84_hybrid_ai_summary_2.csv", "Hybrid AI"),
    ("Day 85", "outputs/day85_hybrid_audit_2.csv", "Hybrid AI"),
    ("Day 86", "outputs/day86_temporal_summary_2.csv", "CNN"),
    ("Day 87", "outputs/day87_independently_labeled_data_2.csv", "Independent Labels"),
    ("Day 88", "outputs/day88_grounding_results_2.csv", "LLM Evaluation"),
    ("Day 89", "outputs/day89_model_comparison_2.csv", "Hybrid Evaluation"),
    ("Day 90", "outputs/day90_scientific_results_summary_2.csv", "Scientific Report")
]


def inspect_artifact(relative_path):
    path = ROOT / relative_path

    result = {
        "path": relative_path,
        "exists": path.exists(),
        "readable": False,
        "size_bytes": None,
        "row_count": None,
        "columns": None,
        "status": "MISSING"
    }

    if not path.exists():
        return result

    result["size_bytes"] = path.stat().st_size

    try:
        suffix = path.suffix.lower()

        if suffix == ".csv":
            data = pd.read_csv(path)
            result["row_count"] = len(data)
            result["columns"] = ", ".join(data.columns.astype(str))
        elif suffix == ".json":
            with open(path, "r", encoding="utf-8") as file:
                json.load(file)
        elif suffix in [".txt", ".md"]:
            path.read_text(encoding="utf-8")
        elif suffix in [".npz", ".keras", ".png"]:
            if result["size_bytes"] <= 0:
                raise ValueError("Artifact is empty")

        result["readable"] = True
        result["status"] = "READABLE"

    except Exception as error:
        result["status"] = "READ_ERROR"
        result["error"] = str(error)

    return result

def run_audit():
    inventory = []
    audit = []

    for day, relative_path, category in ARTIFACTS:
        result = inspect_artifact(relative_path)

        result["day"] = day
        result["category"] = category
        inventory.append(result)

        if not result["exists"]:
            audit_status = "MISSING"
        elif not result["readable"]:
            audit_status = "READ_ERROR"
        elif result["row_count"] == 0:
            audit_status = "EMPTY"
        else:
            audit_status = "AVAILABLE"

        audit.append({
            "day": day,
            "category": category,
            "file": relative_path,
            "audit_status": audit_status
        })

    inventory_df = pd.DataFrame(inventory)
    audit_df = pd.DataFrame(audit)

    inventory_df.to_csv(
        OUTPUT_DIR / "day91_project_inventory_2.csv",
        index=False
    )

    audit_df.to_csv(
        OUTPUT_DIR / "day91_project_audit_2.csv",
        index=False
    )

    total = len(audit_df)
    available = int((audit_df["audit_status"] == "AVAILABLE").sum())
    missing = int((audit_df["audit_status"] == "MISSING").sum())
    errors = int((audit_df["audit_status"] == "READ_ERROR").sum())
    empty = int((audit_df["audit_status"] == "EMPTY").sum())

    report = [
        "SOLARGUARD COMPLETE PROJECT AUDIT",
        "=" * 45,
        f"Audit date: {datetime.now(timezone.utc).isoformat()}",
        "",
        f"Expected artifacts: {total}",
        f"Available artifacts: {available}",
        f"Missing artifacts: {missing}",
        f"Read errors: {errors}",
        f"Empty artifacts: {empty}",
        "",
        "CATEGORY SUMMARY",
        "-" * 45
    ]

    for category, group in audit_df.groupby("category"):
        count = int((group["audit_status"] == "AVAILABLE").sum())
        report.append(
            f"{category}: {count}/{len(group)} available"
        )

    report.extend([
        "",
        "ARTIFACT DETAILS",
        "-" * 45
    ])

    for _, row in audit_df.iterrows():
        report.append(
            f"{row['day']} | {row['category']} | "
            f"{row['audit_status']} | {row['file']}"
        )

    report.extend([
        "",
        "IMPORTANT LIMITATIONS",
        "-" * 45,
        "File availability does not prove scientific validity.",
        "Readable data does not prove correct model execution.",
        "Synthetic spacecraft data must remain clearly identified.",
        "CNN metrics require independent evaluation.",
        "The AI assistant must not invent missing measurements.",
        "The Decision Confidence Gate must allow human review.",
        "",
        "This audit is an artifact inventory, not a complete",
        "scientific validation of the SolarGuard system."
    ])

    report_path = OUTPUT_DIR / "day91_project_audit_report_2.txt"
    report_path.write_text("\n".join(report), encoding="utf-8")

    print("SolarGuard project audit completed.")
    print(f"Available: {available}/{total}")
    print(f"Missing: {missing}")
    print(f"Read errors: {errors}")
    print(f"Report: {report_path}")


if __name__ == "__main__":
    run_audit()
