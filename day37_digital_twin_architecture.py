import json
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd


# ============================================================
# DAY 37 - SPACECRAFT DIGITAL TWIN ARCHITECTURE
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(exist_ok=True)

PROFILE_FILE = (
    OUTPUT_DIR / "day37_spacecraft_profile_2.json"
)

VALIDATION_FILE = (
    OUTPUT_DIR / "day37_architecture_validation_2.csv"
)

REPORT_FILE = (
    OUTPUT_DIR / "day37_architecture_report_2.txt"
)


# ============================================================
# SPACECRAFT CONFIGURATION
# ============================================================

spacecraft = {
    "project": "SolarGuard",

    "model_name": "SolarGuard Simulated Spacecraft",

    "model_type": "Simulation-Based Digital Twin Prototype",

    "profile_version": "1.0",

    "created_utc": datetime.now(
        timezone.utc
    ).isoformat(),

    "data_classification": "HYPOTHETICAL_SIMULATION",

    "mission": {
        "mission_type": "Earth Observation",
        "operational_mode": "NOMINAL",
        "simulation_duration_hours": 72
    },

    "power_system": {
        "battery_capacity_wh": 1200.0,
        "initial_energy_wh": 960.0,
        "solar_generation_w": 180.0,
        "nominal_consumption_w": 100.0,
        "protective_mode_consumption_w": 65.0
    },

    "communication_system": {
        "nominal_power_w": 25.0,
        "reduced_power_w": 10.0,
        "communication_available": True,
        "data_rate_mbps": 20.0
    },

    "onboard_computer": {
        "total_memory_mb": 4096.0,
        "initial_memory_usage_mb": 1024.0,
        "nominal_cpu_load_percent": 35.0,
        "maximum_cpu_load_percent": 100.0
    },

    "radiation_monitoring": {
        "initial_exposure_index": 0.10,
        "warning_threshold": 0.60,
        "critical_threshold": 0.85,
        "measurement_unit": "SIMULATED_NORMALIZED_INDEX"
    },

    "thermal_system": {
        "nominal_temperature_c": 20.0,
        "minimum_temperature_c": -20.0,
        "maximum_temperature_c": 60.0,
        "thermal_status": "NOMINAL"
    },

    "initial_status": {
        "spacecraft_status": "OPERATIONAL",
        "power_status": "NOMINAL",
        "computer_status": "NOMINAL",
        "communication_status": "AVAILABLE"
    }
}


# ============================================================
# VALIDATION FUNCTIONS
# ============================================================

validation_results = []


def add_validation(
    parameter,
    value,
    condition,
    description
):
    passed = bool(condition)

    validation_results.append(
        {
            "parameter": parameter,
            "value": value,
            "validation": description,
            "status": "PASS" if passed else "FAIL"
        }
    )

    return passed


def validate_positive(
    parameter,
    value
):
    return add_validation(
        parameter,
        value,
        isinstance(value, (int, float))
        and value > 0,
        "Must be greater than zero"
    )


def validate_non_negative(
    parameter,
    value
):
    return add_validation(
        parameter,
        value,
        isinstance(value, (int, float))
        and value >= 0,
        "Must be zero or greater"
    )


# ============================================================
# PROFILE VALIDATION
# ============================================================

print("Starting Day 37 Digital Twin Architecture...")

power = spacecraft["power_system"]

communication = spacecraft["communication_system"]

computer = spacecraft["onboard_computer"]

radiation = spacecraft["radiation_monitoring"]

thermal = spacecraft["thermal_system"]


# Power system checks

validate_positive(
    "battery_capacity_wh",
    power["battery_capacity_wh"]
)

validate_non_negative(
    "initial_energy_wh",
    power["initial_energy_wh"]
)

add_validation(
    "initial_energy_within_capacity",
    power["initial_energy_wh"],
    power["initial_energy_wh"]
    <= power["battery_capacity_wh"],
    "Initial energy must not exceed battery capacity"
)

validate_non_negative(
    "solar_generation_w",
    power["solar_generation_w"]
)

validate_positive(
    "nominal_consumption_w",
    power["nominal_consumption_w"]
)

validate_positive(
    "protective_mode_consumption_w",
    power["protective_mode_consumption_w"]
)


# Communication system checks

validate_positive(
    "communication_nominal_power_w",
    communication["nominal_power_w"]
)

validate_positive(
    "communication_reduced_power_w",
    communication["reduced_power_w"]
)

validate_positive(
    "communication_data_rate_mbps",
    communication["data_rate_mbps"]
)


# Onboard computer checks

validate_positive(
    "total_memory_mb",
    computer["total_memory_mb"]
)

validate_non_negative(
    "initial_memory_usage_mb",
    computer["initial_memory_usage_mb"]
)

add_validation(
    "memory_usage_within_capacity",
    computer["initial_memory_usage_mb"],
    computer["initial_memory_usage_mb"]
    <= computer["total_memory_mb"],
    "Memory usage must not exceed total memory"
)

add_validation(
    "cpu_load_within_range",
    computer["nominal_cpu_load_percent"],
    0 <= computer["nominal_cpu_load_percent"] <= 100,
    "CPU load must be between 0 and 100 percent"
)


# Radiation monitoring checks

