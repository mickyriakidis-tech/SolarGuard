from pathlib import Path
import json
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# SOLARGUARD DAY 62
# MACHINE LEARNING MODEL INTEGRATION
# PART 1 OF 2
# Part 2 continues directly below this code.
# ============================================================

warnings.filterwarnings("ignore", category=FutureWarning)

OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PHYSICS_FILE = OUTPUT_DIR / "day36_integrated_dbm_results_2.csv"
RISK_FILE = OUTPUT_DIR / "day39_hybrid_risk_results_2.csv"
GATE_FILE = OUTPUT_DIR / "day49_decision_gate_results_2.csv"

CNN_PREDICTIONS_FILE = OUTPUT_DIR / "day80_cnn_predictions_2.csv"
CNN_METRICS_FILE = OUTPUT_DIR / "day80_cnn_evaluation_metrics_2.csv"

OUTPUT_STATUS = OUTPUT_DIR / "day62_ml_integration_status_2.csv"
OUTPUT_SNAPSHOT = OUTPUT_DIR / "day62_ml_system_snapshot_2.csv"
OUTPUT_PREDICTIONS = OUTPUT_DIR / "day62_cnn_predictions_normalized_2.csv"
OUTPUT_METRICS = OUTPUT_DIR / "day62_cnn_metrics_normalized_2.csv"
OUTPUT_COMPARISON = OUTPUT_DIR / "day62_model_component_comparison_2.csv"
OUTPUT_PLOT = OUTPUT_DIR / "day62_ml_integration_2.png"
OUTPUT_METADATA = OUTPUT_DIR / "day62_ml_integration_metadata_2.json"
OUTPUT_REPORT = OUTPUT_DIR / "day62_ml_integration_report_2.txt"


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
    "cnn_prediction",
]

CONFIDENCE_CANDIDATES = [
    "prediction_confidence",
    "confidence",
    "max_probability",
    "probability",
    "confidence_score",
]

METRIC_NAME_CANDIDATES = [
    "metric",
    "metric_name",
    "name",
]

METRIC_VALUE_CANDIDATES = [
    "value",
    "metric_value",
    "score",
]

GATE_CONFIDENCE_CANDIDATES = [
    "confidence_status",
]

GATE_ACTION_CANDIDATES = [
    "recommended_action",
]

GATE_STATUS_CANDIDATES = [
    "decision_status",
]

RISK_SCORE_CANDIDATES = [
    "risk_score",
    "hybrid_risk_score",
]

PHYSICS_VELOCITY_CANDIDATES = [
    "velocity_km_s",
    "dbm_velocity",
    "cme_velocity",
]

PHYSICS_DISTANCE_CANDIDATES = [
    "distance_km",
    "distance_solar_radii",
    "distance_rsun",
]


def load_csv(path, required=False):
    """Load a CSV file and handle unavailable optional inputs."""

    if not path.exists():
        print(f"Input file not found: {path.name}")

        if required:
            raise FileNotFoundError(path)

        return None

    try:
        data = pd.read_csv(path)
        print(f"Loaded {path.name}: {len(data)} records")
        return data

    except Exception as error:
        print(f"Could not read {path.name}: {error}")

        if required:
            raise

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


def get_latest_numeric(data, candidates):
    """Extract the latest available numeric value."""

    if data is None or data.empty:
        return np.nan, None

    column = find_column(data, candidates)

    if column is None:
        return np.nan, None

    values = pd.to_numeric(
        data[column],
        errors="coerce",
    ).dropna()

    if values.empty:
        return np.nan, str(column)

    return float(values.iloc[-1]), str(column)


def get_latest_label(data, candidates):
    """Extract the latest non-empty categorical value."""

    if data is None or data.empty:
        return None, None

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


