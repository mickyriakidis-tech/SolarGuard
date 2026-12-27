# ============================================================
# SOLARGUARD - DAY 70
# FINAL PROTOTYPE RELEASE ASSESSMENT
# PART 1 OF 2
# Paste Part 2 directly after this section.
# ============================================================

from pathlib import Path
import json
import traceback

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------
# 1. RELEASE INPUTS
# ------------------------------------------------------------

DAY69_RESULTS = (
    OUTPUT_DIR / "day69_system_test_results_2.csv"
)

DAY69_SUMMARY = (
    OUTPUT_DIR / "day69_system_test_summary_2.csv"
)

DAY69_OVERALL = (
    OUTPUT_DIR / "day69_overall_status_2.csv"
)

DAY69_REPORT = (
    OUTPUT_DIR / "day69_full_system_testing_report_2.txt"
)

CRITICAL_FILES = {
    "NOAA unified data": "day29_noaa_unified_data_2.csv",
    "Data validation": "day30_validation_results_2.csv",
    "DBM parameters": "day31_dbm_parameters_2.json",
    "Physics results": "day36_integrated_dbm_results_2.csv",
    "Digital Twin simulation": "day38_resource_simulation_2.csv",
    "Hybrid risk assessment": "day39_hybrid_risk_results_2.csv",
    "Decision Confidence Gate": "day49_decision_gate_results_2.csv",
    "Gate evaluation": "day61_gate_evaluation_2.csv",
    "ML integration status": "day62_ml_integration_status_2.csv",
    "Hybrid Decision Engine": "day64_hybrid_decision_results_2.csv",
    "Scientific validation": "day67_scientific_validation_results_2.csv",
    "System integration": "day68_integration_status_2.csv",
    "Day69 system tests": "day69_system_test_results_2.csv"
}

OPTIONAL_FILES = {
    "Physics ML comparison": "day63_model_component_comparison_2.csv",
    "CNN predictions": "day62_cnn_predictions_normalized_2.csv",
    "CNN metrics": "day62_cnn_metrics_normalized_2.csv"
}

RELEASE_CHECKS = []


# ------------------------------------------------------------
# 2. GENERAL UTILITIES
# ------------------------------------------------------------

def add_check(
    category,
    check_name,
    status,
    details,
    source=""
):
    RELEASE_CHECKS.append({
        "category": category,
        "check_name": check_name,
        "status": status,
        "details": str(details),
        "source": source
    })


def safe_read_csv(path):

    if not path.exists():
        return None

    try:
        data = pd.read_csv(path)

        if data.empty:
            return None

        return data

    except Exception:
        return None


def safe_read_json(path):

    if not path.exists():
        return None

    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    except Exception:
        return None


# ------------------------------------------------------------
# 3. CHECK CRITICAL FILES
# ------------------------------------------------------------

def check_critical_files():

    for label, filename in CRITICAL_FILES.items():

        path = OUTPUT_DIR / filename

        if not path.exists():
            add_check(
                "FILE_AVAILABILITY",
                label,
                "FAIL",
                "Critical output file is missing.",
                filename
            )
            continue

        if path.suffix.lower() == ".csv":
            data = safe_read_csv(path)

            if data is None:
                add_check(
                    "FILE_AVAILABILITY",
                    label,
                    "FAIL",
                    "CSV is empty or unreadable.",
                    filename
                )
                continue

        elif path.suffix.lower() == ".json":
            data = safe_read_json(path)

            if data is None:
                add_check(
                    "FILE_AVAILABILITY",
                    label,
                    "FAIL",
                    "JSON is invalid or unreadable.",
                    filename
                )
                continue

        add_check(
            "FILE_AVAILABILITY",
            label,
            "PASS",
            "Critical file exists and is readable.",
            filename
        )


# ------------------------------------------------------------
# 4. CHECK OPTIONAL AI FILES
# ------------------------------------------------------------

def check_optional_files():

    for label, filename in OPTIONAL_FILES.items():

        path = OUTPUT_DIR / filename

        if not path.exists():
            add_check(
                "OPTIONAL_COMPONENTS",
                label,
                "REVIEW_REQUIRED",
                "Optional AI artifact is not available.",
                filename
            )
            continue

        data = safe_read_csv(path)

        if data is None:
            add_check(
                "OPTIONAL_COMPONENTS",
                label,
                "REVIEW_REQUIRED",
                "File exists but is empty or unreadable.",
                filename
            )
        else:
            add_check(
                "OPTIONAL_COMPONENTS",
                label,
                "PASS",
                f"Readable records: {len(data)}",
                filename
            )


