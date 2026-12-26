import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

from pathlib import Path

import pandas as pd
import numpy as np

PROJECT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

INPUT_FILE = OUTPUT_DIR / "day49_decision_gate_results_2.csv"

CONFIDENCE_LABELS = [
    "HIGH", "MEDIUM", "LOW", "INVALID"
]

ACTION_LABELS = [
    "NORMAL", "PROTECTIVE", "LIMITED"
]


def load_data():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    df = pd.read_csv(INPUT_FILE)

    if df.empty:
        raise ValueError("Decision Gate dataset is empty.")

    return df


def find_column(df, candidates):
    for column in candidates:
        if column in df.columns:
            return column
    return None


def normalize_labels(df):
    confidence_column = find_column(
        df,
        ["confidence_status", "confidence_level", "confidence"]
    )

    action_column = find_column(
        df,
        ["recommended_action", "action", "decision"]
    )

    status_column = find_column(
        df,
        ["decision_status", "status", "gate_status"]
    )

    if confidence_column is None:
        raise ValueError("Confidence column not found.")

    if action_column is None:
        raise ValueError("Action column not found.")

    result = df.copy()

    result["confidence_normalized"] = (
        result[confidence_column]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    result["action_normalized"] = (
        result[action_column]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    if status_column:
        result["status_normalized"] = (
            result[status_column]
            .astype(str)
            .str.strip()
            .str.upper()
        )
    else:
        result["status_normalized"] = "UNKNOWN"

    return result

def evaluate_gate(df):
    results = []

    for confidence in CONFIDENCE_LABELS:
        subset = df[
            df["confidence_normalized"] == confidence
        ]

        results.append({
            "confidence": confidence,
            "sample_count": len(subset),
            "human_review_count": int(
                subset["status_normalized"]
                .str.contains("HUMAN_REVIEW", na=False)
                .sum()
            ),
            "normal_actions": int(
                (subset["action_normalized"] == "NORMAL").sum()
            ),
            "protective_actions": int(
                (subset["action_normalized"] == "PROTECTIVE").sum()
            ),
            "limited_actions": int(
                (subset["action_normalized"] == "LIMITED").sum()
            )
        })

    return pd.DataFrame(results)


def main():
    df = load_data()
    df = normalize_labels(df)

    summary = evaluate_gate(df)

    summary.to_csv(
        OUTPUT_DIR / "day74_gate_evaluation_2.csv",
        index=False
    )

    action_counts = (
        df["action_normalized"]
        .value_counts()
        .rename_axis("action")
        .reset_index(name="count")
    )

    action_counts.to_csv(
        OUTPUT_DIR / "day74_action_distribution_2.csv",
        index=False
    )

    with open(
        OUTPUT_DIR / "day74_gate_report_2.txt",
        "w",
        encoding="utf-8"
    ) as file:
        file.write("SOLARGUARD CONFIDENCE GATE EVALUATION\n")
        file.write("=" * 50 + "\n\n")
        file.write(summary.to_string(index=False))
        file.write("\n\nACTION DISTRIBUTION\n")
        file.write(action_counts.to_string(index=False))
        file.write(
            "\n\nThis is a descriptive evaluation of existing "
            "gate outputs, not a calibration study.\n"
        )

    print(summary.to_string(index=False))
    print("\nConfidence Gate evaluation completed.")


if __name__ == "__main__":
    main()

def evaluate_gate(df):
    results = []

    for confidence in CONFIDENCE_LABELS:
        subset = df[
            df["confidence_normalized"] == confidence
        ]

        results.append({
            "confidence": confidence,
            "sample_count": len(subset),
            "human_review_count": int(
                subset["status_normalized"]
                .str.contains("HUMAN_REVIEW", na=False)
                .sum()
            ),
            "normal_actions": int(
                (subset["action_normalized"] == "NORMAL").sum()
            ),
            "protective_actions": int(
                (subset["action_normalized"] == "PROTECTIVE").sum()
            ),
            "limited_actions": int(
                (subset["action_normalized"] == "LIMITED").sum()
            )
        })

    return pd.DataFrame(results)


def main():
    df = load_data()
    df = normalize_labels(df)

    summary = evaluate_gate(df)

    summary.to_csv(
        OUTPUT_DIR / "day74_gate_evaluation_2.csv",
        index=False
    )

    action_counts = (
        df["action_normalized"]
        .value_counts()
        .rename_axis("action")
        .reset_index(name="count")
    )

    action_counts.to_csv(
        OUTPUT_DIR / "day74_action_distribution_2.csv",
        index=False
    )

    with open(
        OUTPUT_DIR / "day74_gate_report_2.txt",
        "w",
        encoding="utf-8"
    ) as file:
        file.write("SOLARGUARD CONFIDENCE GATE EVALUATION\n")
        file.write("=" * 50 + "\n\n")
        file.write(summary.to_string(index=False))
        file.write("\n\nACTION DISTRIBUTION\n")
        file.write(action_counts.to_string(index=False))
        file.write(
            "\n\nThis is a descriptive evaluation of existing "
            "gate outputs, not a calibration study.\n"
        )

    print(summary.to_string(index=False))
    print("\nConfidence Gate evaluation completed.")


if __name__ == "__main__":
    main()
