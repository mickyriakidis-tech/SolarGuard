import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# DAY 38 - SPACECRAFT RESOURCE SIMULATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(exist_ok=True)

PROFILE_FILE = (
    OUTPUT_DIR / "day37_spacecraft_profile_2.json"
)

SIMULATION_FILE = (
    OUTPUT_DIR / "day38_resource_simulation_2.csv"
)

SUMMARY_FILE = (
    OUTPUT_DIR / "day38_resource_summary_2.csv"
)

PLOT_FILE = (
    OUTPUT_DIR / "day38_resource_simulation_2.png"
)

REPORT_FILE = (
    OUTPUT_DIR / "day38_resource_report_2.txt"
)

SIMULATION_DURATION_HOURS = 72
TIME_STEP_HOURS = 1

SCENARIOS = {
    "NOMINAL": {
        "solar_generation_factor": 1.00,
        "consumption_multiplier": 1.00,
        "memory_growth_multiplier": 1.00,
        "radiation_growth_per_hour": 0.001
    },

    "ELEVATED": {
        "solar_generation_factor": 0.85,
        "consumption_multiplier": 1.15,
        "memory_growth_multiplier": 1.50,
        "radiation_growth_per_hour": 0.004
    },

    "SEVERE": {
        "solar_generation_factor": 0.60,
        "consumption_multiplier": 1.30,
        "memory_growth_multiplier": 2.00,
        "radiation_growth_per_hour": 0.008
    }
}

BASE_MEMORY_GROWTH_MB_PER_HOUR = 2.0


# ============================================================
# LOAD SPACECRAFT PROFILE
# ============================================================

def load_spacecraft_profile(file_path):
    if not file_path.exists():
        raise FileNotFoundError(
            f"Spacecraft profile not found: {file_path}. "
            "Run Day 37 first."
        )

    with open(
        file_path,
        "r",
        encoding="utf-8"
    ) as file:
        profile = json.load(file)

    required_sections = [
        "power_system",
        "communication_system",
        "onboard_computer",
        "radiation_monitoring"
    ]

    for section in required_sections:
        if section not in profile:
            raise ValueError(
                f"Missing spacecraft profile section: {section}"
            )

    return profile


# ============================================================
# VALIDATE INPUT PARAMETERS
# ============================================================

def validate_profile(profile):
    power = profile["power_system"]
    communication = profile["communication_system"]
    computer = profile["onboard_computer"]
    radiation = profile["radiation_monitoring"]

    required_positive_values = {
        "battery_capacity_wh": power["battery_capacity_wh"],
        "nominal_consumption_w": power["nominal_consumption_w"],
        "communication_nominal_power_w": (
            communication["nominal_power_w"]
        ),
        "total_memory_mb": computer["total_memory_mb"]
    }

    for name, value in required_positive_values.items():
        if not isinstance(value, (int, float)):
            raise ValueError(
                f"Invalid numeric parameter: {name}"
            )

        if not np.isfinite(value) or value <= 0:
            raise ValueError(
                f"Parameter must be positive and finite: {name}"
            )

    if not (
        0 <= power["initial_energy_wh"]
        <= power["battery_capacity_wh"]
    ):
        raise ValueError(
            "Initial battery energy is outside valid limits."
        )

    if not (
        0 <= computer["initial_memory_usage_mb"]
        <= computer["total_memory_mb"]
    ):
        raise ValueError(
            "Initial memory usage is outside valid limits."
        )

    if not (
        0 <= radiation["initial_exposure_index"] <= 1
    ):
        raise ValueError(
            "Initial radiation index must be between 0 and 1."
        )

    if power["solar_generation_w"] < 0:
        raise ValueError(
            "Solar generation cannot be negative."
        )

    if communication["reduced_power_w"] < 0:
        raise ValueError(
            "Reduced communication power cannot be negative."
        )


# ============================================================
# RESOURCE STATUS CLASSIFICATION
# ============================================================

