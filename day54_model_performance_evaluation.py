from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

INPUT_FILES = {
    "physics": OUTPUT_DIR / "day36_integrated_dbm_results_2.csv",
    "cnn_metrics": OUTPUT_DIR / "day80_cnn_evaluation_metrics_2.csv",
    "cnn_predictions": OUTPUT_DIR / "day80_cnn_predictions_2.csv",
    "risk": OUTPUT_DIR / "day39_hybrid_risk_results_2.csv",
    "confidence": OUTPUT_DIR / "day49_confidence_gate_results_2.csv"
}

RESULTS_FILE = OUTPUT_DIR / "day54_model_performance_2.csv"
CNN_FILE = OUTPUT_DIR / "day54_cnn_metrics_2.csv"
CONFIDENCE_FILE = OUTPUT_DIR / "day54_confidence_distribution_2.csv"
PLOT_FILE = OUTPUT_DIR / "day54_model_performance_2.png"
REPORT_FILE = OUTPUT_DIR / "day54_performance_report_2.txt"

SOLAR_RADIUS_KM = 695700.0


def load_csv(path):
    if not path.exists():
        return None

    try:
        return pd.read_csv(path)
    except Exception as error:
        print(f"Could not read {path.name}: {error}")
        return None


def find_column(data, candidates):
    if data is None:
        return None

    for candidate in candidates:
        if candidate in data.columns:
            return candidate

    return None


def numeric_values(data, candidates):
    column = find_column(data, candidates)

    if column is None:
        return None

    values = pd.to_numeric(
        data[column],
        errors="coerce"
    ).dropna()

    if values.empty:
        return None

    return values


def safe_mean(values):
    if values is None or values.empty:
        return np.nan

    return float(values.mean())


def safe_std(values):
    if values is None or values.empty:
        return np.nan

    return float(values.std())


def evaluate_physics(data):
    if data is None or data.empty:
        return {
            "module": "PHYSICS",
            "status": "UNAVAILABLE",
            "records": 0,
            "mean_velocity_km_s": np.nan,
            "velocity_std_km_s": np.nan,
            "mean_distance_km": np.nan,
            "monotonic_distance": False
        }

    velocity = numeric_values(
        data,
        ["velocity_km_s", "velocity"]
    )

    distance_km = numeric_values(
        data,
        ["distance_km"]
    )

    if distance_km is None:
        distance_rs = numeric_values(
            data,
            ["distance_solar_radii"]
        )

        if distance_rs is not None:
            distance_km = distance_rs * SOLAR_RADIUS_KM

    distance_column = find_column(
        data,
        ["distance_km", "distance_solar_radii"]
    )

    monotonic_distance = False

    if distance_column is not None:
        distance_series = pd.to_numeric(
            data[distance_column],
            errors="coerce"
        ).dropna()

        if len(distance_series) > 1:
            monotonic_distance = bool(
                distance_series.is_monotonic_increasing
            )

    return {
        "module": "PHYSICS",
        "status": "AVAILABLE",
        "records": len(data),
        "mean_velocity_km_s": safe_mean(velocity),
        "velocity_std_km_s": safe_std(velocity),
        "mean_distance_km": safe_mean(distance_km),
        "monotonic_distance": monotonic_distance
    }


def evaluate_risk(data):
    if data is None or data.empty:
        return {
            "module": "HYBRID_RISK",
            "status": "UNAVAILABLE",
            "records": 0,
            "mean_risk_score": np.nan,
            "maximum_risk_score": np.nan,
            "minimum_risk_score": np.nan
        }

    risk = numeric_values(
        data,
        [
            "risk_score",
            "hybrid_risk_score",
            "risk"
        ]
    )

    return {
        "module": "HYBRID_RISK",
        "status": (
            "AVAILABLE" if risk is not None else "NO_RISK_COLUMN"
        ),
        "records": len(data),
        "mean_risk_score": safe_mean(risk),
        "maximum_risk_score": (
            float(risk.max()) if risk is not None else np.nan
        ),
        "minimum_risk_score": (
            float(risk.min()) if risk is not None else np.nan
        )
    }

def evaluate_cnn(metrics, predictions):
    result = {
        "module": "CNN",
        "status": "UNAVAILABLE",
        "accuracy": np.nan,
        "precision": np.nan,
        "recall": np.nan,
        "f1_score": np.nan,
        "prediction_records": (
            len(predictions)
            if predictions is not None else 0
        )
    }

    if metrics is None or metrics.empty:
        return result

    metric_column = find_column(
        metrics,
        ["metric", "Metric", "name"]
    )

    value_column = find_column(
        metrics,
        ["value", "Value", "score"]
    )

    if metric_column is not None and value_column is not None:
        metric_map = {}

        for _, row in metrics.iterrows():
            name = str(row[metric_column]).lower()
            value = pd.to_numeric(
                pd.Series([row[value_column]]),
                errors="coerce"
            ).iloc[0]

            if pd.notna(value):
                metric_map[name] = float(value)

        result["accuracy"] = metric_map.get("accuracy", np.nan)
        result["precision"] = metric_map.get(
            "precision",
            metric_map.get("macro avg precision", np.nan)
        )
        result["recall"] = metric_map.get(
            "recall",
            metric_map.get("macro avg recall", np.nan)
        )
        result["f1_score"] = metric_map.get(
            "f1",
            metric_map.get(
                "f1_score",
                metric_map.get("macro avg f1-score", np.nan)
            )
        )

    else:
        for metric, candidates in {
            "accuracy": ["accuracy", "test_accuracy"],
            "precision": ["precision", "macro_precision"],
            "recall": ["recall", "macro_recall"],
            "f1_score": ["f1", "f1_score", "macro_f1"]
        }.items():
            column = find_column(metrics, candidates)

            if column is not None:
                values = pd.to_numeric(
                    metrics[column],
                    errors="coerce"
                ).dropna()

                if not values.empty:
                    result[metric] = float(values.iloc[0])

    has_metric = any(
        pd.notna(result[key])
        for key in [
            "accuracy",
            "precision",
            "recall",
            "f1_score"
        ]
    )

    result["status"] = (
        "AVAILABLE" if has_metric else "METRICS_NOT_RECOGNIZED"
    )

    return result


