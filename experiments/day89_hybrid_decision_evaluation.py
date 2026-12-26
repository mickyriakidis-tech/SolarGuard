import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

# ============================================================
# DAY 89 - HYBRID DECISION ENGINE EVALUATION
# PART 1 OF 2
# File: day89_hybrid_decision_evaluation.py
# ============================================================

from pathlib import Path
from datetime import datetime, timezone
import json
import numpy as np
import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SOURCE_FILES = {
    "physics": (
        OUTPUT_DIR / "day36_integrated_dbm_results_2.csv"
    ),
    "resources": (
        OUTPUT_DIR / "day38_resource_simulation_2.csv"
    ),
    "risk": (
        OUTPUT_DIR / "day39_hybrid_risk_results_2.csv"
    ),
    "confidence": (
        OUTPUT_DIR / "day49_decision_gate_results_2.csv"
    ),
    "cnn_metrics": (
        OUTPUT_DIR / "day80_cnn_evaluation_metrics_2.csv"
    ),
    "cnn_predictions": (
        OUTPUT_DIR / "day80_cnn_predictions_2.csv"
    ),
    "independent_labels": (
        OUTPUT_DIR / "day87_independently_labeled_data_2.csv"
    ),
    "grounding_results": (
        OUTPUT_DIR / "day88_grounding_results_2.csv"
    )
}

OUTPUT_FILES = {
    "comparison": (
        OUTPUT_DIR / "day89_model_comparison_2.csv"
    ),
    "decision_audit": (
        OUTPUT_DIR / "day89_decision_audit_2.csv"
    ),
    "report": (
        OUTPUT_DIR / "day89_hybrid_evaluation_report_2.txt"
    )
}


# ============================================================
# 2. DATA LOADING
# ============================================================

def load_csv(path):

    if not path.exists():
        return None

    try:
        return pd.read_csv(path)

    except Exception as error:

        print(
            f"Could not load {path.name}: {error}"
        )

        return None


def load_all_sources():

    sources = {}

    for name, path in SOURCE_FILES.items():

        sources[name] = load_csv(path)

    return sources


# ============================================================
# 3. COLUMN DETECTION
# ============================================================

def find_column(dataframe, candidates):

    if dataframe is None:
        return None

    for candidate in candidates:

        if candidate in dataframe.columns:
            return candidate

    return None


def numeric_series(dataframe, candidates):

    column = find_column(
        dataframe,
        candidates
    )

    if column is None:
        return None

    values = pd.to_numeric(
        dataframe[column],
        errors="coerce"
    )

    values = values.replace(
        [np.inf, -np.inf],
        np.nan
    ).dropna()

    if values.empty:
        return None

    return values


def latest_numeric(dataframe, candidates):

    values = numeric_series(
        dataframe,
        candidates
    )

    if values is None:
        return None

    return float(values.iloc[-1])


def mean_numeric(dataframe, candidates):

    values = numeric_series(
        dataframe,
        candidates
    )

    if values is None:
        return None

    return float(values.mean())


# ============================================================
# 4. PHYSICS-ONLY EVALUATION
# ============================================================

def evaluate_physics_only(dataframe):

    if dataframe is None or dataframe.empty:

        return {
            "model": "Physics-only",
            "availability": "UNAVAILABLE",
            "mean_velocity_km_s": None,
            "latest_velocity_km_s": None,
            "latest_distance_km": None,
            "evidence_quality": "UNKNOWN"
        }

    velocity = numeric_series(
        dataframe,
        [
            "velocity_km_s",
            "cme_speed_km_s",
            "speed_km_s",
            "velocity",
            "speed"
        ]
    )

    distance = numeric_series(
        dataframe,
        [
            "distance_km",
            "cme_distance_km",
            "position_km",
            "distance"
        ]
    )

    if velocity is None:

        availability = "SCHEMA_INCOMPLETE"
        mean_velocity = None
        latest_velocity = None

    else:

        availability = "AVAILABLE"
        mean_velocity = float(velocity.mean())
        latest_velocity = float(velocity.iloc[-1])

    latest_distance = (
        float(distance.iloc[-1])
        if distance is not None
        else None
    )

    return {
        "model": "Physics-only",
        "availability": availability,
        "mean_velocity_km_s": mean_velocity,
        "latest_velocity_km_s": latest_velocity,
        "latest_distance_km": latest_distance,
        "evidence_quality": "SIMULATION_ONLY"
    }


