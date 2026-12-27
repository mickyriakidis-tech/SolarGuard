from pathlib import Path
import json
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# SOLARGUARD DAY 63
# PHYSICS VS MACHINE LEARNING COMPARISON
# PART 1 OF 2
# ============================================================

warnings.filterwarnings("ignore", category=FutureWarning)

OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PHYSICS_FILE = OUTPUT_DIR / "day36_integrated_dbm_results_2.csv"
CNN_FILE = OUTPUT_DIR / "day62_cnn_predictions_normalized_2.csv"
CNN_METRICS_FILE = OUTPUT_DIR / "day62_cnn_metrics_normalized_2.csv"
RISK_FILE = OUTPUT_DIR / "day39_hybrid_risk_results_2.csv"
GATE_FILE = OUTPUT_DIR / "day49_decision_gate_results_2.csv"
QUALITY_FILE = OUTPUT_DIR / "day30_validation_results_2.csv"

OUTPUT_COMPONENTS = OUTPUT_DIR / "day63_model_component_comparison_2.csv"
OUTPUT_COVERAGE = OUTPUT_DIR / "day63_data_coverage_2.csv"
OUTPUT_ALIGNMENT = OUTPUT_DIR / "day63_model_alignment_2.csv"
OUTPUT_METRICS = OUTPUT_DIR / "day63_comparison_metrics_2.csv"
OUTPUT_PLOT = OUTPUT_DIR / "day63_physics_ml_comparison_2.png"
OUTPUT_METADATA = OUTPUT_DIR / "day63_comparison_metadata_2.json"
OUTPUT_REPORT = OUTPUT_DIR / "day63_comparison_report_2.txt"

TIMESTAMP_CANDIDATES = [
    "timestamp",
    "time",
    "time_tag",
    "datetime",
    "date_time",
    "cnn_timestamp",
]

PREDICTION_CANDIDATES = [
    "predicted_class",
    "predicted_label",
    "prediction",
    "predicted_state",
]

CONFIDENCE_CANDIDATES = [
    "prediction_confidence",
    "confidence",
    "max_probability",
    "probability",
]

VELOCITY_CANDIDATES = [
    "velocity_km_s",
    "dbm_velocity",
    "cme_velocity",
]

DISTANCE_KM_CANDIDATES = [
    "distance_km",
    "dbm_distance_km",
]

DISTANCE_RS_CANDIDATES = [
    "distance_solar_radii",
    "distance_rsun",
]

RISK_CANDIDATES = [
    "risk_score",
    "hybrid_risk_score",
]

CONFIDENCE_STATUS_CANDIDATES = [
    "confidence_status",
]

ACTION_CANDIDATES = [
    "recommended_action",
]

DECISION_STATUS_CANDIDATES = [
    "decision_status",
]


def load_csv(path):
    """Load an input file without inventing missing data."""
    if not path.exists():
        print(f"Input unavailable: {path.name}")
        return None

    try:
        data = pd.read_csv(path)
        print(f"Loaded {path.name}: {len(data)} records")
        return data
    except Exception as error:
        print(f"Could not read {path.name}: {error}")
        return None


def find_column(data, candidates):
    """Find a column using case-insensitive aliases."""
    if data is None or data.empty:
        return None

    lookup = {
        str(column).strip().lower(): column
        for column in data.columns
    }

    for candidate in candidates:
        if candidate.lower() in lookup:
            return lookup[candidate.lower()]

    return None


def numeric_values(data, candidates):
    """Extract numeric values and their source column."""
    column = find_column(data, candidates)

    if column is None:
        return pd.Series(dtype="float64"), None

    values = pd.to_numeric(
        data[column],
        errors="coerce",
    ).dropna()

    return values, str(column)


def latest_numeric(data, candidates):
    """Extract the latest available numeric value."""
    values, column = numeric_values(data, candidates)

    if values.empty:
        return np.nan, column

    return float(values.iloc[-1]), column


def latest_label(data, candidates):
    """Extract the latest available categorical value."""
    column = find_column(data, candidates)

    if column is None:
        return None, None

    values = (
        data[column]
        .dropna()
        .astype(str)
        .str.strip()
    )

    values = values[values != ""]

    if values.empty:
        return None, str(column)

    return str(values.iloc[-1]), str(column)


