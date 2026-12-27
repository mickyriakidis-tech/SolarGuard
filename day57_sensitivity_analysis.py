from pathlib import Path
from datetime import datetime, timezone
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

PARAMETERS_FILE = OUTPUT_DIR / "day31_dbm_parameters_2.json"

RESULTS_FILE = OUTPUT_DIR / "day57_sensitivity_results_2.csv"
SUMMARY_FILE = OUTPUT_DIR / "day57_sensitivity_summary_2.csv"
PLOT_FILE = OUTPUT_DIR / "day57_sensitivity_analysis_2.png"
REPORT_FILE = OUTPUT_DIR / "day57_sensitivity_report_2.txt"

SOLAR_RADIUS_KM = 695700.0
EARTH_DISTANCE_KM = 149597870.7


def load_parameters():
    if not PARAMETERS_FILE.exists():
        raise FileNotFoundError(
            f"Missing parameter file: {PARAMETERS_FILE}"
        )

    with PARAMETERS_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    parameters = data["parameters"]

    required = [
        "initial_cme_speed_km_s",
        "solar_wind_speed_km_s",
        "drag_parameter_per_km",
        "initial_distance_solar_radii"
    ]

    for key in required:
        if key not in parameters:
            raise ValueError(
                f"Missing parameter: {key}"
            )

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
        "initial_distance": (
            float(
                parameters["initial_distance_solar_radii"]
            ) * SOLAR_RADIUS_KM
        )
    }


def simulate_dbm(
    initial_speed,
    solar_wind_speed,
    gamma,
    initial_distance,
    duration_hours=120,
    dt_seconds=60
):
    if dt_seconds <= 0:
        raise ValueError("Time step must be positive.")

    steps = int(
        duration_hours * 3600 / dt_seconds
    )

    velocity = float(initial_speed)
    distance = float(initial_distance)

    rows = []

    for step in range(steps + 1):
        time_hours = (
            step * dt_seconds / 3600
        )

        rows.append({
            "time_hours": time_hours,
            "velocity_km_s": velocity,
            "distance_km": distance
        })

        acceleration = (
            -gamma
            * (velocity - solar_wind_speed)
            * abs(velocity - solar_wind_speed)
        )

        next_velocity = (
            velocity + acceleration * dt_seconds
        )

        if velocity > solar_wind_speed:
            next_velocity = max(
                next_velocity,
                solar_wind_speed
            )
        else:
            next_velocity = min(
                next_velocity,
                solar_wind_speed
            )

        distance += next_velocity * dt_seconds
        velocity = next_velocity

    return pd.DataFrame(rows)


def build_scenarios(base):
    factors = [
        0.8,
        0.9,
        1.0,
        1.1,
        1.2
    ]

    scenarios = []

    for factor in factors:
        scenarios.append({
            "parameter": "initial_speed",
            "factor": factor,
            "initial_speed": base["initial_speed"] * factor,
            "solar_wind_speed": base["solar_wind_speed"],
            "gamma": base["gamma"]
        })

        scenarios.append({
            "parameter": "solar_wind_speed",
            "factor": factor,
            "initial_speed": base["initial_speed"],
            "solar_wind_speed": (
                base["solar_wind_speed"] * factor
            ),
            "gamma": base["gamma"]
        })

        scenarios.append({
            "parameter": "gamma",
            "factor": factor,
            "initial_speed": base["initial_speed"],
            "solar_wind_speed": base["solar_wind_speed"],
            "gamma": base["gamma"] * factor
        })

    return scenarios

def run_sensitivity(base, scenarios):
    rows = []
    curves = []

    for scenario_index, scenario in enumerate(scenarios):
        simulation = simulate_dbm(
            initial_speed=scenario["initial_speed"],
            solar_wind_speed=scenario["solar_wind_speed"],
            gamma=scenario["gamma"],
            initial_distance=base["initial_distance"]
        )

        final = simulation.iloc[-1]

        rows.append({
            "scenario_id": scenario_index + 1,
            "parameter": scenario["parameter"],
            "factor": scenario["factor"],
            "initial_speed_km_s": scenario["initial_speed"],
            "solar_wind_speed_km_s": scenario["solar_wind_speed"],
            "gamma_per_km": scenario["gamma"],
            "final_velocity_km_s": final["velocity_km_s"],
            "final_distance_km": final["distance_km"],
            "distance_from_earth_km": (
                EARTH_DISTANCE_KM - final["distance_km"]
            )
        })

        simulation["scenario_id"] = scenario_index + 1
        simulation["parameter"] = scenario["parameter"]
        simulation["factor"] = scenario["factor"]

        curves.append(simulation)

    return (
        pd.DataFrame(rows),
        pd.concat(curves, ignore_index=True)
    )


def create_summary(results):
    return (
        results.groupby("parameter")
        .agg(
            minimum_final_distance_km=(
                "final_distance_km",
                "min"
            ),
            maximum_final_distance_km=(
                "final_distance_km",
                "max"
            ),
            minimum_final_velocity_km_s=(
                "final_velocity_km_s",
                "min"
            ),
            maximum_final_velocity_km_s=(
                "final_velocity_km_s",
                "max"
            )
        )
        .reset_index()
    )


def create_plot(curves):
    figure, axes = plt.subplots(
        1,
        3,
        figsize=(17, 6)
    )

    parameters = [
        "initial_speed",
        "solar_wind_speed",
        "gamma"
    ]

    for axis, parameter in zip(axes, parameters):
        subset = curves[
            curves["parameter"] == parameter
        ]

        for scenario_id, group in subset.groupby(
            "scenario_id"
        ):
            axis.plot(
                group["time_hours"],
                group["velocity_km_s"],
                label=f"Scenario {scenario_id}"
            )

        axis.set_title(parameter.replace("_", " ").title())
        axis.set_xlabel("Time (hours)")
        axis.set_ylabel("Velocity (km/s)")
        axis.grid(True, alpha=0.3)

    axes[-1].legend(
        fontsize=7,
        loc="best"
    )

    figure.tight_layout()
    figure.savefig(
        PLOT_FILE,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close(figure)


def create_report(results, summary):
    lines = [
        "SOLARGUARD DBM SENSITIVITY ANALYSIS",
        "=" * 52,
        f"Created UTC: {datetime.now(timezone.utc).isoformat()}",
        "",
        "SCENARIO RESULTS",
        results.to_string(index=False),
        "",
        "PARAMETER SUMMARY",
        summary.to_string(index=False),
        "",
        "METHODOLOGY",
        "One parameter is varied at a time.",
        "The remaining parameters are held at their baseline values.",
        "Each parameter is tested at 80%, 90%, 100%, 110%, and 120%.",
        "",
        "LIMITATIONS",
        "The baseline parameters are not calibrated probabilities.",
        "The parameter ranges are experimental perturbations.",
        "The simulation uses simplified one-dimensional DBM assumptions.",
        "The results are not operational CME arrival predictions."
    ]

    REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


def run():
    base = load_parameters()
    scenarios = build_scenarios(base)

    results, curves = run_sensitivity(
        base,
        scenarios
    )

    summary = create_summary(results)

    results.to_csv(
        RESULTS_FILE,
        index=False
    )

    summary.to_csv(
        SUMMARY_FILE,
        index=False
    )

    create_plot(curves)
    create_report(results, summary)

    print("Sensitivity analysis completed.")
    print(f"Results: {RESULTS_FILE}")
    print(f"Summary: {SUMMARY_FILE}")
    print(f"Plot: {PLOT_FILE}")
    print(f"Report: {REPORT_FILE}")


if __name__ == "__main__":
    run()