# ============================================================
# 5. CNN EVALUATION
# ============================================================

def evaluate_cnn(metrics, predictions, independent_labels):

    metrics_available = (
        metrics is not None
        and not metrics.empty
    )

    predictions_available = (
        predictions is not None
        and not predictions.empty
    )

    independent_available = (
        independent_labels is not None
        and not independent_labels.empty
        and "independent_label" in independent_labels.columns
        and independent_labels["independent_label"].notna().any()
    )

    accuracy = latest_numeric(
        metrics,
        ["accuracy", "Accuracy"]
    )

    macro_f1 = latest_numeric(
        metrics,
        ["macro_f1", "f1_macro", "Macro F1"]
    )

    if not metrics_available:
        availability = "METRICS_UNAVAILABLE"
    elif accuracy is None and macro_f1 is None:
        availability = "METRIC_SCHEMA_INCOMPLETE"
    else:
        availability = "AVAILABLE"

    if independent_available:
        validation_status = "INDEPENDENT_LABELS_AVAILABLE"
    else:
        validation_status = "HEURISTIC_LABELS_ONLY_OR_UNAVAILABLE"

    return {
        "model": "Physics + CNN",
        "availability": availability,
        "accuracy": accuracy,
        "macro_f1": macro_f1,
        "prediction_rows": (
            len(predictions)
            if predictions_available
            else 0
        ),
        "independent_label_validation": validation_status,
        "evidence_quality": (
            "INDEPENDENT_LABELS_AVAILABLE"
            if independent_available
            else "NOT_INDEPENDENTLY_VALIDATED"
        )
    }


# ============================================================
# 6. HYBRID DECISION EVALUATION
# ============================================================

def evaluate_hybrid(risk, confidence, grounding):

    risk_available = (
        risk is not None
        and not risk.empty
    )

    confidence_available = (
        confidence is not None
        and not confidence.empty
    )

    grounding_available = (
        grounding is not None
        and not grounding.empty
    )

    risk_score = latest_numeric(
        risk,
        [
            "risk_score",
            "hybrid_risk_score",
            "total_risk_score",
            "combined_risk"
        ]
    )

    confidence_column = find_column(
        confidence,
        [
            "confidence_status",
            "confidence_level",
            "confidence"
        ]
    )

    action_column = find_column(
        confidence,
        [
            "recommended_action",
            "action",
            "decision"
        ]
    )

    confidence_level = (
        str(confidence[confidence_column].iloc[-1]).upper()
        if confidence_available and confidence_column
        else "UNKNOWN"
    )

    action = (
        str(confidence[action_column].iloc[-1]).upper()
        if confidence_available and action_column
        else "UNKNOWN"
    )

    if risk_available and confidence_available:
        availability = "AVAILABLE"
    elif risk_available or confidence_available:
        availability = "PARTIAL"
    else:
        availability = "UNAVAILABLE"

    flagged_grounding_cases = 0

    if grounding_available:

        status_column = find_column(
            grounding,
            ["automated_status"]
        )

        if status_column is not None:

            flagged_grounding_cases = int(
                (
                    grounding[status_column]
                    != "NO_AUTOMATED_FLAG"
                ).sum()
            )

    return {
        "model": "Hybrid Decision Support",
        "availability": availability,
        "risk_score": risk_score,
        "confidence_level": confidence_level,
        "recommended_action": action,
        "grounding_cases_requiring_review": flagged_grounding_cases,
        "evidence_quality": "REQUIRES_HUMAN_REVIEW"
    }


