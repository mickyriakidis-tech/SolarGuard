import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

# ============================================================
# DAY 79 — CNN TRAINING
# PART 1 OF 2
# Continue with Part 2 in the same Python file.
# ============================================================

from pathlib import Path
from datetime import datetime, timezone
import json
import random

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.utils.class_weight import compute_class_weight
from sklearn.metrics import accuracy_score

try:
    import tensorflow as tf
    from tensorflow.keras import layers, models, callbacks
except ImportError as exc:
    raise SystemExit(
        "TensorFlow is not installed. Run: pip install tensorflow"
    ) from exc


# ------------------------------------------------------------
# 1. Configuration
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

INPUT_FILE = OUTPUT_DIR / "day29_noaa_unified_data_2.csv"

MODEL_FILE = OUTPUT_DIR / "day79_cnn_model_2.keras"
METADATA_FILE = OUTPUT_DIR / "day79_cnn_metadata_2.json"
METRICS_FILE = OUTPUT_DIR / "day79_cnn_metrics_2.csv"
HISTORY_FILE = OUTPUT_DIR / "day79_cnn_training_history_2.csv"
PLOT_FILE = OUTPUT_DIR / "day79_cnn_training_history_2.png"

WINDOW_SIZE = 60
STRIDE = 10

TRAIN_RATIO = 0.70
VALIDATION_RATIO = 0.15

EPOCHS = 30
BATCH_SIZE = 32
RANDOM_SEED = 42

FEATURE_COLUMNS = ["speed", "bz_gsm"]
CLASS_NAMES = ["QUIET", "MODERATE", "ELEVATED"]


# ------------------------------------------------------------
# 2. Reproducibility
# ------------------------------------------------------------

random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)
tf.random.set_seed(RANDOM_SEED)


# ------------------------------------------------------------
# 3. Load and validate NOAA data
# ------------------------------------------------------------

def load_noaa_data():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Required input file was not found: {INPUT_FILE}"
        )

    data = pd.read_csv(INPUT_FILE)

    required_columns = ["time_tag", "speed", "bz_gsm"]
    missing = [
        column for column in required_columns
        if column not in data.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required NOAA columns: {missing}. "
            f"Available columns: {list(data.columns)}"
        )

    data = data[required_columns].copy()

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

    if len(data) < WINDOW_SIZE * 10:
        raise ValueError(
            "The cleaned dataset is too small for the planned "
            "chronological training split."
        )

    return data


# ------------------------------------------------------------
# 4. Heuristic pattern labels
# ------------------------------------------------------------

def assign_heuristic_label(window):
    mean_speed = float(np.mean(window[:, 0]))
    mean_absolute_bz = float(np.mean(np.abs(window[:, 1])))

    if mean_speed < 450 and mean_absolute_bz < 5:
        return "QUIET"

    if mean_speed < 700 and mean_absolute_bz < 10:
        return "MODERATE"

    return "ELEVATED"


# ------------------------------------------------------------
# 5. Chronological split
# ------------------------------------------------------------

def chronological_split(data):
    total_rows = len(data)

    train_end = int(total_rows * TRAIN_RATIO)
    validation_end = int(
        total_rows * (TRAIN_RATIO + VALIDATION_RATIO)
    )

    train_data = data.iloc[:train_end].copy()
    validation_data = data.iloc[train_end:validation_end].copy()
    test_data = data.iloc[validation_end:].copy()

    return train_data, validation_data, test_data


# ------------------------------------------------------------
# 6. Build windows inside each split
# ------------------------------------------------------------

def build_windows(data):
    values = data[FEATURE_COLUMNS].to_numpy(dtype=np.float32)

    windows = []
    labels = []
    timestamps = []

    for start in range(
        0,
        len(values) - WINDOW_SIZE + 1,
        STRIDE
    ):
        end = start + WINDOW_SIZE
        window = values[start:end]

        label = assign_heuristic_label(window)

        windows.append(window)
        labels.append(CLASS_NAMES.index(label))
        timestamps.append(
            data["time_tag"].iloc[end - 1].isoformat()
        )

    if not windows:
        raise ValueError(
            "No windows could be created. "
            "Check the amount of data in each chronological split."
        )

    return (
        np.asarray(windows, dtype=np.float32),
        np.asarray(labels, dtype=np.int64),
        timestamps
    )