def load_cnn_predictions():
    """Load and normalize available CNN prediction records."""

    data = load_csv(
        CNN_PREDICTIONS_FILE,
        required=False,
    )

    columns = [
        "cnn_timestamp",
        "predicted_class",
        "prediction_confidence",
        "prediction_record_status",
    ]

    if data is None or data.empty:
        empty = pd.DataFrame(columns=columns)

        metadata = {
            "available": False,
            "records": 0,
            "reason": "CNN prediction file is missing or empty.",
        }

        return empty, metadata

    timestamp_column = find_column(
        data,
        TIMESTAMP_CANDIDATES,
    )

    prediction_column = find_column(
        data,
        PREDICTION_CANDIDATES,
    )

    confidence_column = find_column(
        data,
        CONFIDENCE_CANDIDATES,
    )

    if timestamp_column is not None:
        timestamps = pd.to_datetime(
            data[timestamp_column],
            errors="coerce",
            utc=True,
        )
    else:
        timestamps = pd.Series(
            pd.NaT,
            index=data.index,
            dtype="datetime64[ns, UTC]",
        )

    if prediction_column is not None:
        predictions = (
            data[prediction_column]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )
    else:
        predictions = pd.Series(
            pd.NA,
            index=data.index,
            dtype="string",
        )

    if confidence_column is not None:
        confidence = pd.to_numeric(
            data[confidence_column],
            errors="coerce",
        )
    else:
        confidence = pd.Series(
            np.nan,
            index=data.index,
            dtype="float64",
        )

    normalized = pd.DataFrame({
        "cnn_timestamp": timestamps,
        "predicted_class": predictions,
        "prediction_confidence": confidence,
    })

    normalized["prediction_record_status"] = np.where(
        normalized["predicted_class"].notna(),
        "PREDICTION_AVAILABLE",
        "PREDICTION_MISSING",
    )

    valid_predictions = int(
        normalized["predicted_class"].notna().sum()
    )

    metadata = {
        "available": valid_predictions > 0,
        "records": int(len(normalized)),
        "valid_predictions": valid_predictions,
        "timestamp_column": (
            str(timestamp_column)
            if timestamp_column is not None
            else None
        ),
        "prediction_column": (
            str(prediction_column)
            if prediction_column is not None
            else None
        ),
        "confidence_column": (
            str(confidence_column)
            if confidence_column is not None
            else None
        ),
        "reason": (
            "CNN predictions loaded."
            if valid_predictions > 0
            else "No valid CNN predictions were found."
        ),
    }

    return normalized, metadata


def load_cnn_metrics():
    """Load CNN evaluation metrics in long or wide format."""

    data = load_csv(
        CNN_METRICS_FILE,
        required=False,
    )

    if data is None or data.empty:
        return pd.DataFrame(
            columns=["metric_name", "metric_value"]
        ), {
            "available": False,
            "records": 0,
            "reason": "CNN metrics file is missing or empty.",
        }

    metric_name_column = find_column(
        data,
        METRIC_NAME_CANDIDATES,
    )

    metric_value_column = find_column(
        data,
        METRIC_VALUE_CANDIDATES,
    )

    rows = []

    if (
        metric_name_column is not None
        and metric_value_column is not None
    ):
        for _, row in data.iterrows():
            name = row[metric_name_column]

            value = pd.to_numeric(
                pd.Series([row[metric_value_column]]),
                errors="coerce",
            ).iloc[0]

            if pd.notna(name) and pd.notna(value):
                rows.append({
                    "metric_name": str(name).strip().lower(),
                    "metric_value": float(value),
                })

    else:
        for column in data.columns:
            values = pd.to_numeric(
                data[column],
                errors="coerce",
            ).dropna()

            if not values.empty:
                rows.append({
                    "metric_name": str(column).strip().lower(),
                    "metric_value": float(values.iloc[-1]),
                })

    normalized = pd.DataFrame(
        rows,
        columns=["metric_name", "metric_value"],
    )

    metadata = {
        "available": not normalized.empty,
        "records": int(len(normalized)),
        "reason": (
            "CNN metrics normalized."
            if not normalized.empty
            else "No numeric CNN metrics were identified."
        ),
    }

    return normalized, metadata