# ------------------------------------------------------------
# 5. EVALUATE DAY69 SYSTEM TESTS
# ------------------------------------------------------------

def evaluate_day69():

    if not DAY69_RESULTS.exists():
        add_check(
            "DAY69_EVALUATION",
            "Day69_results",
            "FAIL",
            "Day69 test results file is missing.",
            DAY69_RESULTS.name
        )
        return

    results = safe_read_csv(DAY69_RESULTS)

    if results is None:
        add_check(
            "DAY69_EVALUATION",
            "Day69_results",
            "FAIL",
            "Day69 results are empty or unreadable.",
            DAY69_RESULTS.name
        )
        return

    if "status" not in results.columns:
        add_check(
            "DAY69_EVALUATION",
            "Day69_status_column",
            "FAIL",
            "The status column is missing.",
            DAY69_RESULTS.name
        )
        return

    statuses = (
        results["status"]
        .fillna("UNKNOWN")
        .astype(str)
        .str.upper()
    )

    counts = statuses.value_counts().to_dict()

    failed = int(counts.get("FAIL", 0))
    review = int(counts.get("REVIEW_REQUIRED", 0))
    not_run = int(counts.get("NOT_RUN", 0))
    passed = int(counts.get("PASS", 0))

    if failed > 0:
        status = "FAIL"
    elif review > 0 or not_run > 0:
        status = "REVIEW_REQUIRED"
    else:
        status = "PASS"

    add_check(
        "DAY69_EVALUATION",
        "Day69_test_outcome",
        status,
        (
            f"PASS={passed}, FAIL={failed}, "
            f"REVIEW_REQUIRED={review}, NOT_RUN={not_run}"
        ),
        DAY69_RESULTS.name
    )

    failed_rows = results[
        statuses == "FAIL"
    ]

    for _, row in failed_rows.iterrows():

        add_check(
            "DAY69_FAILURES",
            str(row.get("test_name", "Unknown test")),
            "FAIL",
            row.get("details", "No details available."),
            row.get("source_file", "")
        )

    review_rows = results[
        statuses == "REVIEW_REQUIRED"
    ]

    for _, row in review_rows.iterrows():

        add_check(
            "DAY69_REVIEW",
            str(row.get("test_name", "Unknown test")),
            "REVIEW_REQUIRED",
            row.get("details", "No details available."),
            row.get("source_file", "")
        )


# ------------------------------------------------------------
# 6. CHECK DECISION GATE SCHEMA
# ------------------------------------------------------------

def check_gate_schema():

    path = OUTPUT_DIR / "day49_decision_gate_results_2.csv"
    data = safe_read_csv(path)

    if data is None:
        add_check(
            "DECISION_GATE",
            "Gate_schema",
            "FAIL",
            "Decision Gate data is unavailable.",
            path.name
        )
        return

    required = [
        "confidence_status",
        "recommended_action",
        "decision_status"
    ]

    missing = [
        column
        for column in required
        if column not in data.columns
    ]

    if missing:
        add_check(
            "DECISION_GATE",
            "Gate_schema",
            "FAIL",
            f"Missing required fields: {missing}",
            path.name
        )
        return

    confidence = set(
        data["confidence_status"]
        .dropna()
        .astype(str)
        .str.upper()
        .unique()
    )

    allowed_confidence = {
        "HIGH",
        "MEDIUM",
        "LOW",
        "INVALID"
    }

    unexpected = confidence - allowed_confidence

    if unexpected:
        add_check(
            "DECISION_GATE",
            "Gate_confidence_labels",
            "REVIEW_REQUIRED",
            f"Unexpected labels: {sorted(unexpected)}",
            path.name
        )
    else:
        add_check(
            "DECISION_GATE",
            "Gate_confidence_labels",
            "PASS",
            f"Recognized labels: {sorted(confidence)}",
            path.name
        )


# ------------------------------------------------------------
# 7. CHECK HUMAN AUTHORITY AND SYSTEM SCOPE
# ------------------------------------------------------------