def classify_energy_status(energy_wh, capacity_wh):
    remaining_fraction = energy_wh / capacity_wh

    if remaining_fraction <= 0:
        return "DEPLETED"

    if remaining_fraction < 0.20:
        return "CRITICAL"

    if remaining_fraction < 0.40:
        return "LOW"

    return "NORMAL"


def classify_memory_status(memory_mb, total_memory_mb):
    usage_fraction = memory_mb / total_memory_mb

    if usage_fraction >= 1.0:
        return "FULL"

    if usage_fraction >= 0.90:
        return "CRITICAL"

    if usage_fraction >= 0.75:
        return "HIGH"

    return "NORMAL"


def classify_radiation_status(
    exposure_index,
    warning_threshold,
    critical_threshold
):
    if exposure_index >= critical_threshold:
        return "CRITICAL"

    if exposure_index >= warning_threshold:
        return "WARNING"

    return "NORMAL"


# ============================================================
# SIMULATE ONE SCENARIO
# ============================================================

def simulate_scenario(
    scenario_name,
    scenario_parameters,
    profile
):
    power = profile["power_system"]
    communication = profile["communication_system"]
    computer = profile["onboard_computer"]
    radiation = profile["radiation_monitoring"]

    battery_capacity = float(
        power["battery_capacity_wh"]
    )

    initial_energy = float(
        power["initial_energy_wh"]
    )

    solar_generation = float(
        power["solar_generation_w"]
    )

    base_consumption = float(
        power["nominal_consumption_w"]
    )

    communication_power = float(
        communication["nominal_power_w"]
    )

    memory_capacity = float(
        computer["total_memory_mb"]
    )

    initial_memory = float(
        computer["initial_memory_usage_mb"]
    )

    initial_radiation = float(
        radiation["initial_exposure_index"]
    )

    warning_threshold = float(
        radiation["warning_threshold"]
    )

    critical_threshold = float(
        radiation["critical_threshold"]
    )

    solar_factor = scenario_parameters[
        "solar_generation_factor"
    ]

    consumption_multiplier = scenario_parameters[
        "consumption_multiplier"
    ]

    memory_multiplier = scenario_parameters[
        "memory_growth_multiplier"
    ]

    radiation_growth = scenario_parameters[
        "radiation_growth_per_hour"
    ]

    if not 0 <= solar_factor <= 1:
        raise ValueError(
            f"Invalid solar generation factor in {scenario_name}."
        )

    if consumption_multiplier <= 0:
        raise ValueError(
            f"Invalid consumption multiplier in {scenario_name}."
        )

    if memory_multiplier < 0 or radiation_growth < 0:
        raise ValueError(
            f"Invalid growth parameter in {scenario_name}."
        )

    energy = initial_energy
    memory = initial_memory
    radiation_index = initial_radiation

    total_consumption = (
        base_consumption + communication_power
    ) * consumption_multiplier

    effective_solar_generation = (
        solar_generation * solar_factor
    )

    memory_growth = (
        BASE_MEMORY_GROWTH_MB_PER_HOUR
        * memory_multiplier
    )

    records = []

    for hour in range(
        0,
        SIMULATION_DURATION_HOURS + 1,
        TIME_STEP_HOURS
    ):

        energy_status = classify_energy_status(
            energy,
            battery_capacity
        )

        memory_status = classify_memory_status(
            memory,
            memory_capacity
        )

        radiation_status = classify_radiation_status(
            radiation_index,
            warning_threshold,
            critical_threshold
        )

        records.append(
            {
                "scenario": scenario_name,
                "time_hours": hour,
                "battery_energy_wh": energy,
                "battery_remaining_percent": (
                    energy / battery_capacity
                ) * 100,
                "memory_usage_mb": memory,
                "memory_usage_percent": (
                    memory / memory_capacity
                ) * 100,
                "radiation_exposure_index": radiation_index,
                "energy_status": energy_status,
                "memory_status": memory_status,
                "radiation_status": radiation_status,
                "solar_generation_w": (
                    effective_solar_generation
                ),
                "total_consumption_w": total_consumption
            }
        )

        if hour == SIMULATION_DURATION_HOURS:
            break

        elapsed_hours = TIME_STEP_HOURS

        # Energy balance:
        # Energy change = (generation - consumption) * time.

        energy_change = (
            effective_solar_generation
            - total_consumption
        ) * elapsed_hours

        energy = np.clip(
            energy + energy_change,
            0,
            battery_capacity
        )

        # Simplified memory growth model.

        memory = min(
            memory + memory_growth * elapsed_hours,
            memory_capacity
        )

        # Normalized radiation exposure index.
        # This is not a physical radiation dose.

        radiation_index = min(
            radiation_index
            + radiation_growth * elapsed_hours,
            1.0
        )

    return pd.DataFrame(records)