def evaluate_confidence(data):
    if data is None or data.empty:
        return pd.DataFrame(
            columns=["confidence_level", "count", "percentage"]
        )

    column = find_column(
        data,
        [
            "confidence_level",
            "confidence",
            "decision_confidence"
        ]
    )

    if column is None:
        return pd.DataFrame(
            columns=["confidence_level", "count", "percentage"]
        )

    counts = (
        data[column]
        .fillna("UNKNOWN")
        .astype(str)
        .str.upper()
        .value_counts()
    )

    total = int(counts.sum())

    return pd.DataFrame([
        {
            "confidence_level": level,
            "count": int(count),
            "percentage": (
                float(count / total * 100)
                if total else 0.0
            )
        }
        for level, count in counts.items()
    ])


def build_results(physics, risk, cnn):
    return pd.DataFrame([
        physics,
        risk,
        cnn
    ])


def create_performance_plot(results, confidence):
    figure, axes = plt.subplots(
        1,
        2,
        figsize=(14, 6)
    )

    modules = results["module"].astype(str)
    records = pd.to_numeric(
        results["records"]
        if "records" in results.columns
        else results.get(
            "prediction_records",
            pd.Series([0] * len(results))
        ),
        errors="coerce"
    ).fillna(0)

    axes[0].bar(modules, records)
    axes[0].set_title("Available Evaluation Records")
    axes[0].set_ylabel("Record Count")
    axes[0].tick_params(axis="x", rotation=20)
    axes[0].grid(axis="y", alpha=0.3)

    if not confidence.empty:
        axes[1].bar(
            confidence["confidence_level"],
            confidence["percentage"]
        )
        axes[1].set_title("Decision Confidence Distribution")
        axes[1].set_ylabel("Percentage")
        axes[1].tick_params(axis="x", rotation=20)
        axes[1].grid(axis="y", alpha=0.3)
    else:
        axes[1].text(
            0.5,
            0.5,
            "Confidence data unavailable",
            ha="center",
            va="center"
        )
        axes[1].set_axis_off()

    figure.tight_layout()
    figure.savefig(
        PLOT_FILE,
        dpi=160,
        bbox_inches="tight"
    )
    plt.close(figure)


def create_report(results, confidence):
    lines = [
        "SOLARGUARD MODEL PERFORMANCE EVALUATION",
        "=" * 58,
        f"Created UTC: {datetime.now(timezone.utc).isoformat()}",
        "",
        "MODULE PERFORMANCE SUMMARY",
        results.to_string(index=False),
        "",
        "CONFIDENCE DISTRIBUTION",
        (
            confidence.to_string(index=False)
            if not confidence.empty
            else "Confidence data unavailable."
        ),
        "",
        "SCIENTIFIC INTERPRETATION",
        "The physics module is evaluated using descriptive trajectory statistics.",
        "The CNN metrics are read from its existing evaluation output.",
        "The hybrid risk module is evaluated using descriptive risk-score statistics.",
        "The confidence gate is evaluated by the distribution of its confidence labels.",
        "",
        "LIMITATIONS",
        "These outputs do not establish operational spacecraft protection.",
        "CNN metrics are meaningful only if the test labels are independently verified.",
        "Risk scores are not calibrated event probabilities.",
        "Confidence labels represent evidence sufficiency, not event probability.",
        "Different module metrics must not be combined into one accuracy score.",
        "A fair model comparison requires the same independent test cases.",
        "",
        "EVALUATION STATUS"
    ]

    available = int(
        (results["status"] == "AVAILABLE").sum()
    )

    lines.append(
        f"Modules with recognized evaluation data: {available}/{len(results)}"
    )

    REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


def run():
    physics_data = load_csv(INPUT_FILES["physics"])
    cnn_metrics = load_csv(INPUT_FILES["cnn_metrics"])
    cnn_predictions = load_csv(INPUT_FILES["cnn_predictions"])
    risk_data = load_csv(INPUT_FILES["risk"])
    confidence_data = load_csv(INPUT_FILES["confidence"])

    physics_result = evaluate_physics(physics_data)
    risk_result = evaluate_risk(risk_data)

    cnn_result = evaluate_cnn(
        cnn_metrics,
        cnn_predictions
    )

    results = build_results(
        physics_result,
        risk_result,
        cnn_result
    )

    confidence_distribution = evaluate_confidence(
        confidence_data
    )

    results.to_csv(
        RESULTS_FILE,
        index=False
    )

    pd.DataFrame([cnn_result]).to_csv(
        CNN_FILE,
        index=False
    )

    confidence_distribution.to_csv(
        CONFIDENCE_FILE,
        index=False
    )

    create_performance_plot(
        results,
        confidence_distribution
    )

    create_report(
        results,
        confidence_distribution
    )

    print("Model performance evaluation completed.")
    print(f"Results: {RESULTS_FILE}")
    print(f"CNN metrics: {CNN_FILE}")
    print(f"Confidence distribution: {CONFIDENCE_FILE}")
    print(f"Plot: {PLOT_FILE}")
    print(f"Report: {REPORT_FILE}")


if __name__ == "__main__":
    run()