add_validation(
    "radiation_index_range",
    radiation["initial_exposure_index"],
    0 <= radiation["initial_exposure_index"] <= 1,
    "Normalized radiation index must be between 0 and 1"
)

add_validation(
    "radiation_threshold_order",
    radiation["warning_threshold"],
    0 <= radiation["warning_threshold"]
    < radiation["critical_threshold"] <= 1,
    "Warning threshold must be lower than critical threshold"
)


# Thermal system checks

add_validation(
    "thermal_temperature_range",
    thermal["nominal_temperature_c"],
    thermal["minimum_temperature_c"]
    <= thermal["nominal_temperature_c"]
    <= thermal["maximum_temperature_c"],
    "Nominal temperature must be within thermal limits"
)


# ============================================================
# CREATE VALIDATION DATAFRAME
# ============================================================

validation_df = pd.DataFrame(
    validation_results
)

validation_df.to_csv(
    VALIDATION_FILE,
    index=False
)

failed_checks = validation_df[
    validation_df["status"] == "FAIL"
]

if not failed_checks.empty:
    print("Architecture validation failed.")

    print(
        failed_checks.to_string(index=False)
    )

    raise ValueError(
        "The spacecraft profile contains invalid parameters."
    )


# ============================================================
# ADD ARCHITECTURE SUMMARY
# ============================================================

spacecraft["architecture_summary"] = {
    "subsystems": [
        "Power System",
        "Communication System",
        "Onboard Computer",
        "Radiation Monitoring",
        "Thermal System"
    ],

    "subsystem_count": 5,

    "validation_status": "PASSED",

    "validation_checks": len(validation_df),

    "failed_checks": len(failed_checks)
}


# ============================================================
# SAVE SPACECRAFT PROFILE
# ============================================================

with open(
    PROFILE_FILE,
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        spacecraft,
        file,
        indent=4,
        ensure_ascii=False
    )


# ============================================================
# GENERATE ARCHITECTURE REPORT
# ============================================================

with open(
    REPORT_FILE,
    "w",
    encoding="utf-8"
) as report:

    report.write(
        "SOLARGUARD - DAY 37\n"
    )

    report.write(
        "SPACECRAFT DIGITAL TWIN ARCHITECTURE\n"
    )

    report.write("=" * 55 + "\n\n")

    report.write(
        f"Model: {spacecraft['model_name']}\n"
    )

    report.write(
        f"Model type: {spacecraft['model_type']}\n"
    )

    report.write(
        f"Classification: "
        f"{spacecraft['data_classification']}\n\n"
    )

    report.write("SUBSYSTEMS\n")
    report.write("-" * 30 + "\n")

    for subsystem in spacecraft[
        "architecture_summary"
    ]["subsystems"]:

        report.write(
            f"- {subsystem}\n"
        )

    report.write("\nPOWER SYSTEM\n")
    report.write("-" * 30 + "\n")

    report.write(
        f"Battery capacity: "
        f"{power['battery_capacity_wh']} Wh\n"
    )

    report.write(
        f"Initial energy: "
        f"{power['initial_energy_wh']} Wh\n"
    )

    report.write("\nCOMPUTER SYSTEM\n")
    report.write("-" * 30 + "\n")

    report.write(
        f"Total memory: "
        f"{computer['total_memory_mb']} MB\n"
    )

    report.write(
        f"Initial memory usage: "
        f"{computer['initial_memory_usage_mb']} MB\n"
    )

    report.write("\nRADIATION MONITORING\n")
    report.write("-" * 30 + "\n")

    report.write(
        f"Initial exposure index: "
        f"{radiation['initial_exposure_index']}\n"
    )

    report.write(
        f"Warning threshold: "
        f"{radiation['warning_threshold']}\n"
    )

    report.write(
        f"Critical threshold: "
        f"{radiation['critical_threshold']}\n"
    )

    report.write("\nVALIDATION RESULTS\n")
    report.write("-" * 30 + "\n")

    report.write(
        f"Total checks: {len(validation_df)}\n"
    )

    report.write(
        f"Passed checks: "
        f"{len(validation_df) - len(failed_checks)}\n"
    )

    report.write(
        f"Failed checks: {len(failed_checks)}\n"
    )

    report.write("\nSCIENTIFIC LIMITATIONS\n")
    report.write("-" * 30 + "\n")

    report.write(
        "1. This is a simulation-based spacecraft profile.\n"
    )

    report.write(
        "2. The spacecraft parameters are hypothetical.\n"
    )

    report.write(
        "3. The radiation exposure index is normalized "
        "and does not represent a physical radiation dose.\n"
    )

    report.write(
        "4. The architecture is not a validated replica "
        "of an operational spacecraft.\n"
    )

    report.write(
        "5. The prototype is intended for research and "
        "educational decision-support experiments.\n"
    )


# ============================================================
# FINAL STATUS
# ============================================================

print("\nDay 37 completed successfully.")

print(f"Spacecraft profile: {PROFILE_FILE}")

print(f"Validation results: {VALIDATION_FILE}")

print(f"Architecture report: {REPORT_FILE}")

print(
    f"Validation checks passed: "
    f"{len(validation_df) - len(failed_checks)}"
)

print(
    f"Validation checks failed: "
    f"{len(failed_checks)}"
)