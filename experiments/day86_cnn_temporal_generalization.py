import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

# ============================================================
# DAY 86 — CNN TEMPORAL GENERALIZATION
# PART 1 OF 2
# Continue with Part 2 in the same Python file.
# ============================================================

from pathlib import Path
import json

import numpy as np
import pandas as pd
import tensorflow as tf

from sklearn.metrics import (
    accuracy_score,
    f1_score
)


# ------------------------------------------------------------
# 1. Configuration
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"

MODEL_FILE = OUTPUT_DIR / "day79_cnn_model_2.keras"
METADATA_FILE = OUTPUT_DIR / "day79_cnn_metadata_2.json"
TEST_FILE = OUTPUT_DIR / "day79_cnn_test_set_2.npz"

RESULTS_FILE = OUTPUT_DIR / "day86_temporal_results_2.csv"
SUMMARY_FILE = OUTPUT_DIR / "day86_temporal_summary_2.csv"

CLASS_NAMES = ["QUIET", "MODERATE", "ELEVATED"]


# ------------------------------------------------------------
# 2. Load model and test set
# ------------------------------------------------------------

def load_assets():
    for path in [
        MODEL_FILE,
        METADATA_FILE,
        TEST_FILE
    ]:
        if not path.exists():
            raise FileNotFoundError(
                f"Required file not found: {path}"
            )

    model = tf.keras.models.load_model(
        MODEL_FILE
    )

    with open(
        METADATA_FILE,
        "r",
        encoding="utf-8"
    ) as file:
        metadata = json.load(file)

    dataset = np.load(
        TEST_FILE,
        allow_pickle=False
    )

    X_test = dataset["X_test"]
    y_test = dataset["y_test"]
    timestamps = pd.to_datetime(
        dataset["timestamps"].astype(str),
        utc=True,
        errors="coerce"
    )

    valid = ~timestamps.isna()

    return (
        model,
        metadata,
        X_test[valid],
        y_test[valid],
        timestamps[valid]
    )


# ------------------------------------------------------------
# 3. Predict test windows
# ------------------------------------------------------------

def predict_test_windows(model, X_test):
    probabilities = model.predict(
        X_test,
        verbose=0
    )

    predictions = np.argmax(
        probabilities,
        axis=1
    )

    return predictions


# ------------------------------------------------------------
# 4. Build temporal records
# ------------------------------------------------------------

def build_temporal_records(
    timestamps,
    y_test,
    predictions
):
    records = []

    for index in range(len(y_test)):
        records.append({
            "timestamp_utc": timestamps[index],
            "actual_class": CLASS_NAMES[int(y_test[index])],
            "predicted_class": CLASS_NAMES[int(predictions[index])],
            "correct": bool(
                y_test[index] == predictions[index]
            )
        })

    dataframe = pd.DataFrame(records)

    dataframe["timestamp_utc"] = pd.to_datetime(
        dataframe["timestamp_utc"],
        utc=True
    )

    return dataframe


# ============================================================
# END OF PART 1
# Paste Part 2 directly below this line.
# ============================================================

# ============================================================
# DAY 86 — CNN TEMPORAL GENERALIZATION
# PART 2 OF 2
# Continues directly after Part 1.
# ============================================================

# ------------------------------------------------------------
# 5. Evaluate chronological periods
# ------------------------------------------------------------

def evaluate_periods(dataframe):
    dataframe = dataframe.sort_values(
        "timestamp_utc"
    ).copy()

    dataframe["period"] = (
        dataframe["timestamp_utc"]
        .dt.to_period("M")
        .astype(str)
    )

    results = []

    for period, group in dataframe.groupby("period"):
        actual = group["actual_class"]
        predicted = group["predicted_class"]

        results.append({
            "period": period,
            "window_count": len(group),
            "accuracy": float(
                accuracy_score(actual, predicted)
            ),
            "macro_f1": float(
                f1_score(
                    actual,
                    predicted,
                    labels=CLASS_NAMES,
                    average="macro",
                    zero_division=0
                )
            ),
            "correct_count": int(
                group["correct"].sum()
            )
        })

    return pd.DataFrame(results)


# ------------------------------------------------------------
# 6. Analyze prediction distribution
# ------------------------------------------------------------

def analyze_distribution(dataframe):
    actual_counts = (
        dataframe["actual_class"]
        .value_counts(normalize=True)
    )

    predicted_counts = (
        dataframe["predicted_class"]
        .value_counts(normalize=True)
    )

    rows = []

    for class_name in CLASS_NAMES:
        rows.append({
            "class_name": class_name,
            "actual_fraction": float(
                actual_counts.get(class_name, 0)
            ),
            "predicted_fraction": float(
                predicted_counts.get(class_name, 0)
            )
        })

    return pd.DataFrame(rows)


# ------------------------------------------------------------
# 7. Generate temporal report
# ------------------------------------------------------------

def generate_report(
    period_results,
    distribution,
    metadata
):
    lines = [
        "SOLARGUARD CNN TEMPORAL GENERALIZATION REPORT",
        "=" * 55,
        "",
        f"Model: {metadata.get('model_name', 'Unknown')}",
        f"Window size: {metadata.get('window_size', 'Unknown')}",
        "",
        "PERIOD RESULTS",
        "-" * 55,
        period_results.to_string(index=False),
        "",
        "CLASS DISTRIBUTION",
        "-" * 55,
        distribution.to_string(index=False),
        "",
        "SCIENTIFIC LIMITATIONS",
        "-" * 55,
        "1. Results use the saved Day 79 test set only.",
        "2. Monthly groups may contain very few observations.",
        "3. Adjacent windows overlap and are not independent samples.",
        "4. Labels are heuristic pattern categories.",
        "5. Temporal performance does not establish event forecasting skill.",
        "6. Independent event labels are needed for external validation."
    ]

    report_file = (
        OUTPUT_DIR / "day86_temporal_report_2.txt"
    )

    report_file.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


# ------------------------------------------------------------
# 8. Main pipeline
# ------------------------------------------------------------

def main():
    print("Starting Day 86 temporal evaluation.")

    model, metadata, X_test, y_test, timestamps = (
        load_assets()
    )

    predictions = predict_test_windows(
        model,
        X_test
    )

    records = build_temporal_records(
        timestamps,
        y_test,
        predictions
    )

    period_results = evaluate_periods(
        records
    )

    distribution = analyze_distribution(
        records
    )

    records.to_csv(
        RESULTS_FILE,
        index=False
    )

    period_results.to_csv(
        SUMMARY_FILE,
        index=False
    )

    generate_report(
        period_results,
        distribution,
        metadata
    )

    print("\nDay 86 completed.")
    print(f"Temporal results: {RESULTS_FILE}")
    print(f"Temporal summary: {SUMMARY_FILE}")


if __name__ == "__main__":
    main()


# ============================================================
# END OF DAY 86
# ============================================================