def timestamp_series(data):
    """Parse the first available timestamp column as UTC."""
    column = find_column(data, TIMESTAMP_CANDIDATES)

    if column is None:
        return pd.Series(
            dtype="datetime64[ns, UTC]"
        ), None

    values = pd.to_datetime(
        data[column],
        errors="coerce",
        utc=True,
    )

    return values, str(column)


def inspect_physics(data):
    """Summarize available Physics model outputs."""
    if data is None or data.empty:
        return {
            "available": False,
            "records": 0,
            "velocity_records": 0,
            "distance_records": 0,
            "velocity_mean": np.nan,
            "velocity_min": np.nan,
            "velocity_max": np.nan,
            "velocity_latest": np.nan,
            "distance_latest": np.nan,
            "distance_unit": None,
            "timestamp_column": None,
            "valid_timestamps": 0,
        }

    velocity, velocity_column = numeric_values(
        data,
        VELOCITY_CANDIDATES,
    )

    distance_km, distance_km_column = numeric_values(
        data,
        DISTANCE_KM_CANDIDATES,
    )

    distance_rs, distance_rs_column = numeric_values(
        data,
        DISTANCE_RS_CANDIDATES,
    )

    timestamps, timestamp_column = timestamp_series(data)

    if distance_km_column is not None:
        distance_latest = (
            float(distance_km.iloc[-1])
            if not distance_km.empty else np.nan
        )
        distance_unit = "km"

    elif distance_rs_column is not None:
        distance_latest = (
            float(distance_rs.iloc[-1])
            if not distance_rs.empty else np.nan
        )
        distance_unit = "solar_radii"

    else:
        distance_latest = np.nan
        distance_unit = None

    return {
        "available": True,
        "records": int(len(data)),
        "velocity_records": int(len(velocity)),
        "distance_records": int(
            len(distance_km) if distance_km_column
            else len(distance_rs)
        ),
        "velocity_mean": (
            float(velocity.mean()) if not velocity.empty else np.nan
        ),
        "velocity_min": (
            float(velocity.min()) if not velocity.empty else np.nan
        ),
        "velocity_max": (
            float(velocity.max()) if not velocity.empty else np.nan
        ),
        "velocity_latest": (
            float(velocity.iloc[-1]) if not velocity.empty else np.nan
        ),
        "distance_latest": distance_latest,
        "distance_unit": distance_unit,
        "timestamp_column": timestamp_column,
        "valid_timestamps": int(timestamps.notna().sum()),
        "velocity_source_column": velocity_column,
    }


def inspect_cnn(data, metrics_data):
    """Summarize CNN prediction and evaluation availability."""
    if data is None or data.empty:
        prediction_count = 0
        classes = []
        confidence_count = 0
        timestamps = pd.Series(dtype="datetime64[ns, UTC]")
    else:
        prediction_column = find_column(
            data,
            PREDICTION_CANDIDATES,
        )

        confidence_column = find_column(
            data,
            CONFIDENCE_CANDIDATES,
        )

        if prediction_column is not None:
            predictions = (
                data[prediction_column]
                .dropna()
                .astype(str)
                .str.strip()
            )
            predictions = predictions[predictions != ""]
            prediction_count = int(len(predictions))
            classes = sorted(predictions.unique().tolist())
        else:
            prediction_count = 0
            classes = []

        if confidence_column is not None:
            confidence_values = pd.to_numeric(
                data[confidence_column],
                errors="coerce",
            ).dropna()
            confidence_count = int(len(confidence_values))
        else:
            confidence_count = 0

        timestamps, _ = timestamp_series(data)

    metric_count = (
        int(len(metrics_data))
        if metrics_data is not None
        else 0
    )

    return {
        "available": prediction_count > 0,
        "prediction_records": prediction_count,
        "predicted_classes": classes,
        "confidence_records": confidence_count,
        "metric_records": metric_count,
        "valid_timestamps": int(timestamps.notna().sum()),
        "timestamp_values": timestamps,
    }


def inspect_risk_and_gate(risk_data, gate_data):
    """Summarize Risk Assessment and Confidence Gate outputs."""
    risk_score, risk_column = latest_numeric(
        risk_data,
        RISK_CANDIDATES,
    )

    confidence, confidence_column = latest_label(
        gate_data,
        CONFIDENCE_STATUS_CANDIDATES,
    )

    action, action_column = latest_label(
        gate_data,
        ACTION_CANDIDATES,
    )

    decision_status, status_column = latest_label(
        gate_data,
        DECISION_STATUS_CANDIDATES,
    )

    return {
        "risk_available": pd.notna(risk_score),
        "risk_score": risk_score,
        "risk_column": risk_column,
        "gate_available": confidence is not None,
        "confidence_status": confidence,
        "recommended_action": action,
        "decision_status": decision_status,
        "confidence_column": confidence_column,
        "action_column": action_column,
        "status_column": status_column,
    }