# ============================================================
# 7. BUILD MODEL COMPARISON TABLE
# ============================================================

def build_model_comparison(
    physics_result,
    cnn_result,
    hybrid_result
):

    records = []

    for result in [
        physics_result,
        cnn_result,
        hybrid_result
    ]:

        for metric, value in result.items():

            if metric == "model":
                continue

            records.append({
                "model": result["model"],
                "metric": metric,
                "value": value
            })

    return pd.DataFrame(records)


# ============================================================
# 8. DECISION AUDIT
# ============================================================

def build_decision_audit(confidence):

    if confidence is None or confidence.empty:
        return pd.DataFrame()

    confidence_column = find_column(
        confidence,
        [
            "confidence_status",
            "confidence_level",
            "confidence"
        ]
    )

    action_column = find_column(
        confidence,
        [
            "recommended_action",
            "action",
            "decision"
        ]
    )

    status_column = find_column(
        confidence,
        [
            "decision_status",
            "status",
            "gate_status"
        ]
    )

    if confidence_column is None or action_column is None:
        return pd.DataFrame()

    audit = pd.DataFrame()

    audit["confidence_level"] = (
        confidence[confidence_column]
        .astype(str)
        .str.upper()
    )

    audit["recommended_action"] = (
        confidence[action_column]
        .astype(str)
        .str.upper()
    )

    if status_column is not None:

        audit["decision_status"] = (
            confidence[status_column]
            .astype(str)
            .str.upper()
        )

    else:

        audit["decision_status"] = "NOT_AVAILABLE"

    audit["requires_human_review"] = (
        audit["confidence_level"].isin(
            ["LOW", "INVALID", "UNKNOWN"]
        )
        |
        audit["decision_status"].str.contains(
            "HUMAN_REVIEW",
            na=False
        )
    )

    return audit

# ============================================================
# DAY 89 - HYBRID DECISION ENGINE EVALUATION
# PART 2 OF 2
# Continue directly after Part 1
# ============================================================

# ============================================================
# 9. EXTRACT METRICS FROM DIFFERENT CSV FORMATS
# ============================================================

def extract_metric(dataframe, metric_names):

    if dataframe is None or dataframe.empty:
        return None

    # Format A: one metric per column
    column = find_column(
        dataframe,
        metric_names
    )

    if column is not None:

        values = pd.to_numeric(
            dataframe[column],
            errors="coerce"
        ).dropna()

        if not values.empty:
            return float(values.iloc[-1])

    # Format B: metric/value rows
    metric_column = find_column(
        dataframe,
        ["metric", "name", "evaluation_metric"]
    )

    value_column = find_column(
        dataframe,
        ["value", "score", "metric_value"]
    )

    if metric_column is not None and value_column is not None:

        names = dataframe[metric_column].astype(str).str.lower()

        for metric_name in metric_names:

            matches = dataframe[
                names == metric_name.lower()
            ]

            if not matches.empty:

                values = pd.to_numeric(
                    matches[value_column],
                    errors="coerce"
                ).dropna()

                if not values.empty:
                    return float(values.iloc[-1])

    return None


# ============================================================
# 10. REFINE CNN METRIC EXTRACTION
# ============================================================

def refine_cnn_metrics(metrics):

    return {
        "accuracy": extract_metric(
            metrics,
            ["accuracy", "test_accuracy"]
        ),
        "macro_f1": extract_metric(
            metrics,
            ["macro_f1", "f1_macro", "macro f1"]
        ),
        "macro_precision": extract_metric(
            metrics,
            ["macro_precision", "precision_macro"]
        ),
        "macro_recall": extract_metric(
            metrics,
            ["macro_recall", "recall_macro"]
        )
    }


# ============================================================
# 11. DECISION DISTRIBUTION
# ============================================================

