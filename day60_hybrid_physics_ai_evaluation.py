# ============================================================
# SOLARGUARD - DAY 60
# HYBRID PHYSICS-AI EVALUATION
# PART 1/2
# Sections 1-6
# ============================================================

from pathlib import Path
import json
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ------------------------------------------------------------
# 1. CONFIGURATION
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"

INPUT_FILES = {
    "physics": OUTPUT_DIR / "day36_integrated_dbm_results_2.csv",
    "risk": OUTPUT_DIR / "day39_hybrid_risk_results_2.csv",
    "gate": OUTPUT_DIR / "day49_confidence_gate_results_2.csv",
    "cnn_predictions": OUTPUT_DIR / "day80_cnn_predictions_2.csv",
    "cnn_metrics": OUTPUT_DIR / "day80_cnn_evaluation_metrics_2.csv",
    "independent_labels": OUTPUT_DIR / "day87_independently_labeled_data_2.csv"
}

RESULTS_FILE = OUTPUT_DIR / "day60_hybrid_evaluation_2.csv"
COMPARISON_FILE = OUTPUT_DIR / "day60_model_comparison_2.csv"
ALIGNMENT_FILE = OUTPUT_DIR / "day60_data_alignment_2.csv"
PLOT_FILE = OUTPUT_DIR / "day60_hybrid_evaluation_2.png"
REPORT_FILE = OUTPUT_DIR / "day60_hybrid_evaluation_report_2.txt"

TIMESTAMP_CANDIDATES = [
    "time_tag",
    "timestamp",
    "time",
    "datetime",
    "date",
    "time_utc"
]

PREDICTION_CANDIDATES = [
    "prediction",
    "predicted_label",
    "predicted_class",
    "cnn_prediction",
    "predicted_state",
    "predicted_category"
]

LABEL_CANDIDATES = [
    "label",
    "actual_label",
    "true_label",
    "event_label",
    "target",
    "class",
    "space_weather_label"
]

CONFIDENCE_CANDIDATES = [
    "confidence_level",
    "confidence",
    "gate_confidence",
    "confidence_status"
]

ACTION_CANDIDATES = [
    "recommended_action",
    "action",
    "proposed_action"
]

STATUS_CANDIDATES = [
    "decision_status",
    "gate_status",
    "status"
]

RISK_CANDIDATES = [
    "risk_score",
    "hybrid_risk_score",
    "overall_risk",
    "risk"
]

PHYSICS_VELOCITY_CANDIDATES = [
    "velocity_km_s",
    "velocity",
    "cme_velocity_km_s"
]

PHYSICS_DISTANCE_CANDIDATES = [
    "distance_km",
    "distance_solar_radii",
    "distance_rsun"
]


# ------------------------------------------------------------
# 2. GENERAL FILE FUNCTIONS
# ------------------------------------------------------------

def load_csv(path):
    if not path.exists():
        return None

    try:
        return pd.read_csv(path)
    except Exception as error:
        warnings.warn(
            f"Could not read {path.name}: {error}"
        )
        return None


def find_column(data, candidates):
    if data is None or data.empty:
        return None

    normalized = {
        str(column).strip().lower(): column
        for column in data.columns
    }

    for candidate in candidates:
        key = candidate.strip().lower()

        if key in normalized:
            return normalized[key]

    return None


def numeric_series(data, column):
    if data is None or column is None:
        return pd.Series(dtype=float)

    return pd.to_numeric(
        data[column],
        errors="coerce"
    ).replace(
        [np.inf, -np.inf],
        np.nan
    ).dropna()


def safe_mean(values):
    if values is None or len(values) == 0:
        return np.nan

    return float(np.mean(values))


def safe_std(values):
    if values is None or len(values) < 2:
        return np.nan

    return float(np.std(values, ddof=1))


def safe_min(values):
    if values is None or len(values) == 0:
        return np.nan

    return float(np.min(values))


def safe_max(values):
    if values is None or len(values) == 0:
        return np.nan

    return float(np.max(values))


def file_status(data):
    if data is None:
        return "UNAVAILABLE"

    if data.empty:
        return "EMPTY"

    return "AVAILABLE"