def inspect_data_quality(data):
    """Summarize available data validation records."""
    if data is None or data.empty:
        return {
            "available": False,
            "records": 0,
            "valid_records": 0,
            "validation_column": None,
        }

    status_column = find_column(
        data,
        ["validation_status", "record_status", "status"],
    )

    if status_column is None:
        valid_records = 0
    else:
        statuses = (
            data[status_column]
            .astype(str)
            .str.upper()
        )
        valid_records = int(
            statuses.isin(["VALID", "VALID_RECORD"]).sum()
        )

    return {
        "available": True,
        "records": int(len(data)),
        "valid_records": valid_records,
        "validation_column": (
            str(status_column)
            if status_column is not None
            else None
        ),
    }

# ============================================================
# SOLARGUARD DAY 63
# PHYSICS VS MACHINE LEARNING COMPARISON
# PART 2 OF 2
# ============================================================


def build_component_comparison(
    physics,
    cnn,
    risk_gate,
    quality,
):
    """Create a component-level comparison table."""

    rows = [
        {
            "component": "PHYSICS_DBM",
            "availability": (
                "AVAILABLE" if physics["available"]
                else "NOT_AVAILABLE"
            ),
            "records": physics["records"],
            "primary_output": "CME velocity",
            "latest_value": physics["velocity_latest"],
            "unit": "km/s",
            "scientific_interpretation": (
                "Simulated CME propagation output."
            ),
        },
        {
            "component": "CNN",
            "availability": (
                "AVAILABLE" if cnn["available"]
                else "CNN_NOT_AVAILABLE"
            ),
            "records": cnn["prediction_records"],
            "primary_output": "Predicted class",
            "latest_value": np.nan,
            "unit": "categorical",
            "scientific_interpretation": (
                "Machine learning predictions; "
                "independent validity must be evaluated."
            ),
        },
        {
            "component": "HYBRID_RISK",
            "availability": (
                "AVAILABLE" if risk_gate["risk_available"]
                else "NOT_AVAILABLE"
            ),
            "records": 1 if risk_gate["risk_available"] else 0,
            "primary_output": "Risk score",
            "latest_value": risk_gate["risk_score"],
            "unit": "source-defined scale",
            "scientific_interpretation": (
                "Risk assessment output; not a calibrated probability."
            ),
        },
        {
            "component": "CONFIDENCE_GATE",
            "availability": (
                "AVAILABLE" if risk_gate["gate_available"]
                else "NOT_AVAILABLE"
            ),
            "records": 1 if risk_gate["gate_available"] else 0,
            "primary_output": "Confidence status",
            "latest_value": np.nan,
            "unit": "categorical",
            "scientific_interpretation": (
                str(risk_gate["confidence_status"])
            ),
        },
        {
            "component": "DATA_VALIDATION",
            "availability": (
                "AVAILABLE" if quality["available"]
                else "NOT_AVAILABLE"
            ),
            "records": quality["records"],
            "primary_output": "Valid records",
            "latest_value": quality["valid_records"],
            "unit": "records",
            "scientific_interpretation": (
                "Data quality summary; not model performance."
            ),
        },
    ]

    return pd.DataFrame(rows)


def build_coverage_table(
    physics,
    cnn,
    risk_gate,
    quality,
):
    """Create a table describing the available data coverage."""

    rows = [
        {
            "dataset": "Physics DBM",
            "records": physics["records"],
            "valid_timestamps": physics["valid_timestamps"],
            "available": physics["available"],
        },
        {
            "dataset": "CNN Predictions",
            "records": cnn["prediction_records"],
            "valid_timestamps": cnn["valid_timestamps"],
            "available": cnn["available"],
        },
        {
            "dataset": "Risk Assessment",
            "records": 1 if risk_gate["risk_available"] else 0,
            "valid_timestamps": 0,
            "available": risk_gate["risk_available"],
        },
        {
            "dataset": "Confidence Gate",
            "records": 1 if risk_gate["gate_available"] else 0,
            "valid_timestamps": 0,
            "available": risk_gate["gate_available"],
        },
        {
            "dataset": "Data Validation",
            "records": quality["records"],
            "valid_timestamps": 0,
            "available": quality["available"],
        },
    ]

    return pd.DataFrame(rows)