def create_decision_distribution(audit):

    if audit is None or audit.empty:
        return pd.DataFrame()

    distribution = (
        audit.groupby(
            [
                "confidence_level",
                "recommended_action",
                "requires_human_review"
            ],
            dropna=False
        )
        .size()
        .reset_index(name="record_count")
    )

    return distribution


# ============================================================
# 12. CHECK DECISION GATE CONSISTENCY
# ============================================================

def check_gate_consistency(audit):

    if audit is None or audit.empty:
        return {
            "status": "UNAVAILABLE",
            "low_confidence_without_review": 0,
            "invalid_confidence_without_review": 0,
            "blocked_action_count": 0
        }

    low_without_review = int(
        (
            (audit["confidence_level"] == "LOW")
            &
            (~audit["requires_human_review"])
        ).sum()
    )

    invalid_without_review = int(
        (
            (audit["confidence_level"] == "INVALID")
            &
            (~audit["requires_human_review"])
        ).sum()
    )

    blocked_count = int(
        (
            audit["recommended_action"] == "BLOCKED"
        ).sum()
    )

    if low_without_review > 0 or invalid_without_review > 0:
        status = "REVIEW_REQUIRED"
    else:
        status = "NO_BASIC_INCONSISTENCY_DETECTED"

    return {
        "status": status,
        "low_confidence_without_review": low_without_review,
        "invalid_confidence_without_review": invalid_without_review,
        "blocked_action_count": blocked_count
    }


# ============================================================
# 13. GENERATE SCIENTIFIC REPORT
# ============================================================