# ------------------------------------------------------------
# 3. LOAD ALL DATASETS
# ------------------------------------------------------------

def load_all_datasets():
    datasets = {}

    for name, path in INPUT_FILES.items():
        datasets[name] = load_csv(path)

    return datasets


# ------------------------------------------------------------
# 4. PHYSICS MODEL EVALUATION
# ------------------------------------------------------------

def evaluate_physics(data):
    if data is None:
        return {
            "module": "PHYSICS",
            "status": "UNAVAILABLE",
            "records": 0,
            "mean_velocity_km_s": np.nan,
            "velocity_std_km_s": np.nan,
            "mean_distance_km": np.nan,
            "distance_monotonic": None
        }

    if data.empty:
        return {
            "module": "PHYSICS",
            "status": "EMPTY",
            "records": 0,
            "mean_velocity_km_s": np.nan,
            "velocity_std_km_s": np.nan,
            "mean_distance_km": np.nan,
            "distance_monotonic": None
        }

    velocity_column = find_column(
        data,
        PHYSICS_VELOCITY_CANDIDATES
    )

    distance_column = find_column(
        data,
        PHYSICS_DISTANCE_CANDIDATES
    )

    velocity = numeric_series(
        data,
        velocity_column
    )

    distance = numeric_series(
        data,
        distance_column
    )

    distance_unit = "UNKNOWN"

    if distance_column is not None:
        if distance_column.lower() in [
            "distance_solar_radii",
            "distance_rsun"
        ]:
            distance = distance * 695700.0
            distance_unit = "KM_CONVERTED_FROM_SOLAR_RADII"
        elif distance_column.lower() == "distance_km":
            distance_unit = "KM"

    monotonic = None

    if distance_column is not None:
        ordered_distance = pd.to_numeric(
            data[distance_column],
            errors="coerce"
        ).dropna()

        monotonic = bool(
            ordered_distance.is_monotonic_increasing
        )

    available = (
        velocity_column is not None
        or distance_column is not None
    )

    return {
        "module": "PHYSICS",
        "status": "DESCRIPTIVE_ONLY" if available else "SCHEMA_UNAVAILABLE",
        "records": len(data),
        "mean_velocity_km_s": safe_mean(velocity),
        "velocity_std_km_s": safe_std(velocity),
        "mean_distance_km": safe_mean(distance),
        "distance_unit_handling": distance_unit,
        "distance_monotonic": monotonic
    }


# ------------------------------------------------------------
# 5. RISK ASSESSMENT EVALUATION
# ------------------------------------------------------------

def evaluate_risk(data):
    if data is None:
        return {
            "module": "RISK_ASSESSMENT",
            "status": "UNAVAILABLE",
            "records": 0,
            "mean_risk_score": np.nan,
            "risk_std": np.nan,
            "risk_min": np.nan,
            "risk_max": np.nan
        }

    if data.empty:
        return {
            "module": "RISK_ASSESSMENT",
            "status": "EMPTY",
            "records": 0,
            "mean_risk_score": np.nan,
            "risk_std": np.nan,
            "risk_min": np.nan,
            "risk_max": np.nan
        }

    risk_column = find_column(
        data,
        RISK_CANDIDATES
    )

    values = numeric_series(
        data,
        risk_column
    )

    if risk_column is None or values.empty:
        status = "SCHEMA_UNAVAILABLE"
    else:
        status = "DESCRIPTIVE_ONLY"

    return {
        "module": "RISK_ASSESSMENT",
        "status": status,
        "records": len(data),
        "mean_risk_score": safe_mean(values),
        "risk_std": safe_std(values),
        "risk_min": safe_min(values),
        "risk_max": safe_max(values)
    }


# ------------------------------------------------------------
# 6. CONFIDENCE GATE EVALUATION
# ------------------------------------------------------------

