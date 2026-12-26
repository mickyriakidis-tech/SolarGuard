import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

PROJECT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

FILES = {
    "DBM": "day36_integrated_dbm_results_2.csv",
    "CME": "day33_cme_scenarios_2.csv",
    "RESOURCES": "day38_resource_simulation_2.csv",
    "RISK": "day39_hybrid_risk_results_2.csv",
    "GATE": "day49_decision_gate_results_2.csv"
}


def load_optional(name, filename):
    path = OUTPUT_DIR / filename

    if not path.exists():
        print(f"Unavailable source: {name}")
        return None

    try:
        df = pd.read_csv(path)

        if df.empty:
            print(f"Empty source: {name}")
            return None

        return df

    except Exception as error:
        print(f"Could not load {name}: {error}")
        return None


def find_numeric_column(df, candidates):
    for column in candidates:
        if column in df.columns:
            return column
    return None


def describe_numeric(df, column, module):
    values = pd.to_numeric(
        df[column],
        errors="coerce"
    ).dropna()

    if values.empty:
        return None

    return {
        "module": module,
        "metric": column,
        "count": len(values),
        "mean": values.mean(),
        "minimum": values.min(),
        "maximum": values.max(),
        "standard_deviation": values.std()
    }

def main():
    loaded = {
        name: load_optional(name, filename)
        for name, filename in FILES.items()
    }

    records = []

    metric_candidates = {
        "DBM": ["velocity_km_s"],
        "CME": ["velocity_km_s", "cme_speed_km_s"],
        "RESOURCES": [
            "battery_energy_wh",
            "memory_used_mb",
            "radiation_index"
        ],
        "RISK": ["risk_score", "hybrid_risk_score"]
    }

    for module, df in loaded.items():
        if df is None:
            continue

        for candidate in metric_candidates.get(module, []):
            column = find_numeric_column(df, [candidate])

            if column:
                record = describe_numeric(
                    df, column, module
                )

                if record:
                    records.append(record)

    comparison = pd.DataFrame(records)

    comparison.to_csv(
        OUTPUT_DIR / "day75_scientific_comparison_2.csv",
        index=False
    )

    if not comparison.empty:
        fig, ax = plt.subplots(figsize=(11, 6))

        labels = (
            comparison["module"] + " - "
            + comparison["metric"]
        )

        ax.bar(
            labels,
            comparison["mean"]
        )

        ax.set_title("SolarGuard Module Metric Overview")
        ax.set_ylabel("Mean value")
        ax.tick_params(axis="x", rotation=45)
        ax.grid(axis="y")

        plt.tight_layout()

        plt.savefig(
            OUTPUT_DIR / "day75_scientific_comparison_2.png",
            dpi=160
        )

        plt.close()

    with open(
        OUTPUT_DIR / "day75_scientific_report_2.txt",
        "w",
        encoding="utf-8"
    ) as file:
        file.write("SOLARGUARD SCIENTIFIC COMPARISON\n")
        file.write("=" * 50 + "\n\n")

        file.write(
            comparison.to_string(index=False)
            if not comparison.empty
            else "No comparable numeric metrics were available."
        )

        file.write(
            "\n\nMetrics have different units and meanings. "
            "Their raw values must not be interpreted as "
            "a common performance scale.\n"
        )

    print(comparison.to_string(index=False))
    print("\nScientific comparison completed.")


if __name__ == "__main__":
    main()