def build_alignment_table(physics_data, cnn_data):
    """
    Find exact timestamp intersections.

    This measures temporal overlap only.
    It does not imply prediction agreement or model accuracy.
    """

    columns = [
        "matched_timestamp",
        "physics_records",
        "cnn_records",
        "alignment_type",
    ]

    if (
        physics_data is None
        or cnn_data is None
        or physics_data.empty
        or cnn_data.empty
    ):
        return pd.DataFrame(columns=columns)

    physics_times, _ = timestamp_series(physics_data)
    cnn_times, _ = timestamp_series(cnn_data)

    physics_valid = physics_times.dropna()
    cnn_valid = cnn_times.dropna()

    if physics_valid.empty or cnn_valid.empty:
        return pd.DataFrame(columns=columns)

    physics_counts = physics_valid.value_counts()
    cnn_counts = cnn_valid.value_counts()

    common_times = sorted(
        set(physics_counts.index).intersection(
            set(cnn_counts.index)
        )
    )

    rows = []

    for timestamp in common_times:
        rows.append({
            "matched_timestamp": timestamp,
            "physics_records": int(physics_counts[timestamp]),
            "cnn_records": int(cnn_counts[timestamp]),
            "alignment_type": "EXACT_UTC_TIMESTAMP",
        })

    return pd.DataFrame(rows, columns=columns)