# ============================================================
# GENERATE SCENARIO SUMMARY
# ============================================================

def create_scenario_summary(simulation_df):
    summary_records = []

    for scenario_name, group in simulation_df.groupby(
        "scenario",
        sort=False
    ):

        group = group.sort_values("time_hours")

        first_row = group.iloc[0]
        final_row = group.iloc[-1]

        depleted_rows = group[
            group["battery_energy_wh"] <= 0
        ]

        if depleted_rows.empty:
            depletion_hour = None
        else:
            depletion_hour = int(
                depleted_rows["time_hours"].iloc[0]
            )

        summary_records.append(
            {
                "scenario": scenario_name,
                "simulation_duration_hours": (
                    SIMULATION_DURATION_HOURS
                ),
                "initial_energy_wh": (
                    first_row["battery_energy_wh"]
                ),
                "final_energy_wh": (
                    final_row["battery_energy_wh"]
                ),
                "minimum_energy_wh": (
                    group["battery_energy_wh"].min()
                ),
                "battery_depletion_hour": depletion_hour,
                "final_energy_status": (
                    final_row["energy_status"]
                ),
                "initial_memory_mb": (
                    first_row["memory_usage_mb"]
                ),
                "final_memory_mb": (
                    final_row["memory_usage_mb"]
                ),
                "maximum_memory_usage_percent": (
                    group["memory_usage_percent"].max()
                ),
                "final_memory_status": (
                    final_row["memory_status"]
                ),
                "initial_radiation_index": (
                    first_row["radiation_exposure_index"]
                ),
                "final_radiation_index": (
                    final_row["radiation_exposure_index"]
                ),
                "final_radiation_status": (
                    final_row["radiation_status"]
                )
            }
        )

    return pd.DataFrame(summary_records)


# ============================================================
# CREATE RESOURCE SIMULATION PLOT
# ============================================================

