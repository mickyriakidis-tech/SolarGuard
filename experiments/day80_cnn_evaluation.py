import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

# ============================================================
# DAY 80 — CNN EVALUATION AND BENCHMARKING
# PART 1 OF 2
# Continue with Part 2 in the same Python file.
# ============================================================

from pathlib import Path
import json

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import tensorflow as tf

from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    classification_report,
    confusion_matrix
)


# ------------------------------------------------------------
# 1. Configuration
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"

INPUT_FILE = OUTPUT_DIR / "day29_noaa_unified_data_2.csv"
MODEL_FILE = OUTPUT_DIR / "day79_cnn_model_2.keras"
METADATA_FILE = OUTPUT_DIR / "day79_cnn_metadata_2.json"
TEST_SET_FILE = OUTPUT_DIR / "day79_cnn_test_set_2.npz"

PREDICTIONS_FILE = OUTPUT_DIR / "day80_cnn_predictions_2.csv"
METRICS_FILE = OUTPUT_DIR / "day80_cnn_evaluation_metrics_2.csv"
CLASS_REPORT_FILE = OUTPUT_DIR / "day80_cnn_classification_report_2.csv"
CONFUSION_MATRIX_FILE = OUTPUT_DIR / "day80_cnn_confusion_matrix_2.png"
EVALUATION_REPORT_FILE = OUTPUT_DIR / "day80_cnn_evaluation_report_2.txt"

CLASS_NAMES = ["QUIET", "MODERATE", "ELEVATED"]

WINDOW_SIZE = 60
STRIDE = 10
TRAIN_RATIO = 0.70


# ------------------------------------------------------------
# 2. Load saved model and metadata
# ------------------------------------------------------------

def load_model_and_metadata():
    required_files = [
        MODEL_FILE,
        METADATA_FILE,
        TEST_SET_FILE
    ]

    missing_files = [
        str(path) for path in required_files
        if not path.exists()
    ]

    if missing_files:
        raise FileNotFoundError(
            "Required Day 79 files are missing: "
            + ", ".join(missing_files)
        )

    with open(
        METADATA_FILE,
        "r",
        encoding="utf-8"
    ) as file:
        metadata = json.load(file)

    model = tf.keras.models.load_model(MODEL_FILE)

    test_data = np.load(
        TEST_SET_FILE,
        allow_pickle=False
    )

    X_test = test_data["X_test"]
    y_test = test_data["y_test"]
    timestamps = test_data["timestamps"].astype(str)

    if len(X_test) != len(y_test):
        raise ValueError(
            "The test feature and label counts do not match."
        )

    if len(timestamps) != len(y_test):
        raise ValueError(
            "The test timestamp and label counts do not match."
        )

    if len(y_test) == 0:
        raise ValueError("The saved test set is empty.")

    return model, metadata, X_test, y_test, timestamps


# ------------------------------------------------------------
# 3. Reconstruct the training labels for the baseline
# ------------------------------------------------------------

def load_training_majority_class():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"NOAA input file was not found: {INPUT_FILE}"
        )

    data = pd.read_csv(INPUT_FILE)

    required = ["time_tag", "speed", "bz_gsm"]
    missing = [
        column for column in required
        if column not in data.columns
    ]

    if missing:
        raise ValueError(
            f"Missing NOAA columns for baseline: {missing}"
        )

    data["time_tag"] = pd.to_datetime(
        data["time_tag"],
        utc=True,
        errors="coerce"
    )

    data["speed"] = pd.to_numeric(
        data["speed"],
        errors="coerce"
    )

    data["bz_gsm"] = pd.to_numeric(
        data["bz_gsm"],
        errors="coerce"
    )

    data = data.dropna(
        subset=["time_tag", "speed", "bz_gsm"]
    )

    data = data[
        data["speed"].between(0, 3000)
        & data["bz_gsm"].between(-100, 100)
    ]

    data = (
        data.sort_values("time_tag")
        .drop_duplicates(subset=["time_tag"])
        .reset_index(drop=True)
    )

    train_end = int(len(data) * TRAIN_RATIO)
    training_data = data.iloc[:train_end]

    values = training_data[
        ["speed", "bz_gsm"]
    ].to_numpy(dtype=np.float32)

    training_labels = []

    for start in range(
        0,
        len(values) - WINDOW_SIZE + 1,
        STRIDE
    ):
        window = values[start:start + WINDOW_SIZE]

        mean_speed = float(np.mean(window[:, 0]))
        mean_absolute_bz = float(
            np.mean(np.abs(window[:, 1]))
        )

        if mean_speed < 450 and mean_absolute_bz < 5:
            label = "QUIET"
        elif mean_speed < 700 and mean_absolute_bz < 10:
            label = "MODERATE"
        else:
            label = "ELEVATED"

        training_labels.append(label)

    if not training_labels:
        raise ValueError(
            "Could not reconstruct training labels for the baseline."
        )

    counts = pd.Series(training_labels).value_counts()

    majority_class = str(counts.index[0])

    return majority_class, counts.to_dict()