def inspect_physics(physics_data):
    """Extract available Physics outputs."""

    velocity, velocity_column = get_latest_numeric(
        physics_data,
        PHYSICS_VELOCITY_CANDIDATES,
    )

    distance, distance_column = get_latest_numeric(
        physics_data,
        PHYSICS_DISTANCE_CANDIDATES,
    )

    distance_unit = None

    if distance_column is not None:
        if distance_column.lower() == "distance_km":
            distance_unit = "km"
        elif distance_column.lower() in [
            "distance_solar_radii",
            "distance_rsun",
        ]:
            distance_unit = "solar_radii"
        else:
            distance_unit = "source_unit_unverified"

    return {
        "physics_available": (
            physics_data is not None
            and not physics_data.empty
        ),
        "latest_velocity": velocity,
        "velocity_source_column": velocity_column,
        "latest_distance": distance,
        "distance_source_column": distance_column,
        "distance_unit": distance_unit,
    }


def inspect_risk(risk_data):
    """Extract the latest available hybrid risk score."""

    risk_score, risk_column = get_latest_numeric(
        risk_data,
        RISK_SCORE_CANDIDATES,
    )

    return {
        "risk_available": (
            risk_data is not None
            and not risk_data.empty
            and pd.notna(risk_score)
        ),
        "latest_risk_score": risk_score,
        "risk_source_column": risk_column,
    }


def inspect_gate(gate_data):
    """Read the actual Day 49 Confidence Gate schema."""

    confidence, confidence_column = get_latest_label(
        gate_data,
        GATE_CONFIDENCE_CANDIDATES,
    )

    action, action_column = get_latest_label(
        gate_data,
        GATE_ACTION_CANDIDATES,
    )

    decision_status, status_column = get_latest_label(
        gate_data,
        GATE_STATUS_CANDIDATES,
    )

    return {
        "gate_available": (
            gate_data is not None
            and not gate_data.empty
            and confidence is not None
        ),
        "confidence_status": confidence,
        "recommended_action": action,
        "decision_status": decision_status,
        "confidence_source_column": confidence_column,
        "action_source_column": action_column,
        "status_source_column": status_column,
    }


def build_component_status(
    physics_metadata,
    risk_metadata,
    gate_metadata,
    cnn_prediction_metadata,
    cnn_metric_metadata,
):
    """Build a clear component availability inventory."""

    components = [
        {
            "component": "PHYSICS_ENGINE",
            "available": physics_metadata["physics_available"],
            "status": (
                "AVAILABLE"
                if physics_metadata["physics_available"]
                else "NOT_AVAILABLE"
            ),
        },
        {
            "component": "HYBRID_RISK_ASSESSMENT",
            "available": risk_metadata["risk_available"],
            "status": (
                "AVAILABLE"
                if risk_metadata["risk_available"]
                else "NOT_AVAILABLE"
            ),
        },
        {
            "component": "DECISION_CONFIDENCE_GATE",
            "available": gate_metadata["gate_available"],
            "status": (
                "AVAILABLE"
                if gate_metadata["gate_available"]
                else "NOT_AVAILABLE"
            ),
        },
        {
            "component": "CNN_PREDICTIONS",
            "available": cnn_prediction_metadata["available"],
            "status": (
                "CNN_AVAILABLE"
                if cnn_prediction_metadata["available"]
                else "CNN_NOT_AVAILABLE"
            ),
        },
        {
            "component": "CNN_EVALUATION_METRICS",
            "available": cnn_metric_metadata["available"],
            "status": (
                "AVAILABLE"
                if cnn_metric_metadata["available"]
                else "NOT_AVAILABLE"
            ),
        },
    ]

    return pd.DataFrame(components)

# ============================================================
# SOLARGUARD DAY 62
# MACHINE LEARNING MODEL INTEGRATION
# PART 2 OF 2
# ============================================================