def evaluate_confidence_gate(data):
    if data is None:
        return {
            "module": "CONFIDENCE_GATE",
            "status": "UNAVAILABLE",
            "records": 0,
            "confidence_distribution": {},
            "action_distribution": {},
            "decision_status_distribution": {},
            "low_confidence_without_review": 0
        }

    if data.empty:
        return {
            "module": "CONFIDENCE_GATE",
            "status": "EMPTY",
            "records": 0,
            "confidence_distribution": {},
            "action_distribution": {},
            "decision_status_distribution": {},
            "low_confidence_without_review": 0
        }

    confidence_column = find_column(
        data,
        CONFIDENCE_CANDIDATES
    )

    action_column = find_column(
        data,
        ACTION_CANDIDATES
    )

    status_column = find_column(
        data,
        STATUS_CANDIDATES
    )

    confidence_distribution = {}
    action_distribution = {}
    status_distribution = {}

    if confidence_column is not None:
        confidence_values = (
            data[confidence_column]
            .fillna("UNKNOWN")
            .astype(str)
            .str.upper()
        )

        confidence_distribution = (
            confidence_values.value_counts()
            .to_dict()
        )

    if action_column is not None:
        action_values = (
            data[action_column]
            .fillna("UNKNOWN")
            .astype(str)
            .str.upper()
        )

        # BLOCKED is a status, not an action.
        action_values = action_values.replace(
            {"BLOCKED": "INVALID_ACTION_LABEL"}
        )

        action_distribution = (
            action_values.value_counts()
            .to_dict()
        )

    if status_column is not None:
        status_values = (
            data[status_column]
            .fillna("UNKNOWN")
            .astype(str)
            .str.upper()
        )

        status_distribution = (
            status_values.value_counts()
            .to_dict()
        )

    low_without_review = 0

    if confidence_column is not None:
        confidence_values = (
            data[confidence_column]
            .fillna("UNKNOWN")
            .astype(str)
            .str.upper()
        )

        if status_column is not None:
            status_values = (
                data[status_column]
                .fillna("UNKNOWN")
                .astype(str)
                .str.upper()
            )

            review_mask = status_values.str.contains(
                "REVIEW|HUMAN|DEFER|INVALID|BLOCKED",
                regex=True
            )

            low_mask = confidence_values.isin(
                ["LOW", "INVALID"]
            )

            low_without_review = int(
                (low_mask & ~review_mask).sum()
            )

    return {
        "module": "CONFIDENCE_GATE",
        "status": "DESCRIPTIVE_ONLY",
        "records": len(data),
        "confidence_distribution": confidence_distribution,
        "action_distribution": action_distribution,
        "decision_status_distribution": status_distribution,
        "low_confidence_without_review": low_without_review
    }

# ============================================================
# SOLARGUARD - DAY 60
# HYBRID PHYSICS-AI EVALUATION
# PART 2/2
# Sections 7-13
# ============================================================


# ------------------------------------------------------------
# 7. CNN METRICS EVALUATION
# ------------------------------------------------------------

def evaluate_cnn_metrics(data):
    if data is None:
        return {
            "module": "CNN",
            "status": "UNAVAILABLE",
            "accuracy": np.nan,
            "precision": np.nan,
            "recall": np.nan,
            "f1_score": np.nan,
            "records": 0
        }

    if data.empty:
        return {
            "module": "CNN",
            "status": "EMPTY",
            "accuracy": np.nan,
            "precision": np.nan,
            "recall": np.nan,
            "f1_score": np.nan,
            "records": 0
        }

    metric_column = find_column(
        data,
        ["metric", "name", "evaluation_metric"]
    )

    value_column = find_column(
        data,
        ["value", "score", "metric_value"]
    )

    metric_mapping = {
        "accuracy": ["accuracy", "test_accuracy"],
        "precision": ["precision", "macro_precision"],
        "recall": ["recall", "macro_recall"],
        "f1_score": ["f1", "f1_score", "macro_f1"]
    }

    extracted = {
        "accuracy": np.nan,
        "precision": np.nan,
        "recall": np.nan,
        "f1_score": np.nan
    }

    if metric_column is not None and value_column is not None:
        for _, row in data.iterrows():
            metric_name = str(
                row[metric_column]
            ).strip().lower()

            value = pd.to_numeric(
                pd.Series([row[value_column]]),
                errors="coerce"
            ).iloc[0]

            if pd.isna(value):
                continue

            for target, aliases in metric_mapping.items():
                if metric_name in aliases:
                    extracted[target] = float(value)

    else:
        for target, aliases in metric_mapping.items():
            column = find_column(
                data,
                aliases
            )

            if column is not None:
                values = numeric_series(
                    data,
                    column
                )

                if not values.empty:
                    extracted[target] = float(
                        values.iloc[0]
                    )

    available_metrics = [
        value
        for value in extracted.values()
        if not pd.isna(value)
    ]

    status = (
        "METRICS_AVAILABLE"
        if available_metrics
        else "METRICS_SCHEMA_UNAVAILABLE"
    )

    return {
        "module": "CNN",
        "status": status,
        "accuracy": extracted["accuracy"],
        "precision": extracted["precision"],
        "recall": extracted["recall"],
        "f1_score": extracted["f1_score"],
        "records": len(data)
    }


