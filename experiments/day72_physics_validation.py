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
DBM_FILE = OUTPUT_DIR / "day36_integrated_dbm_results_2.csv"

SOLAR_RADIUS_KM = 695700.0


def load_parameters():
    with open(PARAMETERS_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    parameters = data["parameters"]

    return {
        "initial_speed": float(
            parameters["initial_cme_speed_km_s"]
        ),
        "solar_wind_speed": float(
            parameters["solar_wind_speed_km_s"]
        ),
        "gamma": float(
            parameters["drag_parameter_per_km"]
        ),
        "initial_distance": float(
            parameters["initial_distance_solar_radii"]
        ) * SOLAR_RADIUS_KM
    }


def load_dbm():
    df = pd.read_csv(DBM_FILE)

    if "time_hours" not in df.columns:
        raise ValueError("Missing time_hours column.")

    if "velocity_km_s" not in df.columns:
        raise ValueError("Missing velocity_km_s column.")

    if "distance_km" not in df.columns:
        if "distance_solar_radii" in df.columns:
            df["distance_km"] = (
                pd.to_numeric(
                    df["distance_solar_radii"],
                    errors="coerce"
                ) * SOLAR_RADIUS_KM
            )
        else:
            raise ValueError("No supported distance column found.")

    for column in [
        "time_hours",
        "velocity_km_s",
        "distance_km"
    ]:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    df = df.dropna(
        subset=[
            "time_hours",
            "velocity_km_s",
            "distance_km"
        ]
    )

    return df.sort_values("time_hours").reset_index(drop=True)


def validate_physical_parameters(parameters):
    checks = {
        "initial_speed_positive":
            parameters["initial_speed"] > 0,
        "solar_wind_speed_nonnegative":
            parameters["solar_wind_speed"] >= 0,
        "gamma_positive":
            parameters["gamma"] > 0,
        "initial_distance_positive":
            parameters["initial_distance"] > 0
    }

    return checks

def analyze_results(df, parameters):
    velocity = df["velocity_km_s"].to_numpy()
    distance = df["distance_km"].to_numpy()
    time = df["time_hours"].to_numpy()

    checks = {
        "finite_velocity": bool(np.isfinite(velocity).all()),
        "finite_distance": bool(np.isfinite(distance).all()),
        "nonnegative_velocity": bool((velocity >= 0).all()),
        "nondecreasing_distance": bool(
            (np.diff(distance) >= -1e-6).all()
        ),
        "nondecreasing_time": bool(
            (np.diff(time) > 0).all()
        )
    }

    relative_speed = velocity - parameters["solar_wind_speed"]

    checks["relative_speed_trend"] = bool(
        np.all(
            np.diff(np.abs(relative_speed)) <= 1e-6
        )
    )

    return checks


def main():
    parameters = load_parameters()
    df = load_dbm()

    parameter_checks = validate_physical_parameters(parameters)
    result_checks = analyze_results(df, parameters)

    all_checks = {
        **parameter_checks,
        **result_checks
    }

    results = pd.DataFrame([
        {
            "check": name,
            "passed": passed
        }
        for name, passed in all_checks.items()
    ])

    results.to_csv(
        OUTPUT_DIR / "day72_physics_validation_2.csv",
        index=False
    )

    fig, axes = plt.subplots(2, 1, figsize=(10, 8))

    axes[0].plot(
        df["time_hours"],
        df["velocity_km_s"]
    )
    axes[0].set_title("DBM Velocity Validation")
    axes[0].set_xlabel("Time (hours)")
    axes[0].set_ylabel("Velocity (km/s)")
    axes[0].grid(True)

    axes[1].plot(
        df["time_hours"],
        df["distance_km"] / SOLAR_RADIUS_KM
    )
    axes[1].set_title("DBM Distance Validation")
    axes[1].set_xlabel("Time (hours)")
    axes[1].set_ylabel("Distance (Solar Radii)")
    axes[1].grid(True)

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "day72_physics_validation_2.png",
        dpi=160
    )
    plt.close()

    with open(
        OUTPUT_DIR / "day72_physics_report_2.txt",
        "w",
        encoding="utf-8"
    ) as file:
        file.write("SOLARGUARD PHYSICS VALIDATION\n")
        file.write("=" * 45 + "\n\n")

        file.write("PARAMETERS\n")

        for key, value in parameters.items():
            file.write(f"{key}: {value}\n")

        file.write("\nVALIDATION CHECKS\n")

        for key, value in all_checks.items():
            file.write(f"{key}: {value}\n")

        file.write(
            "\nThese checks assess numerical consistency, "
            "not agreement with observed CME arrival times.\n"
        )

    print(results.to_string(index=False))
    print("\nPhysics validation completed.")


if __name__ == "__main__":
    main()