# ============================================================
# END OF PART 1
# Paste Part 2 directly below this line.
# ============================================================


# ============================================================
# DAY 80 — CNN EVALUATION AND BENCHMARKING
# PART 2 OF 2
# Continues directly after Part 1.
# ============================================================

# ------------------------------------------------------------
# 4. Evaluate the CNN on the untouched test set
# ------------------------------------------------------------

def evaluate_cnn(model, X_test, y_test):
    probabilities = model.predict(
        X_test,
        verbose=0
    )

    predictions = np.argmax(
        probabilities,
        axis=1
    )

    if np.any(y_test < 0) or np.any(y_test >= len(CLASS_NAMES)):
        raise ValueError(
            "The test set contains an unknown class index."
        )

    if probabilities.shape[1] != len(CLASS_NAMES):
        raise ValueError(
            "The model output does not match the expected class count."
        )

    accuracy = accuracy_score(
        y_test,
        predictions
    )

    precision, recall, f1, support = (
        precision_recall_fscore_support(
            y_test,
            predictions,
            labels=list(range(len(CLASS_NAMES))),
            zero_division=0
        )
    )

    macro_precision = float(np.mean(precision))
    macro_recall = float(np.mean(recall))
    macro_f1 = float(np.mean(f1))

    return {
        "probabilities": probabilities,
        "predictions": predictions,
        "accuracy": float(accuracy),
        "macro_precision": macro_precision,
        "macro_recall": macro_recall,
        "macro_f1": macro_f1,
        "class_precision": precision,
        "class_recall": recall,
        "class_f1": f1,
        "class_support": support
    }


# ------------------------------------------------------------
# 5. Create prediction and classification tables
# ------------------------------------------------------------

def create_prediction_table(
    timestamps,
    y_test,
    predictions,
    probabilities
):
    rows = []

    for index in range(len(y_test)):
        actual_class = CLASS_NAMES[int(y_test[index])]
        predicted_class = CLASS_NAMES[int(predictions[index])]

        row = {
            "timestamp_utc": timestamps[index],
            "actual_class": actual_class,
            "predicted_class": predicted_class,
            "correct_prediction": (
                actual_class == predicted_class
            )
        }

        for class_index, class_name in enumerate(CLASS_NAMES):
            row[
                f"probability_{class_name.lower()}"
            ] = float(probabilities[index, class_index])

        rows.append(row)

    predictions_data = pd.DataFrame(rows)

    predictions_data.to_csv(
        PREDICTIONS_FILE,
        index=False
    )

    return predictions_data


def create_classification_report(y_test, predictions):
    report = classification_report(
        y_test,
        predictions,
        labels=list(range(len(CLASS_NAMES))),
        target_names=CLASS_NAMES,
        output_dict=True,
        zero_division=0
    )

    report_data = pd.DataFrame(report).transpose()

    report_data.to_csv(
        CLASS_REPORT_FILE,
        index=True
    )

    return report_data


# ------------------------------------------------------------
# 6. Compare CNN against majority-class baseline
# ------------------------------------------------------------

def calculate_baseline(y_test, majority_class):
    majority_index = CLASS_NAMES.index(majority_class)

    baseline_predictions = np.full(
        shape=len(y_test),
        fill_value=majority_index,
        dtype=np.int64
    )

    baseline_accuracy = accuracy_score(
        y_test,
        baseline_predictions
    )

    return float(baseline_accuracy), baseline_predictions


# ------------------------------------------------------------
# 7. Generate confusion matrix
# ------------------------------------------------------------

