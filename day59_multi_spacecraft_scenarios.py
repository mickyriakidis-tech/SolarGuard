from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

PROFILES_FILE = OUTPUT_DIR / "day59_spacecraft_profiles_2.csv"
RESULTS_FILE = OUTPUT_DIR / "day59_multi_spacecraft_results_2.csv"
SUMMARY_FILE = OUTPUT_DIR / "day59_multi_spacecraft_summary_2.csv"
PLOT_FILE = OUTPUT_DIR / "day59_multi_spacecraft_plot_2.png"
REPORT_FILE = OUTPUT_DIR / "day59_multi_spacecraft_report_2.txt"

SIMULATION_HOURS = 72
TIME_STEP_HOURS = 1

SPACECRAFT_PROFILES = [
    {
        "spacecraft_id": "SPACECRAFT_A",
        "battery_capacity_wh": 1200.0,
        "initial_energy_wh": 960.0,
        "solar_generation_w": 180.0,
        "nominal_consumption_w": 100.0,
        "protective_consumption_w": 65.0,
        "initial_memory_mb": 1024.0,
        "memory_capacity_mb": 4096.0,
        "memory_growth_mb_per_hour": 8.0,
        "radiation_baseline": 0.10
    },
    {
        "spacecraft_id": "SPACECRAFT_B",
        "battery_capacity_wh": 900.0,
        "initial_energy_wh": 720.0,
        "solar_generation_w": 130.0,
        "nominal_consumption_w": 95.0,
        "protective_consumption_w": 60.0,
        "initial_memory_mb": 800.0,
        "memory_capacity_mb": 3072.0,
        "memory_growth_mb_per_hour": 10.0,
        "radiation_baseline": 0.15
    },
    {
        "spacecraft_id": "SPACECRAFT_C",
        "battery_capacity_wh": 1500.0,
        "initial_energy_wh": 1200.0,
        "solar_generation_w": 220.0,
        "nominal_consumption_w": 125.0,
        "protective_consumption_w": 80.0,
        "initial_memory_mb": 1500.0,
        "memory_capacity_mb": 6144.0,
        "memory_growth_mb_per_hour": 6.0,
        "radiation_baseline": 0.08
    }
]

SCENARIOS = {
    "NOMINAL": {
        "solar_generation_factor": 1.0,
        "radiation_increment": 0.00,
        "memory_growth_factor": 1.0
    },
    "ELEVATED": {
        "solar_generation_factor": 0.85,
        "radiation_increment": 0.15,
        "memory_growth_factor": 1.2
    },
    "SEVERE": {
        "solar_generation_factor": 0.65,
        "radiation_increment": 0.35,
        "memory_growth_factor": 1.5
    }
}


def validate_profiles(profiles):
    required = [
        "spacecraft_id",
        "battery_capacity_wh",
        "initial_energy_wh",
        "solar_generation_w",
        "nominal_consumption_w",
        "protective_consumption_w",
        "initial_memory_mb",
        "memory_capacity_mb",
        "memory_growth_mb_per_hour",
        "radiation_baseline"
    ]

    for profile in profiles:
        for field in required:
            if field not in profile:
                raise ValueError(
                    f"Missing {field} in spacecraft profile."
                )

        if profile["battery_capacity_wh"] <= 0:
            raise ValueError(
                "Battery capacity must be positive."
            )

        if not (
            0 <= profile["initial_energy_wh"]
            <= profile["battery_capacity_wh"]
        ):
            raise ValueError(
                "Initial energy is outside battery limits."
            )

        if profile["initial_memory_mb"] < 0:
            raise ValueError(
                "Initial memory cannot be negative."
            )

        if (
            profile["initial_memory_mb"]
            > profile["memory_capacity_mb"]
        ):
            raise ValueError(
                "Initial memory exceeds memory capacity."
            )


def simulate_spacecraft(profile, scenario_name, scenario):
    energy = float(profile["initial_energy_wh"])
    memory = float(profile["initial_memory_mb"])

    rows = []

    for hour in range(SIMULATION_HOURS + 1):
        radiation = min(
            1.0,
            profile["radiation_baseline"]
            + scenario["radiation_increment"]
        )

        generation = (
            profile["solar_generation_w"]
            * scenario["solar_generation_factor"]
        )

        consumption = profile["nominal_consumption_w"]

        net_energy = (
            generation - consumption
        ) * TIME_STEP_HOURS

        energy = np.clip(
            energy + net_energy,
            0,
            profile["battery_capacity_wh"]
        )

        memory += (
            profile["memory_growth_mb_per_hour"]
            * scenario["memory_growth_factor"]
            * TIME_STEP_HOURS
        )

        memory = min(
            memory,
            profile["memory_capacity_mb"]
        )

        rows.append({
            "spacecraft_id": profile["spacecraft_id"],
            "scenario": scenario_name,
            "time_hours": hour,
            "battery_energy_wh": energy,
            "battery_percentage": (
                energy
                / profile["battery_capacity_wh"]
                * 100
            ),
            "memory_used_mb": memory,
            "memory_percentage": (
                memory
                / profile["memory_capacity_mb"]
                * 100
            ),
            "radiation_index": radiation,
            "solar_generation_w": generation,
            "power_consumption_w": consumption
        })

    return pd.DataFrame(rows)