def check_system_scope():

    gate_path = OUTPUT_DIR / "day49_decision_gate_results_2.csv"
    gate = safe_read_csv(gate_path)

    if gate is None:
        add_check(
            "SYSTEM_SCOPE",
            "Human_authority",
            "REVIEW_REQUIRED",
            "Gate data unavailable; human authority cannot be audited.",
            gate_path.name
        )
    else:
        add_check(
            "SYSTEM_SCOPE",
            "Human_authority",
            "REVIEW_REQUIRED",
            "Confirm in the project documentation that all recommendations require human approval. Day69 does not verify a real operator workflow.",
            gate_path.name
        )

    add_check(
        "SYSTEM_SCOPE",
        "Autonomous_spacecraft_control",
        "PASS",
        "Release assessment is for a research decision-support prototype only. No real spacecraft control is authorized.",
        "Project scope"
    )

    add_check(
        "SYSTEM_SCOPE",
        "Digital_Twin_scope",
        "PASS",
        "Digital Twin results are treated as hypothetical simulation outputs, not a validated spacecraft replica.",
        "Project scope"
    )

# ============================================================
# SOLARGUARD - DAY 70
# FINAL PROTOTYPE RELEASE ASSESSMENT
# PART 2 OF 2
# ============================================================


# ------------------------------------------------------------
# 8. RELEASE DECISION
# ------------------------------------------------------------

def determine_release_status(checks):

    failed = int(
        (checks["status"] == "FAIL").sum()
    )

    review = int(
        (checks["status"] == "REVIEW_REQUIRED").sum()
    )

    if failed > 0:
        return "RELEASE_BLOCKED"

    if review > 0:
        return "CONDITIONAL_RELEASE"

    return "RELEASE_CANDIDATE"


# ------------------------------------------------------------
# 9. BUILD RELEASE SUMMARY
# ------------------------------------------------------------

def build_release_summary(checks):

    status = determine_release_status(checks)

    counts = (
        checks["status"]
        .value_counts()
        .to_dict()
    )

    summary = pd.DataFrame([{
        "project": "SolarGuard",
        "release_day": 70,
        "release_status": status,
        "total_checks": len(checks),
        "passed": int(counts.get("PASS", 0)),
        "failed": int(counts.get("FAIL", 0)),
        "review_required": int(
            counts.get("REVIEW_REQUIRED", 0)
        )
    }])

    return summary


# ------------------------------------------------------------
# 10. RELEASE READINESS BY CATEGORY
# ------------------------------------------------------------

def build_category_summary(checks):

    summary = (
        checks
        .groupby(["category", "status"])
        .size()
        .reset_index(name="check_count")
    )

    return summary


# ------------------------------------------------------------
# 11. CREATE RELEASE VISUALIZATION
# ------------------------------------------------------------

def create_release_plot(checks):

    counts = (
        checks["status"]
        .value_counts()
        .reindex(
            [
                "PASS",
                "REVIEW_REQUIRED",
                "FAIL"
            ],
            fill_value=0
        )
    )

    plt.figure(figsize=(9, 5))

    counts.plot(
        kind="bar",
        edgecolor="black"
    )

    plt.title("SolarGuard Day 70 - Release Assessment")
    plt.xlabel("Assessment Status")
    plt.ylabel("Number of Checks")
    plt.xticks(rotation=0)
    plt.grid(axis="y", alpha=0.25)

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "day70_release_assessment_2.png",
        dpi=160
    )

    plt.close()

    category_counts = (
        checks
        .groupby("category")["check_name"]
        .count()
        .sort_values()
    )

    plt.figure(figsize=(10, 6))

    category_counts.plot(
        kind="barh",
        edgecolor="black"
    )

    plt.title("SolarGuard Day 70 - Release Check Coverage")
    plt.xlabel("Number of Checks")
    plt.ylabel("Category")
    plt.grid(axis="x", alpha=0.25)

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "day70_release_coverage_2.png",
        dpi=160
    )

    plt.close()


# ------------------------------------------------------------
# 12. GENERATE RELEASE REPORT
# ------------------------------------------------------------

