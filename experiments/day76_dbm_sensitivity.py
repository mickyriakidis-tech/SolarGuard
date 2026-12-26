import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

from pathlib import Path
import json

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

PROJECT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

PARAMETERS_FILE = OUTPUT_DIR / "day31_dbm_parameters_2.json"

SOLAR_RADIUS_KM = 695700.0
DURATION_HOURS = 72
DT_SECONDS = 60


def load_parameters():
    with open(PARAMETERS_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    p = data["parameters"]

    return {
        "initial_speed": float(p["initial_cme_speed_km_s"]),
        "solar_wind_speed": float(p["solar_wind_speed_km_s"]),
        "gamma": float(p["drag_parameter_per_km"]),
        "initial_distance": (
            float(p["initial_distance_solar_radii"])
            * SOLAR_RADIUS_KM
        )
    }


def simulate_dbm(v0, wind, gamma, distance):
    steps = int(
        DURATION_HOURS * 3600 / DT_SECONDS
    )

    velocity = float(v0)
    position = float(distance)

    rows = []

    for step in range(steps + 1):
        time_hours = step * DT_SECONDS / 3600

        rows.append({
            "time_hours": time_hours,
            "velocity_km_s": velocity,
            "distance_km": position
        })

        acceleration = (
            -gamma
            * (velocity - wind)
            * abs(velocity - wind)
        )

        velocity = velocity + acceleration * DT_SECONDS

        position = position + (
            rows[-1]["velocity_km_s"] * DT_SECONDS
        )

        if not np.isfinite(velocity + position):
            raise ValueError("Numerical instability detected.")

    return pd.DataFrame(rows)


def generate_scenarios(parameters):
    variations = {
        "initial_speed": [0.90, 1.00, 1.10],
        "solar_wind_speed": [0.90, 1.00, 1.10],
        "gamma": [0.80, 1.00, 1.20]
    }

    scenarios = []

    for parameter, factors in variations.items():
        for factor in factors:
            values = parameters.copy()
            values[parameter] *= factor

            scenarios.append({
                "parameter": parameter,
                "factor": factor,
                "values": values
            })

    return scenarios

def main():
    parameters = load_parameters()
    scenarios = generate_scenarios(parameters)

    results = []
    curves = []

    for scenario in scenarios:
        values = scenario["values"]

        simulation = simulate_dbm(
            values["initial_speed"],
            values["solar_wind_speed"],
            values["gamma"],
            values["initial_distance"]
        )

        final = simulation.iloc[-1]

        results.append({
            "parameter": scenario["parameter"],
            "factor": scenario["factor"],
            "final_velocity_km_s": final["velocity_km_s"],
            "final_distance_km": final["distance_km"]
        })

        simulation["parameter"] = scenario["parameter"]
        simulation["factor"] = scenario["factor"]

        curves.append(simulation)

    summary = pd.DataFrame(results)
    curve_data = pd.concat(curves, ignore_index=True)

    summary.to_csv(
        OUTPUT_DIR / "day76_sensitivity_summary_2.csv",
        index=False
    )

    curve_data.to_csv(
        OUTPUT_DIR / "day76_sensitivity_curves_2.csv",
        index=False
    )

    fig, axes = plt.subplots(2, 1, figsize=(10, 9))

    for (parameter, factor), group in curve_data.groupby(
        ["parameter", "factor"]
    ):
        label = f"{parameter} x {factor:.2f}"

        axes[0].plot(
            group["time_hours"],
            group["velocity_km_s"],
            label=label
        )

        axes[1].plot(
            group["time_hours"],
            group["distance_km"] / SOLAR_RADIUS_KM,
            label=label
        )

    axes[0].set_title("DBM Sensitivity - Velocity")
    axes[0].set_ylabel("Velocity (km/s)")
    axes[1].set_title("DBM Sensitivity - Distance")
    axes[1].set_ylabel("Distance (Solar Radii)")
    axes[1].set_xlabel("Time (hours)")

    for axis in axes:
        axis.legend(fontsize=7)
        axis.grid(True)

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "day76_sensitivity_analysis_2.png",
        dpi=160
    )

    plt.close()

    print(summary.to_string(index=False))
    print("\nSensitivity evaluation completed.")


if __name__ == "__main__":
    main()
