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

PROFILE_FILE = OUTPUT_DIR / "day37_spacecraft_profile_2.json"
RESOURCE_FILE = OUTPUT_DIR / "day38_resource_simulation_2.csv"


def load_profile():
    with open(PROFILE_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def load_resources():
    if not RESOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Resource file not found: {RESOURCE_FILE}"
        )

    df = pd.read_csv(RESOURCE_FILE)

    if "scenario" not in df.columns:
        raise ValueError("Missing scenario column.")

    if "time_hours" not in df.columns:
        raise ValueError("Missing time_hours column.")

    return df


def find_column(df, candidates):
    for candidate in candidates:
        if candidate in df.columns:
            return candidate

    return None


def validate_profile(profile):
    power = profile.get("power_system", {})
    computer = profile.get("onboard_computer", {})
    radiation = profile.get("radiation_monitoring", {})

    checks = {
        "battery_capacity_positive":
            float(power.get("battery_capacity_wh", 0)) > 0,

        "initial_energy_nonnegative":
            float(power.get("initial_energy_wh", -1)) >= 0,

        "memory_capacity_positive":
            float(computer.get("total_memory_mb", 0)) > 0,

        "initial_memory_nonnegative":
            float(computer.get("initial_memory_mb", -1)) >= 0,

        "radiation_warning_below_critical":
            float(radiation.get("warning_threshold", 1))
            < float(radiation.get("critical_threshold", 0))
    }

    return checks


def prepare_resources(df):
    battery_column = find_column(
        df,
        ["battery_energy_wh", "energy_wh", "remaining_energy_wh"]
    )

    memory_column = find_column(
        df,
        ["memory_used_mb", "memory_usage_mb", "used_memory_mb"]
    )

    radiation_column = find_column(
        df,
        ["radiation_index", "radiation_exposure_index"]
    )

    return {
        "battery": battery_column,
        "memory": memory_column,
        "radiation": radiation_column
    }

def validate_resource_data(df, columns, profile):
    checks = {}

    power = profile.get("power_system", {})
    computer = profile.get("onboard_computer", {})

    if columns["battery"]:
        battery = pd.to_numeric(
            df[columns["battery"]],
            errors="coerce"
        )

        capacity = float(
            power.get("battery_capacity_wh", np.nan)
        )

        checks["battery_values_valid"] = bool(
            battery.notna().all()
            and (battery >= 0).all()
            and (battery <= capacity).all()
        )

    if columns["memory"]:
        memory = pd.to_numeric(
            df[columns["memory"]],
            errors="coerce"
        )

        capacity = float(
            computer.get("total_memory_mb", np.nan)
        )

        checks["memory_values_valid"] = bool(
            memory.notna().all()
            and (memory >= 0).all()
            and (memory <= capacity).all()
        )

    if columns["radiation"]:
        radiation = pd.to_numeric(
            df[columns["radiation"]],
            errors="coerce"
        )

        checks["radiation_values_valid"] = bool(
            radiation.notna().all()
            and (radiation >= 0).all()
            and (radiation <= 1).all()
        )

    checks["scenario_labels_present"] = bool(
        df["scenario"].notna().all()
    )

    checks["time_values_valid"] = bool(
        pd.to_numeric(
            df["time_hours"],
            errors="coerce"
        ).notna().all()
    )

    return checks


def create_comparison_plot(df, columns):
    metrics = [
        ("battery", "Battery Energy (Wh)"),
        ("memory", "Memory Usage (MB)"),
        ("radiation", "Radiation Index")
    ]

    available = [
        (key, title)
        for key, title in metrics
        if columns[key] is not None
    ]

    if not available:
        return

    fig, axes = plt.subplots(
        len(available),
        1,
        figsize=(10, 4 * len(available))
    )

    if len(available) == 1:
        axes = [axes]

    for axis, (key, title) in zip(axes, available):
        column = columns[key]

        for scenario, group in df.groupby("scenario"):
            group = group.sort_values("time_hours")

            axis.plot(
                group["time_hours"],
                pd.to_numeric(group[column], errors="coerce"),
                label=str(scenario)
            )

        axis.set_title(title)
        axis.set_xlabel("Time (hours)")
        axis.legend()
        axis.grid(True)

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "day73_resource_validation_2.png",
        dpi=160
    )

    plt.close()


def main():
    profile = load_profile()
    df = load_resources()

    profile_checks = validate_profile(profile)
    columns = prepare_resources(df)

    resource_checks = validate_resource_data(
        df,
        columns,
        profile
    )

    all_checks = {
        **profile_checks,
        **resource_checks
    }

    results = pd.DataFrame([
        {"check": key, "passed": value}
        for key, value in all_checks.items()
    ])

    results.to_csv(
        OUTPUT_DIR / "day73_twin_validation_2.csv",
        index=False
    )

    create_comparison_plot(df, columns)

    with open(
        OUTPUT_DIR / "day73_twin_report_2.txt",
        "w",
        encoding="utf-8"
    ) as file:
        file.write("SOLARGUARD DIGITAL TWIN VALIDATION\n")
        file.write("=" * 50 + "\n\n")

        for key, value in all_checks.items():
            file.write(f"{key}: {value}\n")

        file.write(
            "\nThis validation concerns a hypothetical spacecraft "
            "simulation profile, not a real spacecraft.\n"
        )

    print(results.to_string(index=False))
    print("\nDigital Twin validation completed.")


if __name__ == "__main__":
    main()