def generate_release_report(checks, summary):

    row = summary.iloc[0]

    lines = [
        "SOLARGUARD - FINAL PROTOTYPE RELEASE ASSESSMENT",
        "=" * 60,
        "",
        f"Release status: {row['release_status']}",
        f"Total checks: {row['total_checks']}",
        f"Passed: {row['passed']}",
        f"Failed: {row['failed']}",
        f"Review required: {row['review_required']}",
        "",
        "DETAILED RELEASE CHECKS",
        "-" * 60,
        ""
    ]

    for _, check in checks.iterrows():

        lines.append(
            f"[{check['status']}] "
            f"{check['category']} | "
            f"{check['check_name']}"
        )

        lines.append(
            f"Details: {check['details']}"
        )

        if check["source"]:
            lines.append(
                f"Source: {check['source']}"
            )

        lines.append("")

    lines.extend([
        "RELEASE LIMITATIONS",
        "-" * 60,
        "1. A release assessment does not establish scientific accuracy.",
        "2. The DBM remains a simplified physics model.",
        "3. CNN performance requires independent, documented labels.",
        "4. Missing CNN artifacts must not be presented as successful integration.",
        "5. Confidence labels describe evidence sufficiency, not event probability.",
        "6. Digital Twin profiles are hypothetical.",
        "7. Human operators retain decision authority.",
        "8. No real spacecraft control is implemented.",
        "",
        "RELEASE INTERPRETATION",
        "-" * 60,
        "RELEASE_CANDIDATE: No failed or unresolved checks were recorded.",
        "CONDITIONAL_RELEASE: No failed checks, but review items remain.",
        "RELEASE_BLOCKED: At least one failed check remains unresolved.",
        "",
        "END OF DAY 70 RELEASE ASSESSMENT"
    ])

    path = (
        OUTPUT_DIR /
        "day70_final_release_report_2.txt"
    )

    with open(
        path,
        "w",
        encoding="utf-8"
    ) as file:
        file.write("\n".join(lines))


# ------------------------------------------------------------
# 13. SAVE RELEASE ARTIFACTS
# ------------------------------------------------------------

def save_release_outputs(checks, summary, category_summary):

    checks.to_csv(
        OUTPUT_DIR / "day70_release_checks_2.csv",
        index=False
    )

    summary.to_csv(
        OUTPUT_DIR / "day70_release_summary_2.csv",
        index=False
    )

    category_summary.to_csv(
        OUTPUT_DIR / "day70_release_category_summary_2.csv",
        index=False
    )

    status = str(
        summary.iloc[0]["release_status"]
    )

    metadata = {
        "project": "SolarGuard",
        "day": 70,
        "assessment": "Final Prototype Release",
        "release_status": status,
        "total_checks": int(
            summary.iloc[0]["total_checks"]
        ),
        "passed": int(
            summary.iloc[0]["passed"]
        ),
        "failed": int(
            summary.iloc[0]["failed"]
        ),
        "review_required": int(
            summary.iloc[0]["review_required"]
        ),
        "scope": "Research decision-support prototype",
        "autonomous_control": False,
        "scientific_accuracy_confirmed": False,
        "limitations": [
            "Simplified DBM physics model",
            "CNN requires independent evaluation",
            "Hypothetical Digital Twin profiles",
            "Human approval remains necessary",
            "Release assessment is not operational certification"
        ]
    }

    with open(
        OUTPUT_DIR / "day70_release_metadata_2.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            metadata,
            file,
            indent=4
        )

    create_release_plot(checks)
    generate_release_report(checks, summary)


# ------------------------------------------------------------
# 14. MAIN EXECUTION
# ------------------------------------------------------------

def main():

    print("\nStarting SolarGuard Day 70...")
    print("Preparing final prototype release assessment...\n")

    try:
        check_critical_files()
        check_optional_files()
        evaluate_day69()
        check_gate_schema()
        check_system_scope()

        checks = pd.DataFrame(RELEASE_CHECKS)

        if checks.empty:
            raise RuntimeError(
                "No release assessment checks were generated."
            )

        summary = build_release_summary(checks)

        category_summary = build_category_summary(
            checks
        )

        save_release_outputs(
            checks,
            summary,
            category_summary
        )

        row = summary.iloc[0]

        print("\nDay 70 assessment completed.")
        print(f"Release status: {row['release_status']}")
        print(f"Total checks: {row['total_checks']}")
        print(f"Passed: {row['passed']}")
        print(f"Failed: {row['failed']}")
        print(f"Review required: {row['review_required']}")

        print("\nGenerated files:")

        print(
            "Checks: outputs/day70_release_checks_2.csv"
        )
        print(
            "Summary: outputs/day70_release_summary_2.csv"
        )
        print(
            "Category summary: outputs/day70_release_category_summary_2.csv"
        )
        print(
            "Plot: outputs/day70_release_assessment_2.png"
        )
        print(
            "Coverage: outputs/day70_release_coverage_2.png"
        )
        print(
            "Report: outputs/day70_final_release_report_2.txt"
        )
        print(
            "Metadata: outputs/day70_release_metadata_2.json"
        )

    except Exception as exc:

        print("\nDay 70 assessment failed.")
        print(f"Error: {exc}")
        traceback.print_exc()


if __name__ == "__main__":
    main()