def create_simulation_plot(simulation_df):
    figure, axes = plt.subplots(
        3,
        1,
        figsize=(12, 14),
        sharex=True
    )

    for scenario_name in SCENARIOS:
        group = simulation_df[
            simulation_df["scenario"] == scenario_name
        ]

        axes[0].plot(
            group["time_hours"],
            group["battery_energy_wh"],
            linewidth=2,
            label=scenario_name
        )

        axes[1].plot(
            group["time_hours"],
            group["memory_usage_mb"],
            linewidth=2,
            label=scenario_name
        )

        axes[2].plot(
            group["time_hours"],
            group["radiation_exposure_index"],
            linewidth=2,
            label=scenario_name
        )

    axes[0].set_ylabel("Battery Energy (Wh)")
    axes[0].set_title("Battery Energy Simulation")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    axes[1].set_ylabel("Memory Usage (MB)")
    axes[1].set_title("Onboard Computer Memory Simulation")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()

    axes[2].set_ylabel("Normalized Exposure Index")
    axes[2].set_xlabel("Simulation Time (hours)")
    axes[2].set_title("Radiation Exposure Index Simulation")
    axes[2].grid(True, alpha=0.3)
    axes[2].legend()

    axes[2].axhline(
        y=0.60,
        linestyle="--",
        label="Illustrative warning threshold"
    )

    axes[2].axhline(
        y=0.85,
        linestyle=":",
        label="Illustrative critical threshold"
    )

    axes[2].legend()

    figure.suptitle(
        "SolarGuard - Day 38 Resource Simulation",
        fontsize=15
    )

    figure.tight_layout()

    figure.savefig(
        PLOT_FILE,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(figure)


# ============================================================
# GENERATE SIMULATION REPORT
# ============================================================

def generate_report(profile, summary_df):
    power = profile["power_system"]

    communication = profile["communication_system"]

    report_lines = [
        "SOLARGUARD - DAY 38",
        "SPACECRAFT RESOURCE SIMULATION",
        "=" * 60,
        "",
        "SIMULATION CONFIGURATION",
        "-" * 35,
        f"Duration: {SIMULATION_DURATION_HOURS} hours",
        f"Time step: {TIME_STEP_HOURS} hour",
        f"Battery capacity: {power['battery_capacity_wh']} Wh",
        f"Initial battery energy: {power['initial_energy_wh']} Wh",
        f"Solar generation: {power['solar_generation_w']} W",
        f"Base spacecraft consumption: "
        f"{power['nominal_consumption_w']} W",
        f"Communication consumption: "
        f"{communication['nominal_power_w']} W",
        "",
        "SCENARIO RESULTS",
        "-" * 35
    ]

    for _, row in summary_df.iterrows():
        report_lines.extend(
            [
                "",
                f"Scenario: {row['scenario']}",
                f"Final battery energy: "
                f"{row['final_energy_wh']:.2f} Wh",
                f"Final energy status: "
                f"{row['final_energy_status']}",
                f"Battery depletion hour: "
                f"{row['battery_depletion_hour']}",
                f"Final memory usage: "
                f"{row['final_memory_mb']:.2f} MB",
                f"Final memory status: "
                f"{row['final_memory_status']}",
                f"Final radiation index: "
                f"{row['final_radiation_index']:.3f}",
                f"Final radiation status: "
                f"{row['final_radiation_status']}"
            ]
        )

    report_lines.extend(
        [
            "",
            "SCIENTIFIC LIMITATIONS",
            "-" * 35,
            "1. All scenario multipliers are hypothetical.",
            "2. Solar generation is treated as constant within each scenario.",
            "3. Power consumption is represented by a simplified constant load.",
            "4. Memory usage follows a simplified linear growth model.",
            "5. Radiation exposure is a normalized simulation index, "
            "not a physical dose.",
            "6. The model does not reproduce the complete behavior "
            "of a real spacecraft.",
            "7. Results are intended for research and educational "
            "decision-support experiments.",
            "",
            "MODEL INTERPRETATION",
            "-" * 35,
            "The simulation compares resource trends under different "
            "hypothetical operating conditions.",
            "It does not predict the behavior of a specific operational "
            "spacecraft."
        ]
    )

    with open(
        REPORT_FILE,
        "w",
        encoding="utf-8"
    ) as report:
        report.write("\n".join(report_lines))


# ============================================================
# MAIN EXECUTION
# ============================================================

def main():
    print("Starting Day 38 Resource Simulation...")

    profile = load_spacecraft_profile(
        PROFILE_FILE
    )

    validate_profile(profile)

    scenario_results = []

    for scenario_name, scenario_parameters in SCENARIOS.items():

        print(
            f"Simulating scenario: {scenario_name}"
        )

        scenario_df = simulate_scenario(
            scenario_name,
            scenario_parameters,
            profile
        )

        scenario_results.append(scenario_df)

    simulation_df = pd.concat(
        scenario_results,
        ignore_index=True
    )

    summary_df = create_scenario_summary(
        simulation_df
    )

    simulation_df.to_csv(
        SIMULATION_FILE,
        index=False
    )

    summary_df.to_csv(
        SUMMARY_FILE,
        index=False
    )

    create_simulation_plot(
        simulation_df
    )

    generate_report(
        profile,
        summary_df
    )

    print("\nDay 38 completed successfully.")

    print("\nGenerated files:")

    print(SIMULATION_FILE)
    print(SUMMARY_FILE)
    print(PLOT_FILE)
    print(REPORT_FILE)

    print("\nScenario summary:")

    print(
        summary_df.to_string(index=False)
    )


if __name__ == "__main__":
    main()