def build_system_snapshot(
    physics_metadata,
    risk_metadata,
    gate_metadata,
    cnn_prediction_metadata,
    cnn_metric_metadata,
):
    """Create one integrated snapshot of the available modules."""

    cnn_status = (
        "CNN_AVAILABLE"
        if cnn_prediction_metadata["available"]
        else "CNN_NOT_AVAILABLE"
    )

    snapshot = {
        "physics_available": physics_metadata["physics_available"],
        "physics_velocity_km_s": physics_metadata["latest_velocity"],
        "physics_distance_value": physics_metadata["latest_distance"],
        "physics_distance_unit": physics_metadata["distance_unit"],
        "risk_available": risk_metadata["risk_available"],
        "risk_score": risk_metadata["latest_risk_score"],
        "gate_available": gate_metadata["gate_available"],
        "confidence_status": gate_metadata["confidence_status"],
        "recommended_action": gate_metadata["recommended_action"],
        "decision_status": gate_metadata["decision_status"],
        "cnn_status": cnn_status,
        "cnn_prediction_available": cnn_prediction_metadata["available"],
        "cnn_prediction_records": cnn_prediction_metadata["records"],
        "cnn_metrics_available": cnn_metric_metadata["available"],
        "cnn_metric_records": cnn_metric_metadata["records"],
    }

    return pd.DataFrame([snapshot])


def build_model_component_comparison(
    physics_metadata,
    risk_metadata,
    gate_metadata,
    cnn_prediction_metadata,
    cnn_metric_metadata,
):
    """Compare module availability without mixing incompatible metrics."""

    rows = [
        {
            "component": "Physics Engine",
            "component_status": (
                "AVAILABLE"
                if physics_metadata["physics_available"]
                else "NOT_AVAILABLE"
            ),
            "available_output": physics_metadata["velocity_source_column"],
            "numeric_value": physics_metadata["latest_velocity"],
            "unit": "km/s",
            "interpretation": "Latest available DBM velocity.",
        },
        {
            "component": "Hybrid Risk Assessment",
            "component_status": (
                "AVAILABLE"
                if risk_metadata["risk_available"]
                else "NOT_AVAILABLE"
            ),
            "available_output": risk_metadata["risk_source_column"],
            "numeric_value": risk_metadata["latest_risk_score"],
            "unit": "source-defined risk scale",
            "interpretation": "Latest available risk score.",
        },
        {
            "component": "Decision Confidence Gate",
            "component_status": (
                "AVAILABLE"
                if gate_metadata["gate_available"]
                else "NOT_AVAILABLE"
            ),
            "available_output": gate_metadata["confidence_source_column"],
            "numeric_value": np.nan,
            "unit": "categorical",
            "interpretation": gate_metadata["confidence_status"],
        },
        {
            "component": "CNN Predictions",
            "component_status": (
                "CNN_AVAILABLE"
                if cnn_prediction_metadata["available"]
                else "CNN_NOT_AVAILABLE"
            ),
            "available_output": cnn_prediction_metadata.get(
                "prediction_column"
            ),
            "numeric_value": np.nan,
            "unit": "categorical prediction",
            "interpretation": cnn_prediction_metadata["reason"],
        },
        {
            "component": "CNN Evaluation Metrics",
            "component_status": (
                "AVAILABLE"
                if cnn_metric_metadata["available"]
                else "NOT_AVAILABLE"
            ),
            "available_output": "Evaluation metrics",
            "numeric_value": np.nan,
            "unit": "multiple metrics",
            "interpretation": cnn_metric_metadata["reason"],
        },
    ]

    return pd.DataFrame(rows)


def create_integration_plot(component_status):
    """Visualize component availability."""

    figure, axis = plt.subplots(figsize=(11, 5))

    labels = component_status["component"].tolist()

    values = [
        1 if available else 0
        for available in component_status["available"]
    ]

    axis.barh(labels, values)

    axis.set_xlim(0, 1.2)
    axis.set_xticks([0, 1])
    axis.set_xticklabels(["Unavailable", "Available"])

    axis.set_title(
        "SolarGuard Day 62 - Module Integration Status"
    )
    axis.set_xlabel("Availability")
    axis.grid(axis="x", alpha=0.25)

    figure.tight_layout()
    figure.savefig(
        OUTPUT_PLOT,
        dpi=160,
        bbox_inches="tight",
    )
    plt.close(figure)