# ------------------------------------------------------------
# 7. Prepare training-only normalization
# ------------------------------------------------------------

def normalize_datasets(X_train, X_validation, X_test):
    feature_mean = X_train.mean(axis=(0, 1))
    feature_std = X_train.std(axis=(0, 1))

    feature_std = np.where(
        feature_std < 1e-8,
        1.0,
        feature_std
    )

    X_train_normalized = (
        X_train - feature_mean
    ) / feature_std

    X_validation_normalized = (
        X_validation - feature_mean
    ) / feature_std

    X_test_normalized = (
        X_test - feature_mean
    ) / feature_std

    return (
        X_train_normalized,
        X_validation_normalized,
        X_test_normalized,
        feature_mean,
        feature_std
    )


# ============================================================
# END OF PART 1
# Paste Part 2 directly below this line.
# ============================================================

# ============================================================
# DAY 79 — CNN TRAINING
# PART 2 OF 2
# Continues directly after Part 1.
# ============================================================

# ------------------------------------------------------------
# 8. Build the 1D-CNN model
# ------------------------------------------------------------

def build_cnn_model():
    model = models.Sequential([
        layers.Input(
            shape=(WINDOW_SIZE, len(FEATURE_COLUMNS))
        ),

        layers.Conv1D(
            filters=32,
            kernel_size=5,
            activation="relu",
            padding="same"
        ),

        layers.BatchNormalization(),

        layers.MaxPooling1D(pool_size=2),

        layers.Conv1D(
            filters=64,
            kernel_size=3,
            activation="relu",
            padding="same"
        ),

        layers.GlobalAveragePooling1D(),

        layers.Dense(32, activation="relu"),
        layers.Dropout(0.25),

        layers.Dense(
            len(CLASS_NAMES),
            activation="softmax"
        )
    ])

    model.compile(
        optimizer=tf.keras.optimizers.Adam(
            learning_rate=0.001
        ),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"]
    )

    return model


# ------------------------------------------------------------
# 9. Save training history
# ------------------------------------------------------------

def save_training_history(history):
    history_data = pd.DataFrame(history.history)
    history_data.insert(
        0,
        "epoch",
        np.arange(1, len(history_data) + 1)
    )

    history_data.to_csv(
        HISTORY_FILE,
        index=False
    )

    figure, axes = plt.subplots(1, 2, figsize=(13, 5))

    axes[0].plot(
        history_data["epoch"],
        history_data["loss"],
        label="Training Loss"
    )

    axes[0].plot(
        history_data["epoch"],
        history_data["val_loss"],
        label="Validation Loss"
    )

    axes[0].set_title("CNN Loss")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Loss")
    axes[0].legend()
    axes[0].grid(alpha=0.25)

    axes[1].plot(
        history_data["epoch"],
        history_data["accuracy"],
        label="Training Accuracy"
    )

    axes[1].plot(
        history_data["epoch"],
        history_data["val_accuracy"],
        label="Validation Accuracy"
    )

    axes[1].set_title("CNN Accuracy")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Accuracy")
    axes[1].legend()
    axes[1].grid(alpha=0.25)

    figure.tight_layout()
    figure.savefig(
        PLOT_FILE,
        dpi=160,
        bbox_inches="tight"
    )
    plt.close(figure)


# ------------------------------------------------------------
# 10. Main training pipeline
# ------------------------------------------------------------