def save_confusion_matrix(y_test, predictions):
    matrix = confusion_matrix(
        y_test,
        predictions,
        labels=list(range(len(CLASS_NAMES)))
    )

    figure, axis = plt.subplots(figsize=(7, 6))

    image = axis.imshow(matrix)

    axis.set_title("CNN Test Confusion Matrix")
    axis.set_xlabel("Predicted Class")
    axis.set_ylabel("Actual Class")

    axis.set_xticks(range(len(CLASS_NAMES)))
    axis.set_yticks(range(len(CLASS_NAMES)))

    axis.set_xticklabels(CLASS_NAMES)
    axis.set_yticklabels(CLASS_NAMES)

    for row in range(matrix.shape[0]):
        for column in range(matrix.shape[1]):
            axis.text(
                column,
                row,
                str(matrix[row, column]),
                ha="center",
                va="center"
            )

    figure.colorbar(image, ax=axis, label="Number of windows")
    figure.tight_layout()

    figure.savefig(
        CONFUSION_MATRIX_FILE,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close(figure)

    return matrix


# ------------------------------------------------------------
# 8. Generate scientific evaluation report
# ------------------------------------------------------------

def generate_report(
    metadata,
    results,
    baseline_accuracy,
    majority_class,
    class_counts,
    matrix
):
    improvement = (
        results["accuracy"] - baseline_accuracy
    )

    lines = [
        "SOLARGUARD CNN EVALUATION REPORT",
        "=" * 50,
        "",
        f"Model: {metadata.get('model_name', 'Unknown')}",
        f"Test windows: {len(results['predictions'])}",
        f"Window size: {metadata.get('window_size', 'Unknown')}",
        f"Features: {metadata.get('features', [])}",
        "",
        "CNN TEST METRICS",
        "-" * 50,
        f"Accuracy: {results['accuracy']:.4f}",
        f"Macro precision: {results['macro_precision']:.4f}",
        f"Macro recall: {results['macro_recall']:.4f}",
        f"Macro F1-score: {results['macro_f1']:.4f}",
        "",
        "MAJORITY-CLASS BASELINE",
        "-" * 50,
        f"Training majority class: {majority_class}",
        f"Training class counts: {class_counts}",
        f"Baseline accuracy: {baseline_accuracy:.4f}",
        f"CNN accuracy minus baseline: {improvement:.4f}",
        "",
        "CONFUSION MATRIX",
        "-" * 50,
        str(matrix),
        "",
        "CLASSIFICATION DETAILS",
        "-" * 50
    ]

    for index, class_name in enumerate(CLASS_NAMES):
        lines.append(
            f"{class_name}: "
            f"precision={results['class_precision'][index]:.4f}, "
            f"recall={results['class_recall'][index]:.4f}, "
            f"F1={results['class_f1'][index]:.4f}, "
            f"support={int(results['class_support'][index])}"
        )

    lines.extend([
        "",
        "SCIENTIFIC LIMITATIONS",
        "-" * 50,
        "1. The target categories are heuristic pattern labels.",
        "2. The labels are derived from the same features used as input.",
        "3. This experiment evaluates pattern classification, not future storm prediction.",
        "4. A majority-class baseline does not replace comparison with independent scientific labels.",
        "5. The test results apply only to this dataset and chronological split.",
        "6. Independent event catalogues and additional validation are required.",
        "",
        "INTERPRETATION",
        "-" * 50
    ])

    if improvement > 0:
        lines.append(
            "The CNN performed better than the majority-class baseline "
            "on this test split. This does not establish forecasting skill."
        )
    elif improvement < 0:
        lines.append(
            "The CNN performed worse than the majority-class baseline "
            "on this test split. The model requires further investigation."
        )
    else:
        lines.append(
            "The CNN matched the majority-class baseline on this test split."
        )

    lines.extend([
        "",
        "This report describes an experimental prototype evaluation.",
        "It does not demonstrate operational space-weather forecasting."
    ])

    EVALUATION_REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


# ------------------------------------------------------------
# 9. Main evaluation pipeline
# ------------------------------------------------------------

def main():
    print("Starting Day 80 CNN evaluation.")

    model, metadata, X_test, y_test, timestamps = (
        load_model_and_metadata()
    )

    results = evaluate_cnn(
        model,
        X_test,
        y_test
    )

    predictions_data = create_prediction_table(
        timestamps,
        y_test,
        results["predictions"],
        results["probabilities"]
    )

    create_classification_report(
        y_test,
        results["predictions"]
    )

    majority_class, class_counts = (
        load_training_majority_class()
    )

    baseline_accuracy, baseline_predictions = (
        calculate_baseline(
            y_test,
            majority_class
        )
    )

    matrix = save_confusion_matrix(
        y_test,
        results["predictions"]
    )

    metrics_data = pd.DataFrame([{
        "cnn_accuracy": results["accuracy"],
        "cnn_macro_precision": results["macro_precision"],
        "cnn_macro_recall": results["macro_recall"],
        "cnn_macro_f1": results["macro_f1"],
        "baseline_accuracy": baseline_accuracy,
        "accuracy_difference": (
            results["accuracy"] - baseline_accuracy
        ),
        "test_window_count": len(y_test)
    }])

    metrics_data.to_csv(
        METRICS_FILE,
        index=False
    )

    generate_report(
        metadata,
        results,
        baseline_accuracy,
        majority_class,
        class_counts,
        matrix
    )

    print("\nDay 80 evaluation completed.")
    print(f"CNN accuracy: {results['accuracy']:.4f}")
    print(f"CNN macro F1-score: {results['macro_f1']:.4f}")
    print(f"Baseline accuracy: {baseline_accuracy:.4f}")

    print("\nGenerated files:")
    print(PREDICTIONS_FILE)
    print(METRICS_FILE)
    print(CLASS_REPORT_FILE)
    print(CONFUSION_MATRIX_FILE)
    print(EVALUATION_REPORT_FILE)


if __name__ == "__main__":
    main()


# ============================================================
# END OF DAY 80
# ============================================================