# ------------------------------------------------------------
# 8. MATCH CNN PREDICTIONS WITH INDEPENDENT LABELS
# ------------------------------------------------------------

def normalize_timestamp(series):
    return pd.to_datetime(
        series,
        errors="coerce",
        utc=True
    )


def calculate_classification_metrics(
    actual,
    predicted
):
    if len(actual) == 0:
        return {
            "accuracy": np.nan,
            "macro_precision": np.nan,
            "macro_recall": np.nan,
            "macro_f1": np.nan,
            "matched_records": 0
        }

    actual = pd.Series(actual).astype(str)
    predicted = pd.Series(predicted).astype(str)

    accuracy = float(
        (actual == predicted).mean()
    )

    classes = sorted(
        set(actual.tolist()) | set(predicted.tolist())
    )

    precision_values = []
    recall_values = []
    f1_values = []

    for class_name in classes:
        true_positive = int(
            (
                (actual == class_name)
                & (predicted == class_name)
            ).sum()
        )

        false_positive = int(
            (
                (actual != class_name)
                & (predicted == class_name)
            ).sum()
        )

        false_negative = int(
            (
                (actual == class_name)
                & (predicted != class_name)
            ).sum()
        )

        precision = (
            true_positive
            / (true_positive + false_positive)
            if true_positive + false_positive > 0
            else 0.0
        )

        recall = (
            true_positive
            / (true_positive + false_negative)
            if true_positive + false_negative > 0
            else 0.0
        )

        f1 = (
            2 * precision * recall
            / (precision + recall)
            if precision + recall > 0
            else 0.0
        )

        precision_values.append(precision)
        recall_values.append(recall)
        f1_values.append(f1)

    return {
        "accuracy": accuracy,
        "macro_precision": float(
            np.mean(precision_values)
        ),
        "macro_recall": float(
            np.mean(recall_values)
        ),
        "macro_f1": float(
            np.mean(f1_values)
        ),
        "matched_records": len(actual)
    }


