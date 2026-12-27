# ============================================================
# SOLARGUARD - DAY 61
# DECISION CONFIDENCE GATE EVALUATION
# PART 1 OF 2
# ============================================================

from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(exist_ok=True)

# Exact Day 49 input file
GATE_FILE = OUTPUT_DIR / "day49_decision_gate_results_2.csv"

RESULT_FILE = OUTPUT_DIR / "day61_gate_evaluation_2.csv"
DISTRIBUTION_FILE = OUTPUT_DIR / "day61_confidence_distribution_2.csv"
AUDIT_FILE = OUTPUT_DIR / "day61_gate_audit_2.csv"
PLOT_FILE = OUTPUT_DIR / "day61_gate_evaluation_2.png"
REPORT_FILE = OUTPUT_DIR / "day61_gate_evaluation_report_2.txt"


# ------------------------------------------------------------
# 1. LOAD DATA
# ------------------------------------------------------------

def load_csv(path):
    if not path.exists():
        print(f"Input file not found: {path}")
        return None

    try:
        data = pd.read_csv(path)

        if data.empty:
            print("Gate input file is empty.")
            return None

        return data

    except Exception as error:
        print(f"Could not read input file: {error}")
        return None


# ------------------------------------------------------------
# 2. FIND COLUMNS
# ------------------------------------------------------------

def find_column(data, candidates):
    normalized = {
        str(column).strip().lower(): column
        for column in data.columns
    }

    for candidate in candidates:
        key = candidate.strip().lower()

        if key in normalized:
            return normalized[key]

    return None


# ------------------------------------------------------------
# 3. NORMALIZE VALUES
# ------------------------------------------------------------

def normalize_confidence(value):
    if pd.isna(value):
        return "UNKNOWN"

    value = str(value).strip().upper()

    aliases = {
        "HIGH": "HIGH",
        "MEDIUM": "MEDIUM",
        "MODERATE": "MEDIUM",
        "LOW": "LOW",
        "INVALID": "INVALID",
    }

    return aliases.get(value, "UNKNOWN")


def normalize_action(value):
    if pd.isna(value):
        return "UNKNOWN"

    value = str(value).strip().upper()

    valid_actions = [
        "NORMAL",
        "PROTECTIVE",
        "LIMITED",
    ]

    if value in valid_actions:
        return value

    return "UNKNOWN"


def normalize_review(value):
    if pd.isna(value):
        return None

    if isinstance(value, bool):
        return value

    value = str(value).strip().lower()

    if value in ["true", "yes", "required", "1"]:
        return True

    if value in ["false", "no", "not_required", "0"]:
        return False

    return None


# ------------------------------------------------------------
# 4. EXTRACT GATE INFORMATION
# ------------------------------------------------------------

def extract_gate_data(data):

    confidence_column = find_column(
        data,
        [
            "confidence_status",
        ],
    )

    action_column = find_column(
        data,
        [
            "recommended_action",
            "action",
            "decision_action",
            "proposed_action",
        ],
    )

    status_column = find_column(
        data,
        [
            "decision_status",
            "gate_status",
            "status",
        ],
    )

    review_column = find_column(
        data,
        [
            "human_review_required",
            "review_required",
            "requires_human_review",
            "human_review",
        ],
    )

    if confidence_column is None:
        raise ValueError(
            "The confidence_status column is missing."
        )

    result = pd.DataFrame(index=data.index)

    result["source_row"] = data.index

    result["confidence_level"] = (
        data[confidence_column].apply(normalize_confidence)
    )

    if action_column is not None:
        result["recommended_action"] = (
            data[action_column].apply(normalize_action)
        )
    else:
        result["recommended_action"] = "UNKNOWN"

    if status_column is not None:
        result["decision_status"] = (
            data[status_column]
            .fillna("UNKNOWN")
            .astype(str)
            .str.strip()
            .str.upper()
        )
    else:
        result["decision_status"] = "NOT_AVAILABLE"

    if review_column is not None:
        result["human_review_required"] = (
            data[review_column].apply(normalize_review)
        )
    else:
        result["human_review_required"] = None

    return result


# ============================================================
# END OF PART 1
# PART 2 CONTINUES DIRECTLY BELOW
# ============================================================

# ============================================================
# SOLARGUARD - DAY 61
# DECISION CONFIDENCE GATE EVALUATION
# PART 2 OF 2
# CONTINUE IN THE SAME FILE
# ============================================================


# ------------------------------------------------------------
# 5. EVALUATE GATE RULES
# ------------------------------------------------------------

def evaluate_gate_rules(data):

    results = data.copy()

    results["low_or_invalid"] = (
        results["confidence_level"].isin(
            ["LOW", "INVALID"]
        )
    )

    results["review_rule_expected"] = (
        results["low_or_invalid"]
    )

    results["review_rule_violation"] = (
        results["low_or_invalid"]
        &
        (results["human_review_required"] == False)
    )

    results["review_status"] = np.where(
        results["low_or_invalid"]
        & (results["human_review_required"] == True),
        "REVIEW_CONFIRMED",
        np.where(
            results["review_rule_violation"],
            "REVIEW_RULE_VIOLATION",
            np.where(
                results["low_or_invalid"],
                "REVIEW_NOT_VERIFIED",
                "NOT_REQUIRED_BY_CONFIDENCE_RULE",
            ),
        ),
    )

    results["action_status"] = np.where(
        results["recommended_action"].isin(
            ["NORMAL", "PROTECTIVE", "LIMITED"]
        ),
        "VALID_ACTION",
        "ACTION_NOT_VERIFIED",
    )

    results["status_blocked"] = (
        results["decision_status"] == "BLOCKED"
    )

    return results