def generate_report(
    component_status,
    snapshot,
    physics_metadata,
    risk_metadata,
    gate_metadata,
    cnn_prediction_metadata,
    cnn_metric_metadata,
):
    """Generate the Day 62 integration report."""

    snapshot_row = snapshot.iloc[0]

    lines = [
        "SOLARGUARD - DAY 62 ML MODEL INTEGRATION",
        "=" * 65,
        "",
        "1. COMPONENT AVAILABILITY",
        "-" * 65,
    ]

    for _, row in component_status.iterrows():
        lines.append(
            f"{row['component']}: {row['status']}"
        )

    lines.extend([
        "",
        "2. PHYSICS ENGINE",
        "-" * 65,
        f"Available: {physics_metadata['physics_available']}",
        f"Latest velocity: {physics_metadata['latest_velocity']}",
        f"Velocity source column: {physics_metadata['velocity_source_column']}",
        f"Latest distance: {physics_metadata['latest_distance']}",
        f"Distance unit: {physics_metadata['distance_unit']}",
        "",
        "3. HYBRID RISK ASSESSMENT",
        "-" * 65,
        f"Available: {risk_metadata['risk_available']}",
        f"Latest risk score: {risk_metadata['latest_risk_score']}",
        "",
        "4. DECISION CONFIDENCE GATE",
        "-" * 65,
        f"Available: {gate_metadata['gate_available']}",
        f"Confidence status: {gate_metadata['confidence_status']}",
        f"Recommended action: {gate_metadata['recommended_action']}",
        f"Decision status: {gate_metadata['decision_status']}",
        "",
        "5. CNN INTEGRATION",
        "-" * 65,
        f"Prediction status: {snapshot_row['cnn_status']}",
        f"Prediction records: {cnn_prediction_metadata['records']}",
        f"Valid CNN predictions available: {cnn_prediction_metadata['available']}",
        f"CNN metrics available: {cnn_metric_metadata['available']}",
        f"CNN metric records: {cnn_metric_metadata['records']}",
        f"Prediction note: {cnn_prediction_metadata['reason']}",
        f"Metrics note: {cnn_metric_metadata['reason']}",
        "",
        "6. INTEGRATED SYSTEM SNAPSHOT",
        "-" * 65,
        f"Physics available: {snapshot_row['physics_available']}",
        f"Risk available: {snapshot_row['risk_available']}",
        f"Gate available: {snapshot_row['gate_available']}",
        f"CNN status: {snapshot_row['cnn_status']}",
        "",
        "7. SCIENTIFIC LIMITATIONS",
        "-" * 65,
        "- Module availability does not establish model accuracy.",
        "- CNN predictions are not treated as verified event forecasts.",
        "- CNN confidence values are not assumed to be calibrated probabilities.",
        "- Physics and CNN outputs may represent different time periods.",
        "- No artificial CNN predictions or metrics were generated.",
        "- Risk scores are not assumed to be calibrated probabilities.",
        "- The Confidence Gate retains its original output.",
        "- The integration does not issue spacecraft control commands.",
        "- Human review and final authority remain outside this module.",
        "",
        "8. INTERPRETATION",
        "-" * 65,
    ])

    if not cnn_prediction_metadata["available"]:
        lines.append(
            "CNN_NOT_AVAILABLE: The integration interface is prepared, "
            "but no valid CNN prediction records were found."
        )
    else:
        lines.append(
            "CNN_AVAILABLE: Prediction records were loaded. "
            "Their scientific validity requires separate evaluation."
        )

    if not cnn_metric_metadata["available"]:
        lines.append(
            "CNN evaluation metrics are unavailable. "
            "No performance claim can be made."
        )

    lines.extend([
        "",
        "9. OUTPUT FILES",
        "-" * 65,
        OUTPUT_STATUS.name,
        OUTPUT_SNAPSHOT.name,
        OUTPUT_PREDICTIONS.name,
        OUTPUT_METRICS.name,
        OUTPUT_COMPARISON.name,
        OUTPUT_PLOT.name,
        OUTPUT_METADATA.name,
        OUTPUT_REPORT.name,
        "",
        "END OF DAY 62 REPORT",
    ])

    with open(
        OUTPUT_REPORT,
        "w",
        encoding="utf-8",
    ) as file:
        file.write("\n".join(lines))