def evaluate_independent_alignment(
    predictions,
    independent_labels
):
    empty_result = {
        "status": "UNAVAILABLE",
        "matched_records": 0,
        "accuracy": np.nan,
        "macro_precision": np.nan,
        "macro_recall": np.nan,
        "macro_f1": np.nan,
        "timestamp_column_predictions": None,
        "timestamp_column_labels": None,
        "prediction_column": None,
        "label_column": None
    }

    if predictions is None or independent_labels is None:
        return empty_result, pd.DataFrame()

    if predictions.empty or independent_labels.empty:
        empty_result["status"] = "EMPTY_DATASET"
        return empty_result, pd.DataFrame()

    prediction_time = find_column(
        predictions,
        TIMESTAMP_CANDIDATES
    )

    label_time = find_column(
        independent_labels,
        TIMESTAMP_CANDIDATES
    )

    prediction_column = find_column(
        predictions,
        PREDICTION_CANDIDATES
    )

    label_column = find_column(
        independent_labels,
        LABEL_CANDIDATES
    )

    if (
        prediction_time is None
        or label_time is None
        or prediction_column is None
        or label_column is None
    ):
        empty_result["status"] = "REQUIRED_COLUMNS_UNAVAILABLE"
        return empty_result, pd.DataFrame()

    pred = predictions[
        [prediction_time, prediction_column]
    ].copy()

    labels = independent_labels[
        [label_time, label_column]
    ].copy()

    pred.columns = [
        "timestamp",
        "predicted_label"
    ]

    labels.columns = [
        "timestamp",
        "actual_label"
    ]

    pred["timestamp"] = normalize_timestamp(
        pred["timestamp"]
    )

    labels["timestamp"] = normalize_timestamp(
        labels["timestamp"]
    )

    pred["predicted_label"] = (
        pred["predicted_label"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    labels["actual_label"] = (
        labels["actual_label"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    pred = pred.dropna(
        subset=["timestamp"]
    )

    labels = labels.dropna(
        subset=["timestamp"]
    )

    pred = pred[
        pred["predicted_label"].ne("NAN")
    ]

    labels = labels[
        labels["actual_label"].ne("NAN")
    ]

    # Remove duplicate timestamps before merging.
    pred = pred.drop_duplicates(
        subset=["timestamp"],
        keep="last"
    )

    labels = labels.drop_duplicates(
        subset=["timestamp"],
        keep="last"
    )

    matched = pd.merge(
        pred,
        labels,
        on="timestamp",
        how="inner"
    )

    if matched.empty:
        empty_result["status"] = "NO_MATCHED_TIMESTAMPS"

        empty_result["timestamp_column_predictions"] = (
            prediction_time
        )

        empty_result["timestamp_column_labels"] = (
            label_time
        )

        empty_result["prediction_column"] = (
            prediction_column
        )

        empty_result["label_column"] = label_column

        return empty_result, matched

    metrics = calculate_classification_metrics(
        matched["actual_label"],
        matched["predicted_label"]
    )

    result = {
        "status": "INDEPENDENTLY_MATCHED",
        "matched_records": metrics["matched_records"],
        "accuracy": metrics["accuracy"],
        "macro_precision": metrics["macro_precision"],
        "macro_recall": metrics["macro_recall"],
        "macro_f1": metrics["macro_f1"],
        "timestamp_column_predictions": prediction_time,
        "timestamp_column_labels": label_time,
        "prediction_column": prediction_column,
        "label_column": label_column
    }

    matched["correct_prediction"] = (
        matched["actual_label"]
        == matched["predicted_label"]
    )

    return result, matched


# ------------------------------------------------------------
# 9. BUILD MODEL COMPARISON
# ------------------------------------------------------------

def build_model_comparison(
    physics_result,
    risk_result,
    gate_result,
    cnn_result,
    independent_result
):
    rows = []

    rows.append({
        "model": "PHYSICS_ONLY",
        "evaluation_status": physics_result["status"],
        "primary_metric": "mean_velocity_km_s",
        "metric_value": physics_result.get(
            "mean_velocity_km_s",
            np.nan
        ),
        "metric_interpretation": (
            "Descriptive model output, not prediction accuracy."
        )
    })

    rows.append({
        "model": "CNN",
        "evaluation_status": cnn_result["status"],
        "primary_metric": "test_accuracy",
        "metric_value": cnn_result.get(
            "accuracy",
            np.nan
        ),
        "metric_interpretation": (
            "Accuracy against the CNN evaluation dataset. "
            "Training labels may be heuristic."
        )
    })

    rows.append({
        "model": "CNN_INDEPENDENT_LABEL_EVALUATION",
        "evaluation_status": independent_result["status"],
        "primary_metric": "independent_accuracy",
        "metric_value": independent_result.get(
            "accuracy",
            np.nan
        ),
        "metric_interpretation": (
            "Accuracy only on timestamp-matched independent labels."
        )
    })

    rows.append({
        "model": "HYBRID_RISK_ASSESSMENT",
        "evaluation_status": risk_result["status"],
        "primary_metric": "mean_risk_score",
        "metric_value": risk_result.get(
            "mean_risk_score",
            np.nan
        ),
        "metric_interpretation": (
            "Descriptive risk output; not calibrated probability."
        )
    })

    rows.append({
        "model": "DECISION_CONFIDENCE_GATE",
        "evaluation_status": gate_result["status"],
        "primary_metric": "low_confidence_without_review",
        "metric_value": gate_result.get(
            "low_confidence_without_review",
            np.nan
        ),
        "metric_interpretation": (
            "Basic review consistency check."
        )
    })

    return pd.DataFrame(rows)


# ------------------------------------------------------------
# 10. BUILD COMPLETE EVALUATION RESULTS
# ------------------------------------------------------------

def build_evaluation_results(
    datasets,
    physics_result,
    risk_result,
    gate_result,
    cnn_result,
    independent_result
):
    rows = []

    for name, data in datasets.items():
        rows.append({
            "component": name.upper(),
            "file_status": file_status(data),
            "records": (
                len(data)
                if data is not None
                else 0
            )
        })

    rows.extend([
        {
            "component": "PHYSICS_EVALUATION",
            "file_status": physics_result["status"],
            "records": physics_result["records"]
        },
        {
            "component": "RISK_EVALUATION",
            "file_status": risk_result["status"],
            "records": risk_result["records"]
        },
        {
            "component": "CONFIDENCE_GATE_EVALUATION",
            "file_status": gate_result["status"],
            "records": gate_result["records"]
        },
        {
            "component": "CNN_EVALUATION",
            "file_status": cnn_result["status"],
            "records": cnn_result["records"]
        },
        {
            "component": "INDEPENDENT_LABEL_ALIGNMENT",
            "file_status": independent_result["status"],
            "records": independent_result["matched_records"]
        }
    ])

    return pd.DataFrame(rows)


# ------------------------------------------------------------
# 11. CREATE EVALUATION PLOT
# ------------------------------------------------------------

def create_plot(
    physics_result,
    risk_result,
    gate_result,
    cnn_result,
    independent_result
):
    fig, axes = plt.subplots(
        2,
        2,
        figsize=(13, 9)
    )

    # Physics panel
    physics_values = [
        physics_result.get(
            "mean_velocity_km_s",
            np.nan
        ),
        physics_result.get(
            "velocity_std_km_s",
            np.nan
        )
    ]

    physics_labels = [
        "Mean velocity",
        "Velocity standard deviation"
    ]

    valid_physics = [
        (label, value)
        for label, value in zip(
            physics_labels,
            physics_values
        )
        if not pd.isna(value)
    ]

    if valid_physics:
        axes[0, 0].bar(
            [item[0] for item in valid_physics],
            [item[1] for item in valid_physics]
        )

        axes[0, 0].tick_params(
            axis="x",
            rotation=15
        )
    else:
        axes[0, 0].text(
            0.5,
            0.5,
            "Physics metrics unavailable",
            ha="center",
            va="center"
        )

    axes[0, 0].set_title("Physics Model")
    axes[0, 0].set_ylabel("Value (km/s)")

    # Risk panel
    risk_values = [
        risk_result.get("risk_min", np.nan),
        risk_result.get("mean_risk_score", np.nan),
        risk_result.get("risk_max", np.nan)
    ]

    risk_labels = [
        "Minimum",
        "Mean",
        "Maximum"
    ]

    valid_risk = [
        (label, value)
        for label, value in zip(
            risk_labels,
            risk_values
        )
        if not pd.isna(value)
    ]

    if valid_risk:
        axes[0, 1].bar(
            [item[0] for item in valid_risk],
            [item[1] for item in valid_risk]
        )
    else:
        axes[0, 1].text(
            0.5,
            0.5,
            "Risk metrics unavailable",
            ha="center",
            va="center"
        )

    axes[0, 1].set_title("Hybrid Risk Assessment")

    # CNN panel
    cnn_labels = [
        "Accuracy",
        "Precision",
        "Recall",
        "F1"
    ]

    cnn_values = [
        cnn_result.get("accuracy", np.nan),
        cnn_result.get("precision", np.nan),
        cnn_result.get("recall", np.nan),
        cnn_result.get("f1_score", np.nan)
    ]

    valid_cnn = [
        (label, value)
        for label, value in zip(
            cnn_labels,
            cnn_values
        )
        if not pd.isna(value)
    ]

    if valid_cnn:
        axes[1, 0].bar(
            [item[0] for item in valid_cnn],
            [item[1] for item in valid_cnn]
        )

        axes[1, 0].set_ylim(0, 1)
    else:
        axes[1, 0].text(
            0.5,
            0.5,
            "CNN metrics unavailable",
            ha="center",
            va="center"
        )

    axes[1, 0].set_title("CNN Evaluation Metrics")

    # Independent evaluation panel
    independent_accuracy = independent_result.get(
        "accuracy",
        np.nan
    )

    if not pd.isna(independent_accuracy):
        axes[1, 1].bar(
            ["Independent accuracy"],
            [independent_accuracy]
        )

        axes[1, 1].set_ylim(0, 1)
    else:
        axes[1, 1].text(
            0.5,
            0.5,
            "No matched independent labels",
            ha="center",
            va="center"
        )

    axes[1, 1].set_title("Independent CNN Evaluation")

    for axis in axes.flat:
        axis.grid(
            axis="y",
            alpha=0.25
        )

    fig.suptitle(
        "SolarGuard - Day 60 Hybrid Physics-AI Evaluation"
    )

    fig.tight_layout()

    fig.savefig(
        PLOT_FILE,
        dpi=200,
        bbox_inches="tight"
    )

    plt.close(fig)


# ------------------------------------------------------------
# 12. GENERATE SCIENTIFIC REPORT
# ------------------------------------------------------------

def generate_report(
    datasets,
    physics_result,
    risk_result,
    gate_result,
    cnn_result,
    independent_result,
    comparison_df
):
    lines = []

    lines.append("SOLARGUARD - DAY 60")
    lines.append("HYBRID PHYSICS-AI EVALUATION")
    lines.append("=" * 65)
    lines.append("")

    lines.append("1. DATA AVAILABILITY")
    lines.append("-" * 65)

    for name, data in datasets.items():
        lines.append(
            f"{name}: {file_status(data)}"
        )

    lines.append("")
    lines.append("2. PHYSICS MODEL")
    lines.append("-" * 65)

    for key, value in physics_result.items():
        lines.append(f"{key}: {value}")

    lines.append("")
    lines.append("3. HYBRID RISK ASSESSMENT")
    lines.append("-" * 65)

    for key, value in risk_result.items():
        lines.append(f"{key}: {value}")

    lines.append("")
    lines.append("4. DECISION CONFIDENCE GATE")
    lines.append("-" * 65)

    for key, value in gate_result.items():
        lines.append(f"{key}: {value}")

    lines.append("")
    lines.append("5. CNN EVALUATION")
    lines.append("-" * 65)

    for key, value in cnn_result.items():
        lines.append(f"{key}: {value}")

    lines.append("")
    lines.append("6. INDEPENDENT LABEL EVALUATION")
    lines.append("-" * 65)

    for key, value in independent_result.items():
        lines.append(f"{key}: {value}")

    lines.append("")
    lines.append("7. MODEL COMPARISON")
    lines.append("-" * 65)

    for _, row in comparison_df.iterrows():
        lines.append(
            f"{row['model']}: "
            f"{row['evaluation_status']}"
        )

        lines.append(
            f"Metric: {row['primary_metric']}"
        )

        lines.append(
            f"Value: {row['metric_value']}"
        )

        lines.append(
            f"Interpretation: {row['metric_interpretation']}"
        )

        lines.append("")

    lines.append("8. SCIENTIFIC INTERPRETATION")
    lines.append("-" * 65)

    lines.append(
        "The Physics module provides outputs from a simplified "
        "Drag-Based Model."
    )

    lines.append(
        "The CNN metrics describe performance on the available "
        "evaluation dataset."
    )

    lines.append(
        "CNN labels generated through heuristic rules are not "
        "equivalent to independently verified space-weather events."
    )

    lines.append(
        "Independent CNN evaluation is reported only when "
        "prediction timestamps can be matched to independent labels."
    )

    lines.append(
        "Physics outputs, CNN classification metrics, risk scores "
        "and confidence-gate checks measure different properties."
    )

    lines.append(
        "Their numerical values must not be directly averaged "
        "or ranked as if they were the same metric."
    )

    lines.append("")
    lines.append("9. LIMITATIONS")
    lines.append("-" * 65)

    lines.append(
        "The DBM is a simplified physical model and is not "
        "validated here against an independent CME trajectory."
    )

    lines.append(
        "The CNN may learn patterns in heuristic labels rather "
        "than independently verified forecasting targets."
    )

    lines.append(
        "The hybrid risk score is not a calibrated probability."
    )

    lines.append(
        "The confidence gate is evaluated through basic consistency "
        "checks and not through a complete operational safety study."
    )

    lines.append(
        "The language assistant is not treated as a measurement "
        "or forecasting model."
    )

    lines.append(
        "The system remains a research prototype and does not "
        "control real spacecraft."
    )

    lines.append(
        "Human operators retain final decision authority."
    )

    lines.append("")
    lines.append("10. CONCLUSION")
    lines.append("-" * 65)

    if independent_result["status"] == "INDEPENDENTLY_MATCHED":
        lines.append(
            "Timestamp-matched independent CNN evaluation was completed."
        )
    else:
        lines.append(
            "Independent CNN evaluation remains inconclusive because "
            "suitable timestamp-matched labels were unavailable."
        )

    lines.append(
        "The current results support a descriptive integration "
        "assessment, not a claim of validated hybrid forecasting."
    )

    REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


# ------------------------------------------------------------
# 13. MAIN EXECUTION
# ------------------------------------------------------------

def run():
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("Starting Day 60 Hybrid Physics-AI Evaluation...")

    datasets = load_all_datasets()

    print("")
    print("Input file status:")

    for name, data in datasets.items():
        print(f"{name}: {file_status(data)}")

    physics_result = evaluate_physics(
        datasets["physics"]
    )

    risk_result = evaluate_risk(
        datasets["risk"]
    )

    gate_result = evaluate_confidence_gate(
        datasets["gate"]
    )

    cnn_result = evaluate_cnn_metrics(
        datasets["cnn_metrics"]
    )

    independent_result, matched_data = (
        evaluate_independent_alignment(
            datasets["cnn_predictions"],
            datasets["independent_labels"]
        )
    )

    comparison_df = build_model_comparison(
        physics_result,
        risk_result,
        gate_result,
        cnn_result,
        independent_result
    )

    results_df = build_evaluation_results(
        datasets,
        physics_result,
        risk_result,
        gate_result,
        cnn_result,
        independent_result
    )

    results_df.to_csv(
        RESULTS_FILE,
        index=False
    )

    comparison_df.to_csv(
        COMPARISON_FILE,
        index=False
    )

    if matched_data.empty:
        alignment_output = pd.DataFrame(
            columns=[
                "timestamp",
                "predicted_label",
                "actual_label",
                "correct_prediction"
            ]
        )
    else:
        alignment_output = matched_data.copy()

    alignment_output.to_csv(
        ALIGNMENT_FILE,
        index=False
    )

    create_plot(
        physics_result,
        risk_result,
        gate_result,
        cnn_result,
        independent_result
    )

    generate_report(
        datasets,
        physics_result,
        risk_result,
        gate_result,
        cnn_result,
        independent_result,
        comparison_df
    )

    print("")
    print("Day 60 completed.")

    print(f"Evaluation: {RESULTS_FILE}")
    print(f"Comparison: {COMPARISON_FILE}")
    print(f"Alignment: {ALIGNMENT_FILE}")
    print(f"Plot: {PLOT_FILE}")
    print(f"Report: {REPORT_FILE}")

    print("")
    print(
        "Independent evaluation status: "
        f"{independent_result['status']}"
    )

    print(
        "Matched independent records: "
        f"{independent_result['matched_records']}"
    )


if __name__ == "__main__":
    run()