def generate_report(
    sources,
    physics_result,
    cnn_result,
    hybrid_result,
    cnn_metrics,
    audit,
    distribution,
    consistency
):

    lines = []

    lines.append(
        "SOLARGUARD - HYBRID DECISION ENGINE EVALUATION"
    )

    lines.append("=" * 70)

    lines.append(
        f"Generated UTC: "
        f"{datetime.now(timezone.utc).isoformat()}"
    )

    lines.append("")

    lines.append("1. SOURCE AVAILABILITY")
    lines.append("-" * 70)

    for name, dataframe in sources.items():

        available = (
            dataframe is not None
            and not dataframe.empty
        )

        lines.append(
            f"{name}: "
            f"{'AVAILABLE' if available else 'UNAVAILABLE'}"
        )

    lines.append("")
    lines.append("2. MODEL COMPARISON")
    lines.append("-" * 70)

    for result in [
        physics_result,
        cnn_result,
        hybrid_result
    ]:

        lines.append("")
        lines.append(result["model"])

        for key, value in result.items():

            if key == "model":
                continue

            lines.append(
                f" {key}: {value}"
            )

    lines.append("")
    lines.append("3. CNN EVALUATION METRICS")
    lines.append("-" * 70)

    for metric, value in cnn_metrics.items():

        lines.append(
            f"{metric}: {value}"
        )

    lines.append("")
    lines.append("4. DECISION GATE AUDIT")
    lines.append("-" * 70)

    lines.append(
        f"Audit records: {len(audit)}"
    )

    lines.append(
        f"Consistency status: {consistency['status']}"
    )

    lines.append(
        f"LOW without human review: "
        f"{consistency['low_confidence_without_review']}"
    )

    lines.append(
        f"INVALID without human review: "
        f"{consistency['invalid_confidence_without_review']}"
    )

    lines.append(
        f"BLOCKED status records: "
        f"{consistency['blocked_action_count']}"
    )

    lines.append("")
    lines.append("5. DECISION DISTRIBUTION")
    lines.append("-" * 70)

    if distribution.empty:

        lines.append(
            "No decision distribution is available."
        )

    else:

        lines.append(
            distribution.to_string(index=False)
        )

    lines.append("")
    lines.append("6. INDEPENDENT VALIDATION")
    lines.append("-" * 70)

    independent = sources.get("independent_labels")

    if independent is None or independent.empty:

        lines.append(
            "Independent label data is unavailable."
        )

    elif (
        "independent_label" not in independent.columns
        or not independent["independent_label"].notna().any()
    ):

        lines.append(
            "No independent labels have been assigned."
        )

    else:

        lines.append(
            "Independent labels exist in the dataset."
        )

        lines.append(
            "This does not prove that the CNN test predictions "
            "were evaluated against matching independent labels."
        )

        lines.append(
            "A timestamp-level matching evaluation is still required."
        )

    lines.append("")
    lines.append("7. COMPARISON LIMITATIONS")
    lines.append("-" * 70)

    limitations = [
        "Physics outputs and CNN classification metrics use different units.",
        "They must not be ranked using one combined numerical score.",
        "The current CNN may have been trained using heuristic labels.",
        "Independent label availability does not prove independent test evaluation.",
        "Risk scores are not calibrated event probabilities.",
        "Confidence labels represent evidence sufficiency.",
        "The decision audit checks basic consistency, not decision optimality.",
        "The three architectures are not yet compared on a common labeled benchmark.",
        "No autonomous spacecraft control is implemented."
    ]

    lines.extend(
        f"- {item}" for item in limitations
    )

    lines.append("")
    lines.append("8. CONCLUSION")
    lines.append("-" * 70)

    if (
        physics_result["availability"] == "AVAILABLE"
        and cnn_result["availability"] == "AVAILABLE"
        and hybrid_result["availability"] == "AVAILABLE"
    ):

        lines.append(
            "All three approaches have some available outputs."
        )

        lines.append(
            "A fair performance ranking is not justified "
            "without a common independent evaluation dataset."
        )

    else:

        lines.append(
            "At least one approach has missing or incomplete outputs."
        )

        lines.append(
            "Complete the missing evaluations before comparison."
        )

    lines.append("")
    lines.append("END OF REPORT")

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

    print("=" * 70)
    print("SOLARGUARD - DAY 89")
    print("HYBRID DECISION ENGINE EVALUATION")
    print("=" * 70)

    print("\nLoading all evaluation sources...")

    sources = load_all_sources()

    print("\nEvaluating Physics-only...")

    physics_result = evaluate_physics_only(
        sources["physics"]
    )

    print("\nEvaluating Physics + CNN...")

    cnn_result = evaluate_cnn(
        sources["cnn_metrics"],
        sources["cnn_predictions"],
        sources["independent_labels"]
    )

    cnn_metrics = refine_cnn_metrics(
        sources["cnn_metrics"]
    )

    cnn_result.update(cnn_metrics)

    print("\nEvaluating Hybrid Decision Support...")

    hybrid_result = evaluate_hybrid(
        sources["risk"],
        sources["confidence"],
        sources["grounding_results"]
    )

    print("\nBuilding comparison table...")

    comparison = build_model_comparison(
        physics_result,
        cnn_result,
        hybrid_result
    )

    audit = build_decision_audit(
        sources["confidence"]
    )

    distribution = create_decision_distribution(
        audit
    )

    consistency = check_gate_consistency(
        audit
    )

    print("\nSaving evaluation outputs...")

    comparison.to_csv(
        OUTPUT_FILES["comparison"],
        index=False
    )

    audit.to_csv(
        OUTPUT_FILES["decision_audit"],
        index=False
    )

    generate_report(
        sources,
        physics_result,
        cnn_result,
        hybrid_result,
        cnn_metrics,
        audit,
        distribution,
        consistency
    )

    print("\nMODEL COMPARISON")
    print("-" * 70)

    print(
        comparison.to_string(index=False)
    )

    print("\nDECISION CONSISTENCY")
    print("-" * 70)

    print(consistency)

    print("\nOUTPUT FILES")
    print("-" * 70)

    for name, path in OUTPUT_FILES.items():
        print(f"{name}: {path}")

    print("\nDay 89 evaluation completed.")
    print("Review the scientific report before drawing conclusions.")


if __name__ == "__main__":
    main()