def save_metadata(
    physics_metadata,
    risk_metadata,
    gate_metadata,
    cnn_prediction_metadata,
    cnn_metric_metadata,
):
    """Save machine-readable integration metadata."""

    metadata = {
        "day": 62,
        "module": "Machine Learning Model Integration",
        "physics_input": PHYSICS_FILE.name,
        "risk_input": RISK_FILE.name,
        "gate_input": GATE_FILE.name,
        "cnn_prediction_input": CNN_PREDICTIONS_FILE.name,
        "cnn_metrics_input": CNN_METRICS_FILE.name,
        "physics": physics_metadata,
        "risk": risk_metadata,
        "confidence_gate": gate_metadata,
        "cnn_predictions": cnn_prediction_metadata,
        "cnn_metrics": cnn_metric_metadata,
        "cnn_status": (
            "CNN_AVAILABLE"
            if cnn_prediction_metadata["available"]
            else "CNN_NOT_AVAILABLE"
        ),
        "artificial_metrics_generated": False,
        "decision_gate_modified": False,
        "spacecraft_control_enabled": False,
        "scientific_note": (
            "This module integrates available outputs. "
            "It does not establish predictive performance or calibration."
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


def run_day62():
    print("Starting SolarGuard Day 62...")
    print("Machine Learning Model Integration")

    physics_data = load_csv(
        PHYSICS_FILE,
        required=False,
    )

    risk_data = load_csv(
        RISK_FILE,
        required=False,
    )

    gate_data = load_csv(
        GATE_FILE,
        required=False,
    )

    cnn_predictions, cnn_prediction_metadata = (
        load_cnn_predictions()
    )

    cnn_metrics, cnn_metric_metadata = (
        load_cnn_metrics()
    )

    physics_metadata = inspect_physics(
        physics_data
    )

    risk_metadata = inspect_risk(
        risk_data
    )

    gate_metadata = inspect_gate(
        gate_data
    )

    component_status = build_component_status(
        physics_metadata,
        risk_metadata,
        gate_metadata,
        cnn_prediction_metadata,
        cnn_metric_metadata,
    )

    snapshot = build_system_snapshot(
        physics_metadata,
        risk_metadata,
        gate_metadata,
        cnn_prediction_metadata,
        cnn_metric_metadata,
    )

    comparison = build_model_component_comparison(
        physics_metadata,
        risk_metadata,
        gate_metadata,
        cnn_prediction_metadata,
        cnn_metric_metadata,
    )

    component_status.to_csv(
        OUTPUT_STATUS,
        index=False,
    )

    snapshot.to_csv(
        OUTPUT_SNAPSHOT,
        index=False,
    )

    cnn_predictions.to_csv(
        OUTPUT_PREDICTIONS,
        index=False,
    )

    cnn_metrics.to_csv(
        OUTPUT_METRICS,
        index=False,
    )

    comparison.to_csv(
        OUTPUT_COMPARISON,
        index=False,
    )

    create_integration_plot(
        component_status
    )

    save_metadata(
        physics_metadata,
        risk_metadata,
        gate_metadata,
        cnn_prediction_metadata,
        cnn_metric_metadata,
    )

    generate_report(
        component_status,
        snapshot,
        physics_metadata,
        risk_metadata,
        gate_metadata,
        cnn_prediction_metadata,
        cnn_metric_metadata,
    )

    print("\nDay 62 completed successfully.")

    print(f"Integration status: {OUTPUT_STATUS}")
    print(f"System snapshot: {OUTPUT_SNAPSHOT}")
    print(f"CNN predictions: {OUTPUT_PREDICTIONS}")
    print(f"CNN metrics: {OUTPUT_METRICS}")
    print(f"Component comparison: {OUTPUT_COMPARISON}")
    print(f"Plot: {OUTPUT_PLOT}")
    print(f"Metadata: {OUTPUT_METADATA}")
    print(f"Report: {OUTPUT_REPORT}")

    if cnn_prediction_metadata["available"]:
        print("CNN status: CNN_AVAILABLE")
    else:
        print("CNN status: CNN_NOT_AVAILABLE")

    if not gate_metadata["gate_available"]:
        print(
            "WARNING: Decision Confidence Gate data is unavailable."
        )


if __name__ == "__main__":
    run_day62()