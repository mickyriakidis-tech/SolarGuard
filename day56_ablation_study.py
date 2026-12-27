from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

INPUT_FILES = {
    "risk": OUTPUT_DIR / "day39_hybrid_risk_results_2.csv",
    "resources": OUTPUT_DIR / "day38_resource_simulation_2.csv",
    "physics": OUTPUT_DIR / "day36_integrated_dbm_results_2.csv"
}

RESULTS_FILE = OUTPUT_DIR / "day56_ablation_results_2.csv"
COMPONENTS_FILE = OUTPUT_DIR / "day56_component_inventory_2.csv"
PLOT_FILE = OUTPUT_DIR / "day56_ablation_comparison_2.png"
REPORT_FILE = OUTPUT_DIR / "day56_ablation_report_2.txt"


def load_csv(path):
    if not path.exists():
        return None

    try:
        return pd.read_csv(path)
    except Exception as error:
        print(f"Could not read {path.name}: {error}")
        return None


def find_column(data, candidates):
    if data is None:
        return None

    for candidate in candidates:
        if candidate in data.columns:
            return candidate

    return None


def get_numeric_mean(data, candidates):
    column = find_column(data, candidates)

    if column is None:
        return None

    values = pd.to_numeric(
        data[column],
        errors="coerce"
    ).dropna()

    if values.empty:
        return None

    return float(values.mean())


def inspect_components(risk, resources, physics):
    definitions = [
        {
            "component": "RISK_SCORE",
            "data": risk,
            "columns": [
                "risk_score",
                "hybrid_risk_score",
                "risk"
            ]
        },
        {
            "component": "BATTERY_ENERGY",
            "data": resources,
            "columns": [
                "battery_wh",
                "energy_wh",
                "remaining_energy_wh"
            ]
        },
        {
            "component": "RADIATION",
            "data": resources,
            "columns": [
                "radiation_index",
                "radiation_level"
            ]
        },
        {
            "component": "PHYSICS_VELOCITY",
            "data": physics,
            "columns": [
                "velocity_km_s",
                "velocity"
            ]
        }
    ]

    rows = []

    for definition in definitions:
        data = definition["data"]

        column = find_column(
            data,
            definition["columns"]
        )

        mean_value = get_numeric_mean(
            data,
            definition["columns"]
        )

        rows.append({
            "component": definition["component"],
            "available": mean_value is not None,
            "source_column": column or "NOT_FOUND",
            "descriptive_mean": (
                mean_value
                if mean_value is not None
                else np.nan
            ),
            "source_records": (
                len(data)
                if data is not None
                else 0
            )
        })

    return pd.DataFrame(rows)


def build_configurations(inventory):
    available = inventory[
        inventory["available"]
    ]["component"].tolist()

    configurations = {
        "FULL_AVAILABLE_SYSTEM": available,
        "WITHOUT_BATTERY_ENERGY": [
            item for item in available
            if item != "BATTERY_ENERGY"
        ],
        "WITHOUT_RADIATION": [
            item for item in available
            if item != "RADIATION"
        ],
        "WITHOUT_PHYSICS_VELOCITY": [
            item for item in available
            if item != "PHYSICS_VELOCITY"
        ]
    }

    return configurations

def evaluate_configurations(configurations):
    rows = []

    for name, components in configurations.items():
        rows.append({
            "configuration": name,
            "available_component_count": len(components),
            "included_components": ", ".join(components),
            "excluded_components": (
                "NONE"
                if name == "FULL_AVAILABLE_SYSTEM"
                else name.replace("WITHOUT_", "")
            ),
            "availability_fraction": (
                len(components) /
                max(
                    len(configurations["FULL_AVAILABLE_SYSTEM"]),
                    1
                )
            )
        })

    return pd.DataFrame(rows)


def create_plot(results):
    figure, axis = plt.subplots(figsize=(12, 6))

    axis.bar(
        results["configuration"],
        results["available_component_count"]
    )

    axis.set_title("SolarGuard Ablation Component Availability")
    axis.set_xlabel("Configuration")
    axis.set_ylabel("Available Components")
    axis.tick_params(axis="x", rotation=20)
    axis.grid(axis="y", alpha=0.3)

    figure.tight_layout()
    figure.savefig(
        PLOT_FILE,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close(figure)


def create_report(inventory, results):
    lines = [
        "SOLARGUARD ABLATION STUDY",
        "=" * 48,
        f"Created UTC: {datetime.now(timezone.utc).isoformat()}",
        "",
        "COMPONENT INVENTORY",
        inventory.to_string(index=False),
        "",
        "CONFIGURATION RESULTS",
        results.to_string(index=False),
        "",
        "SCIENTIFIC INTERPRETATION",
        "This version evaluates component availability.",
        "It does not measure predictive performance after component removal.",
        "",
        "LIMITATIONS",
        "The input datasets may not be timestamp-aligned.",
        "The component values have different physical meanings and units.",
        "Availability fraction is not a model accuracy metric.",
        "A predictive ablation requires identical independent test cases.",
        "All configurations must be evaluated using the same target labels.",
        "The resulting metrics should be compared using predefined criteria."
    ]

    REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


def run():
    risk = load_csv(INPUT_FILES["risk"])
    resources = load_csv(INPUT_FILES["resources"])
    physics = load_csv(INPUT_FILES["physics"])

    inventory = inspect_components(
        risk,
        resources,
        physics
    )

    configurations = build_configurations(
        inventory
    )

    results = evaluate_configurations(
        configurations
    )

    inventory.to_csv(
        COMPONENTS_FILE,
        index=False
    )

    results.to_csv(
        RESULTS_FILE,
        index=False
    )

    create_plot(results)
    create_report(inventory, results)

    print("Ablation study completed.")
    print(f"Results: {RESULTS_FILE}")
    print(f"Inventory: {COMPONENTS_FILE}")
    print(f"Report: {REPORT_FILE}")


if __name__ == "__main__":
    run()