# ------------------------------------------------------------
# 6. CONFIDENCE DISTRIBUTION
# ------------------------------------------------------------

def create_confidence_distribution(results):

    categories = [
        "HIGH",
        "MEDIUM",
        "LOW",
        "INVALID",
        "UNKNOWN",
    ]

    counts = (
        results["confidence_level"]
        .value_counts()
        .reindex(categories, fill_value=0)
    )

    distribution = counts.reset_index()

    distribution.columns = [
        "confidence_status",
        "record_count",
    ]

    distribution["percentage"] = (
        distribution["record_count"]
        / max(len(results), 1)
        * 100
    )

    return distribution


# ------------------------------------------------------------
# 7. CREATE AUDIT
# ------------------------------------------------------------

def create_audit(results):

    columns = [
        "source_row",
        "confidence_level",
        "recommended_action",
        "decision_status",
        "human_review_required",
        "review_status",
        "action_status",
        "status_blocked",
    ]

    audit = results[columns].copy()

    audit["audit_result"] = "PASS"

    audit.loc[
        audit["review_status"] == "REVIEW_RULE_VIOLATION",
        "audit_result",
    ] = "FAIL"

    audit.loc[
        audit["review_status"] == "REVIEW_NOT_VERIFIED",
        "audit_result",
    ] = "INCONCLUSIVE"

    audit.loc[
        audit["action_status"] != "VALID_ACTION",
        "audit_result",
    ] = "CHECK_ACTION"

    return audit


# ------------------------------------------------------------
# 8. CREATE PLOT
# ------------------------------------------------------------

def create_plot(distribution, results):

    fig, axes = plt.subplots(
        1,
        2,
        figsize=(14, 5),
    )

    axes[0].bar(
        distribution["confidence_status"],
        distribution["record_count"],
    )

    axes[0].set_title("Confidence Status Distribution")
    axes[0].set_xlabel("Confidence Status")
    axes[0].set_ylabel("Record Count")
    axes[0].grid(axis="y", alpha=0.25)

    review_counts = results["review_status"].value_counts()

    axes[1].bar(
        review_counts.index,
        review_counts.values,
    )

    axes[1].set_title("Human Review Evaluation")
    axes[1].set_xlabel("Review Status")
    axes[1].set_ylabel("Record Count")
    axes[1].tick_params(axis="x", rotation=25)
    axes[1].grid(axis="y", alpha=0.25)

    plt.tight_layout()
    plt.savefig(PLOT_FILE, dpi=160)
    plt.close()


# ------------------------------------------------------------
# 9. GENERATE REPORT
# ------------------------------------------------------------

def generate_report(results, distribution):

    total = len(results)

    low_invalid = int(
        results["low_or_invalid"].sum()
    )

    violations = int(
        results["review_rule_violation"].sum()
    )

    confirmed = int(
        (
            results["review_status"] == "REVIEW_CONFIRMED"
        ).sum()
    )

    unverified = int(
        (
            results["review_status"] == "REVIEW_NOT_VERIFIED"
        ).sum()
    )

    lines = [
        "SOLARGUARD - DAY 61",
        "DECISION CONFIDENCE GATE EVALUATION",
        "=" * 55,
        "",
        f"Input file: {GATE_FILE.name}",
        f"Total records: {total}",
        f"LOW or INVALID records: {low_invalid}",
        f"Confirmed human review: {confirmed}",
        f"Review rule violations: {violations}",
        f"Review not verified: {unverified}",
        "",
        "CONFIDENCE DISTRIBUTION",
        "-" * 40,
    ]

    for _, row in distribution.iterrows():
        lines.append(
            f"{row['confidence_status']}: "
            f"{int(row['record_count'])} records "
            f"({row['percentage']:.2f}%)"
        )

    lines.extend([
        "",
        "SCIENTIFIC INTERPRETATION",
        "-" * 40,
        "Confidence status represents evidence sufficiency.",
        "It is not a calibrated event probability.",
        "LOW and INVALID require human review.",
        "Missing review information is inconclusive.",
        "BLOCKED is a status, not an action.",
        "",
        "LIMITATIONS",
        "-" * 40,
        "This evaluation checks recorded fields and rule",
        "consistency only.",
        "It does not establish operational safety.",
        "The human operator retains final authority.",
    ])

    REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )


# ------------------------------------------------------------
# 10. MAIN EXECUTION
# ------------------------------------------------------------

def run():

    print("Starting SolarGuard Day 61...")

    gate_data = load_csv(GATE_FILE)

    if gate_data is None:
        return

    print(f"Using input file: {GATE_FILE.name}")
    print("Available columns:", list(gate_data.columns))

    try:
        normalized = extract_gate_data(gate_data)

    except ValueError as error:
        print(f"Data schema error: {error}")
        return

    results = evaluate_gate_rules(normalized)

    distribution = create_confidence_distribution(
        results
    )

    audit = create_audit(results)

    results.to_csv(RESULT_FILE, index=False)
    distribution.to_csv(DISTRIBUTION_FILE, index=False)
    audit.to_csv(AUDIT_FILE, index=False)

    create_plot(distribution, results)
    generate_report(results, distribution)

    print("Day 61 completed successfully.")
    print(f"Evaluation: {RESULT_FILE}")
    print(f"Distribution: {DISTRIBUTION_FILE}")
    print(f"Audit: {AUDIT_FILE}")
    print(f"Plot: {PLOT_FILE}")
    print(f"Report: {REPORT_FILE}")


if __name__ == "__main__":
    run()