def extract_metric_values(metrics_data):
    """Return the available CNN metrics without inventing missing values."""

    if metrics_data is None or metrics_data.empty:
        return pd.DataFrame(
            columns=["metric_name", "metric_value"]
        )

    required = {"metric_name", "metric_value"}

    if not required.issubset(metrics_data.columns):
        return pd.DataFrame(
            columns=["metric_name", "metric_value"]
        )

    result = metrics_data.copy()

    result["metric_name"] = (
        result["metric_name"]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    result["metric_value"] = pd.to_numeric(
        result["metric_value"],
        errors="coerce",
    )

    result = result.dropna(
        subset=["metric_name", "metric_value"]
    )

    return result.reset_index(drop=True)


def build_comparison_metrics(
    physics,
    cnn,
    alignment,
    metrics_data,
):
    """Create descriptive comparison metrics."""

    normalized_metrics = extract_metric_values(
        metrics_data
    )

    if normalized_metrics.empty:
        cnn_accuracy = np.nan
        cnn_macro_f1 = np.nan
    else:
        accuracy_rows = normalized_metrics[
            normalized_metrics["metric_name"].str.contains(
                "accuracy",
                na=False,
            )
        ]

        f1_rows = normalized_metrics[
            normalized_metrics["metric_name"].str.contains(
                "f1",
                na=False,
            )
        ]

        cnn_accuracy = (
            float(accuracy_rows.iloc[0]["metric_value"])
            if not accuracy_rows.empty
            else np.nan
        )

        cnn_macro_f1 = (
            float(f1_rows.iloc[0]["metric_value"])
            if not f1_rows.empty
            else np.nan
        )

    result = {
        "physics_records": physics["records"],
        "physics_velocity_records": physics["velocity_records"],
        "physics_velocity_mean_km_s": physics["velocity_mean"],
        "physics_velocity_min_km_s": physics["velocity_min"],
        "physics_velocity_max_km_s": physics["velocity_max"],
        "cnn_prediction_records": cnn["prediction_records"],
        "cnn_confidence_records": cnn["confidence_records"],
        "cnn_accuracy_source_metric": cnn_accuracy,
        "cnn_macro_f1_source_metric": cnn_macro_f1,
        "exact_timestamp_matches": int(len(alignment)),
        "direct_accuracy_comparison_possible": False,
    }

    return pd.DataFrame([result])


def create_comparison_plot(
    component_comparison,
    coverage,
):
    """Visualize availability and record coverage."""

    figure, axes = plt.subplots(
        1,
        2,
        figsize=(14, 6),
    )

    available_values = [
        1 if value == "AVAILABLE" else 0
        for value in component_comparison["availability"]
    ]

    axes[0].barh(
        component_comparison["component"],
        available_values,
    )

    axes[0].set_xlim(0, 1.2)
    axes[0].set_xticks([0, 1])
    axes[0].set_xticklabels([
        "Unavailable",
        "Available",
    ])
    axes[0].set_title("Model Component Availability")
    axes[0].grid(axis="x", alpha=0.25)

    axes[1].bar(
        coverage["dataset"],
        coverage["records"],
    )

    axes[1].set_title("Available Records by Dataset")
    axes[1].set_ylabel("Record count")
    axes[1].tick_params(
        axis="x",
        rotation=35,
    )
    axes[1].grid(axis="y", alpha=0.25)

    figure.suptitle(
        "SolarGuard Day 63 - Physics vs ML Comparison"
    )

    figure.tight_layout()
    figure.savefig(
        OUTPUT_PLOT,
        dpi=160,
        bbox_inches="tight",
    )
    plt.close(figure)


def generate_report(
    physics,
    cnn,
    risk_gate,
    quality,
    component_comparison,
    coverage,
    alignment,
    comparison_metrics,
):
    """Generate the scientific comparison report."""

    metric_row = comparison_metrics.iloc[0]

    lines = [
        "SOLARGUARD - DAY 63 PHYSICS VS ML COMPARISON",
        "=" * 68,
        "",
        "1. COMPONENT AVAILABILITY",
        "-" * 68,
    ]

    for _, row in component_comparison.iterrows():
        lines.append(
            f"{row['component']}: {row['availability']} "
            f"({row['records']} records)"
        )

    lines.extend([
        "",
        "2. PHYSICS MODEL",
        "-" * 68,
        f"Available: {physics['available']}",
        f"Records: {physics['records']}",
        f"Velocity records: {physics['velocity_records']}",
        f"Mean velocity: {physics['velocity_mean']}",
        f"Latest velocity: {physics['velocity_latest']}",
        f"Distance unit: {physics['distance_unit']}",
        "",
        "3. MACHINE LEARNING MODEL",
        "-" * 68,
        f"CNN available: {cnn['available']}",
        f"CNN predictions: {cnn['prediction_records']}",
        f"CNN classes: {cnn['predicted_classes']}",
        f"Confidence records: {cnn['confidence_records']}",
        f"CNN metric records: {cnn['metric_records']}",
        f"Source accuracy metric: {metric_row['cnn_accuracy_source_metric']}",
        f"Source macro F1 metric: {metric_row['cnn_macro_f1_source_metric']}",
        "",
        "4. HYBRID RISK AND CONFIDENCE GATE",
        "-" * 68,
        f"Risk available: {risk_gate['risk_available']}",
        f"Risk score: {risk_gate['risk_score']}",
        f"Gate available: {risk_gate['gate_available']}",
        f"Confidence status: {risk_gate['confidence_status']}",
        f"Recommended action: {risk_gate['recommended_action']}",
        f"Decision status: {risk_gate['decision_status']}",
        "",
        "5. DATA COVERAGE",
        "-" * 68,
    ])

    for _, row in coverage.iterrows():
        lines.append(
            f"{row['dataset']}: {row['records']} records"
        )

    lines.extend([
        "",
        "6. TEMPORAL ALIGNMENT",
        "-" * 68,
        f"Exact Physics-CNN timestamp matches: {len(alignment)}",
        f"Direct accuracy comparison possible: "
        f"{metric_row['direct_accuracy_comparison_possible']}",
        "",
        "7. SCIENTIFIC INTERPRETATION",
        "-" * 68,
    ])

    if not cnn["available"]:
        lines.append(
            "CNN_NOT_AVAILABLE: No valid CNN predictions were found. "
            "A Physics-versus-CNN performance comparison cannot "
            "currently be completed."
        )
    else:
        lines.append(
            "CNN predictions are available. Their validity must be "
            "evaluated using independent labels and a common test set."
        )

    if alignment.empty:
        lines.append(
            "No exact timestamp overlap was identified between "
            "the available Physics and CNN records."
        )
    else:
        lines.append(
            f"{len(alignment)} exact timestamp intersections were found. "
            "These indicate temporal overlap only."
        )

    lines.extend([
        "",
        "8. SCIENTIFIC LIMITATIONS",
        "-" * 68,
        "- DBM outputs describe a simplified physical simulation.",
        "- CNN outputs require independent evaluation.",
        "- Different output types cannot be ranked using raw values.",
        "- CNN accuracy cannot be compared directly with DBM velocity.",
        "- Exact timestamp overlap does not establish model agreement.",
        "- Historical and simulated data must retain separate provenance.",
        "- Risk scores are not automatically calibrated probabilities.",
        "- Confidence status represents evidence sufficiency.",
        "- This comparison does not establish operational forecasting skill.",
        "",
        "9. OUTPUT FILES",
        "-" * 68,
        OUTPUT_COMPONENTS.name,
        OUTPUT_COVERAGE.name,
        OUTPUT_ALIGNMENT.name,
        OUTPUT_METRICS.name,
        OUTPUT_PLOT.name,
        OUTPUT_METADATA.name,
        OUTPUT_REPORT.name,
        "",
        "END OF DAY 63 REPORT",
    ])

    with open(
        OUTPUT_REPORT,
        "w",
        encoding="utf-8",
    ) as file:
        file.write("\n".join(lines))


def save_metadata(
    physics,
    cnn,
    risk_gate,
    quality,
    alignment,
):
    """Save machine-readable comparison metadata."""

    metadata = {
        "day": 63,
        "module": "Physics vs ML Comparison",
        "physics_input": PHYSICS_FILE.name,
        "cnn_input": CNN_FILE.name,
        "cnn_metrics_input": CNN_METRICS_FILE.name,
        "risk_input": RISK_FILE.name,
        "gate_input": GATE_FILE.name,
        "quality_input": QUALITY_FILE.name,
        "physics_available": physics["available"],
        "cnn_available": cnn["available"],
        "risk_available": risk_gate["risk_available"],
        "gate_available": risk_gate["gate_available"],
        "quality_available": quality["available"],
        "exact_timestamp_matches": int(len(alignment)),
        "direct_performance_ranking_performed": False,
        "common_independent_test_set_verified": False,
        "scientific_note": (
            "This is a descriptive component and data coverage comparison. "
            "It is not a fair predictive performance benchmark."
        ),
    }

    with open(
        OUTPUT_METADATA,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            metadata,
            file,
            indent=4,
            ensure_ascii=False,
            default=str,
        )


def run_day63():
    print("Starting SolarGuard Day 63...")
    print("Physics vs Machine Learning Comparison")

    physics_data = load_csv(PHYSICS_FILE)
    cnn_data = load_csv(CNN_FILE)
    cnn_metrics_data = load_csv(CNN_METRICS_FILE)
    risk_data = load_csv(RISK_FILE)
    gate_data = load_csv(GATE_FILE)
    quality_data = load_csv(QUALITY_FILE)

    physics = inspect_physics(physics_data)

    cnn = inspect_cnn(
        cnn_data,
        cnn_metrics_data,
    )

    risk_gate = inspect_risk_and_gate(
        risk_data,
        gate_data,
    )

    quality = inspect_data_quality(
        quality_data
    )

    component_comparison = build_component_comparison(
        physics,
        cnn,
        risk_gate,
        quality,
    )

    coverage = build_coverage_table(
        physics,
        cnn,
        risk_gate,
        quality,
    )

    alignment = build_alignment_table(
        physics_data,
        cnn_data,
    )

    comparison_metrics = build_comparison_metrics(
        physics,
        cnn,
        alignment,
        cnn_metrics_data,
    )

    component_comparison.to_csv(
        OUTPUT_COMPONENTS,
        index=False,
    )

    coverage.to_csv(
        OUTPUT_COVERAGE,
        index=False,
    )

    alignment.to_csv(
        OUTPUT_ALIGNMENT,
        index=False,
    )

    comparison_metrics.to_csv(
        OUTPUT_METRICS,
        index=False,
    )

    create_comparison_plot(
        component_comparison,
        coverage,
    )

    save_metadata(
        physics,
        cnn,
        risk_gate,
        quality,
        alignment,
    )

    generate_report(
        physics,
        cnn,
        risk_gate,
        quality,
        component_comparison,
        coverage,
        alignment,
        comparison_metrics,
    )

    print("\nDay 63 completed successfully.")
    print(f"Component comparison: {OUTPUT_COMPONENTS}")
    print(f"Data coverage: {OUTPUT_COVERAGE}")
    print(f"Model alignment: {OUTPUT_ALIGNMENT}")
    print(f"Comparison metrics: {OUTPUT_METRICS}")
    print(f"Plot: {OUTPUT_PLOT}")
    print(f"Metadata: {OUTPUT_METADATA}")
    print(f"Report: {OUTPUT_REPORT}")

    if cnn["available"]:
        print("CNN status: AVAILABLE")
    else:
        print("CNN status: CNN_NOT_AVAILABLE")

    print(f"Exact timestamp matches: {len(alignment)}")


if __name__ == "__main__":
    run_day63()