def main():
    print("Starting Day 79 CNN training pipeline.")

    data = load_noaa_data()

    train_data, validation_data, test_data = (
        chronological_split(data)
    )

    X_train, y_train, train_timestamps = build_windows(
        train_data
    )

    X_validation, y_validation, validation_timestamps = (
        build_windows(validation_data)
    )

    X_test, y_test, test_timestamps = build_windows(
        test_data
    )

    (
        X_train,
        X_validation,
        X_test,
        feature_mean,
        feature_std
    ) = normalize_datasets(
        X_train,
        X_validation,
        X_test
    )

    if len(np.unique(y_train)) < 2:
        raise ValueError(
            "The training split contains fewer than two classes. "
            "More varied historical data is required."
        )

    class_values = np.unique(y_train)

    class_weights_array = compute_class_weight(
        class_weight="balanced",
        classes=class_values,
        y=y_train
    )

    class_weights = {
        int(class_id): float(weight)
        for class_id, weight in zip(
            class_values,
            class_weights_array
        )
    }

    print(f"Training windows: {len(X_train)}")
    print(f"Validation windows: {len(X_validation)}")
    print(f"Test windows: {len(X_test)}")

    print("Training class distribution:")
    for class_id, class_name in enumerate(CLASS_NAMES):
        count = int(np.sum(y_train == class_id))
        print(f"{class_name}: {count}")

    model = build_cnn_model()

    training_callbacks = [
        callbacks.EarlyStopping(
            monitor="val_loss",
            patience=6,
            restore_best_weights=True
        ),

        callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=3,
            min_lr=0.00001
        )
    ]

    history = model.fit(
        X_train,
        y_train,
        validation_data=(X_validation, y_validation),
        epochs=EPOCHS,
        batch_size=BATCH_SIZE,
        class_weight=class_weights,
        callbacks=training_callbacks,
        verbose=1
    )

    model.save(MODEL_FILE)

    save_training_history(history)

    validation_probabilities = model.predict(
        X_validation,
        verbose=0
    )

    validation_predictions = np.argmax(
        validation_probabilities,
        axis=1
    )

    validation_accuracy = accuracy_score(
        y_validation,
        validation_predictions
    )

    metrics = pd.DataFrame([{
        "training_windows": len(X_train),
        "validation_windows": len(X_validation),
        "test_windows": len(X_test),
        "epochs_completed": len(history.history["loss"]),
        "validation_accuracy": float(validation_accuracy),
        "validation_loss": float(
            min(history.history["val_loss"])
        ),
        "window_size": WINDOW_SIZE,
        "stride": STRIDE,
        "random_seed": RANDOM_SEED
    }])

    metrics.to_csv(
        METRICS_FILE,
        index=False
    )

    # Store the untouched test set for Day 80.
    np.savez_compressed(
        OUTPUT_DIR / "day79_cnn_test_set_2.npz",
        X_test=X_test,
        y_test=y_test,
        timestamps=np.asarray(test_timestamps),
        class_names=np.asarray(CLASS_NAMES)
    )

    metadata = {
        "model_name": "SolarGuard 1D-CNN",
        "model_file": MODEL_FILE.name,
        "input_file": INPUT_FILE.name,
        "features": FEATURE_COLUMNS,
        "class_names": CLASS_NAMES,
        "window_size": WINDOW_SIZE,
        "stride": STRIDE,
        "training_ratio": TRAIN_RATIO,
        "validation_ratio": VALIDATION_RATIO,
        "test_ratio": 1.0 - TRAIN_RATIO - VALIDATION_RATIO,
        "feature_mean": feature_mean.tolist(),
        "feature_std": feature_std.tolist(),
        "validation_accuracy": float(validation_accuracy),
        "created_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "label_definition": (
            "Heuristic pattern categories derived from window "
            "mean solar wind speed and mean absolute IMF Bz. "
            "These are not independently verified storm labels."
        ),
        "scientific_limitations": [
            "The model classifies heuristic categories, not future events.",
            "The labels are derived from the same input features.",
            "Independent event labels are required for forecasting claims.",
            "The test set must remain unused until Day 80."
        ]
    }

    with open(
        METADATA_FILE,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            metadata,
            file,
            indent=4
        )

    print("\nDay 79 training completed.")
    print(f"Model: {MODEL_FILE}")
    print(f"Metadata: {METADATA_FILE}")
    print(f"Metrics: {METRICS_FILE}")
    print(f"Training plot: {PLOT_FILE}")


if __name__ == "__main__":
    main()


# ============================================================
# END OF DAY 79
# ============================================================
