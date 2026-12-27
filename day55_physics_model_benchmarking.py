from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import time

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

INPUT_FILE = OUTPUT_DIR / "day36_integrated_dbm_results_2.csv"

RESULTS_FILE = OUTPUT_DIR / "day55_benchmark_results_2.csv"
SUMMARY_FILE = OUTPUT_DIR / "day55_benchmark_summary_2.csv"
PLOT_FILE = OUTPUT_DIR / "day55_benchmark_2.png"
REPORT_FILE = OUTPUT_DIR / "day55_benchmark_report_2.txt"

SOLAR_RADIUS_KM = 695700.0


def load_data():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Missing input file: {INPUT_FILE}"
        )

    data = pd.read_csv(INPUT_FILE)

    if "time_hours" not in data.columns:
        raise ValueError("Missing time_hours column.")

    if "velocity_km_s" not in data.columns:
        raise ValueError("Missing velocity_km_s column.")

    if not any(
        column in data.columns
        for column in ["distance_km", "distance_solar_radii"]
    ):
        raise ValueError("Missing supported distance column.")

    return data


def prepare_data(data):
    result = data.copy()

    result["time_hours"] = pd.to_numeric(
        result["time_hours"],
        errors="coerce"
    )

    result["velocity_km_s"] = pd.to_numeric(
        result["velocity_km_s"],
        errors="coerce"
    )

    if "distance_km" in result.columns:
        result["distance_km"] = pd.to_numeric(
            result["distance_km"],
            errors="coerce"
        )
    else:
        result["distance_solar_radii"] = pd.to_numeric(
            result["distance_solar_radii"],
            errors="coerce"
        )

        result["distance_km"] = (
            result["distance_solar_radii"]
            * SOLAR_RADIUS_KM
        )

    result = result.dropna(
        subset=[
            "time_hours",
            "velocity_km_s",
            "distance_km"
        ]
    )

    result = result.sort_values(
        "time_hours"
    ).reset_index(drop=True)

    if result.empty:
        raise ValueError("No valid physics records remain.")

    if result["time_hours"].duplicated().any():
        raise ValueError("Duplicate time_hours values detected.")

    return result


def calculate_metrics(reference, prediction):
    difference = prediction - reference

    return {
        "mae_km": float(
            np.mean(np.abs(difference))
        ),
        "rmse_km": float(
            np.sqrt(np.mean(difference ** 2))
        ),
        "maximum_error_km": float(
            np.max(np.abs(difference))
        )
    }


def constant_velocity_baseline(data):
    start = time.perf_counter()

    initial_distance = float(
        data["distance_km"].iloc[0]
    )

    initial_velocity = float(
        data["velocity_km_s"].iloc[0]
    )

    elapsed_seconds = (
        data["time_hours"].to_numpy() * 3600.0
    )

    prediction = (
        initial_distance
        + initial_velocity * elapsed_seconds
    )

    execution_time = time.perf_counter() - start

    return prediction, execution_time

def create_benchmark(data):
    reference = data["distance_km"].to_numpy()

    prediction, execution_time = (
        constant_velocity_baseline(data)
    )

    metrics = calculate_metrics(
        reference,
        prediction
    )

    results = pd.DataFrame([
        {
            "model": "DBM_REFERENCE",
            "mae_km": 0.0,
            "rmse_km": 0.0,
            "maximum_error_km": 0.0,
            "execution_time_seconds": np.nan
        },
        {
            "model": "CONSTANT_VELOCITY_BASELINE",
            **metrics,
            "execution_time_seconds": execution_time
        }
    ])

    comparison = pd.DataFrame({
        "time_hours": data["time_hours"],
        "dbm_distance_km": reference,
        "baseline_distance_km": prediction,
        "absolute_error_km": np.abs(
            prediction - reference
        )
    })

    return results, comparison


def create_plot(comparison):
    figure, axes = plt.subplots(
        2,
        1,
        figsize=(12, 9)
    )

    axes[0].plot(
        comparison["time_hours"],
        comparison["dbm_distance_km"],
        label="DBM reference"
    )

    axes[0].plot(
        comparison["time_hours"],
        comparison["baseline_distance_km"],
        linestyle="--",
        label="Constant velocity baseline"
    )

    axes[0].set_title("DBM and Constant Velocity Comparison")
    axes[0].set_xlabel("Time (hours)")
    axes[0].set_ylabel("Distance (km)")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(
        comparison["time_hours"],
        comparison["absolute_error_km"]
    )

    axes[1].set_title("Absolute Distance Error")
    axes[1].set_xlabel("Time (hours)")
    axes[1].set_ylabel("Absolute Error (km)")
    axes[1].grid(True, alpha=0.3)

    figure.tight_layout()
    figure.savefig(
        PLOT_FILE,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close(figure)


def create_report(results, comparison):
    lines = [
        "SOLARGUARD PHYSICS MODEL BENCHMARK",
        "=" * 52,
        f"Created UTC: {datetime.now(timezone.utc).isoformat()}",
        "",
        "BENCHMARK RESULTS",
        results.to_string(index=False),
        "",
        f"Compared records: {len(comparison)}",
        "",
        "METHODOLOGY",
        "The DBM trajectory is used as an internal reference.",
        "The baseline assumes constant velocity equal to the initial DBM velocity.",
        "Both trajectories use the same initial distance and time values.",
        "",
        "SCIENTIFIC LIMITATIONS",
        "The DBM reference is not an independent observed CME trajectory.",
        "Zero DBM reference error is not evidence of predictive accuracy.",
        "This experiment measures disagreement with the selected reference.",
        "Execution time depends on the computer and runtime environment."
    ]

    REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


def run():
    data = prepare_data(load_data())

    if len(data) < 2:
        raise ValueError(
            "At least two records are required."
        )

    results, comparison = create_benchmark(data)

    results.to_csv(
        RESULTS_FILE,
        index=False
    )

    comparison.to_csv(
        SUMMARY_FILE,
        index=False
    )

    create_plot(comparison)
    create_report(results, comparison)

    print("Physics benchmarking completed.")
    print(f"Results: {RESULTS_FILE}")
    print(f"Comparison: {SUMMARY_FILE}")
    print(f"Plot: {PLOT_FILE}")
    print(f"Report: {REPORT_FILE}")


if __name__ == "__main__":
    run()