def build_profile_table():
    return pd.DataFrame(
        SPACECRAFT_PROFILES
    )


def run_all_simulations():
    all_results = []

    for profile in SPACECRAFT_PROFILES:
        for scenario_name, scenario in SCENARIOS.items():
            simulation = simulate_spacecraft(
                profile,
                scenario_name,
                scenario
            )

            all_results.append(simulation)

    return pd.concat(
        all_results,
        ignore_index=True
    )


def create_summary(results):
    summary = (
        results.groupby(
            ["spacecraft_id", "scenario"]
        )
        .agg(
            final_battery_wh=(
                "battery_energy_wh",
                "last"
            ),
            minimum_battery_percentage=(
                "battery_percentage",
                "min"
            ),
            final_memory_mb=(
                "memory_used_mb",
                "last"
            ),
            maximum_memory_percentage=(
                "memory_percentage",
                "max"
            ),
            maximum_radiation_index=(
                "radiation_index",
                "max"
            )
        )
        .reset_index()
    )

    return summary


def create_plot(results):
    figure, axes = plt.subplots(
        2,
        1,
        figsize=(13, 10)
    )

    for spacecraft_id in results["spacecraft_id"].unique():
        subset = results[
            (results["spacecraft_id"] == spacecraft_id)
            & (results["scenario"] == "SEVERE")
        ]

        axes[0].plot(
            subset["time_hours"],
            subset["battery_percentage"],
            label=spacecraft_id
        )

        axes[1].plot(
            subset["time_hours"],
            subset["memory_percentage"],
            label=spacecraft_id
        )

    axes[0].set_title("Battery Evolution — Severe Scenario")
    axes[0].set_xlabel("Time (hours)")
    axes[0].set_ylabel("Battery (%)")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    axes[1].set_title("Memory Evolution — Severe Scenario")
    axes[1].set_xlabel("Time (hours)")
    axes[1].set_ylabel("Memory Used (%)")
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    figure.tight_layout()
    figure.savefig(
        PLOT_FILE,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close(figure)


def create_report(profiles, results, summary):
    lines = [
        "SOLARGUARD MULTI-SPACECRAFT SIMULATION",
        "=" * 58,
        f"Created UTC: {datetime.now(timezone.utc).isoformat()}",
        "",
        "SPACECRAFT PROFILES",
        profiles.to_string(index=False),
        "",
        "SIMULATION SUMMARY",
        summary.to_string(index=False),
        "",
        "SIMULATION CONFIGURATION",
        f"Duration: {SIMULATION_HOURS} hours",
        f"Time step: {TIME_STEP_HOURS} hour",
        f"Spacecraft profiles: {len(SPACECRAFT_PROFILES)}",
        f"Scenario types: {len(SCENARIOS)}",
        "",
        "LIMITATIONS",
        "All spacecraft profiles are hypothetical.",
        "All scenario parameters are synthetic.",
        "This simulation is not a faithful replica of any real spacecraft.",
        "The model does not control spacecraft hardware.",
        "Thermal and communication subsystems are not dynamically simulated.",
        "The results are suitable for controlled software experiments only."
    ]

    REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


def run():
    validate_profiles(
        SPACECRAFT_PROFILES
    )

    profiles = build_profile_table()
    results = run_all_simulations()
    summary = create_summary(results)

    profiles.to_csv(
        PROFILES_FILE,
        index=False
    )

    results.to_csv(
        RESULTS_FILE,
        index=False
    )

    summary.to_csv(
        SUMMARY_FILE,
        index=False
    )

    create_plot(results)

    create_report(
        profiles,
        results,
        summary
    )

    print("Multi-spacecraft simulation completed.")
    print(f"Profiles: {PROFILES_FILE}")
    print(f"Results: {RESULTS_FILE}")
    print(f"Summary: {SUMMARY_FILE}")
    print(f"Plot: {PLOT_FILE}")
    print(f"Report: {REPORT_FILE}")


if __name__ == "__main__":
    run()