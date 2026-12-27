import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

INPUT_FILE = OUTPUT_DIR / "day60_noaa_provider_2.csv"

RESULT_FILE = OUTPUT_DIR / "day64_risk_analysis_2.csv"
SUMMARY_FILE = OUTPUT_DIR / "day64_risk_summary_2.csv"
CHART_FILE = OUTPUT_DIR / "day64_risk_analysis_2.png"


def load_data():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            "Missing Day 60 NOAA provider output."
        )

    df = pd.read_csv(INPUT_FILE)

    required = ["time_tag", "speed", "bz_gsm"]

    for col in required:
        if col not in df.columns:
            raise ValueError(f"Missing column: {col}")

    df["time_tag"] = pd.to_datetime(
        df["time_tag"], utc=True, errors="coerce"
    )

    df["speed"] = pd.to_numeric(
        df["speed"], errors="coerce"
    )

    df["bz_gsm"] = pd.to_numeric(
        df["bz_gsm"], errors="coerce"
    )

    return df.dropna(
        subset=["time_tag"]
    ).sort_values("time_tag").reset_index(drop=True)


def calculate_risk(df):
    result = df.copy()

    # Illustrative normalized indicators.
    # These are not official NOAA risk scales.

    result["speed_score"] = (
        (result["speed"] - 300) / 500 * 100
    ).clip(0, 100)

    result["bz_score"] = (
        (-result["bz_gsm"]) / 20 * 100
    ).clip(0, 100)

    result["risk_score"] = (
        0.5 * result["speed_score"]
        + 0.5 * result["bz_score"]
    )

    result["risk_level"] = np.select(
        [
            result["risk_score"] < 30,
            result["risk_score"] < 60
        ],
        [
            "LOW",
            "MODERATE"
        ],
        default="ELEVATED"
    )

    incomplete = (
        result["speed"].isna()
        | result["bz_gsm"].isna()
        | ~result["speed"].between(0, 3000)
        | ~result["bz_gsm"].between(-100, 100)
    )

    result.loc[incomplete, "risk_level"] = "NOT_ASSESSED"
    result.loc[incomplete, "risk_score"] = np.nan

    result["model_type"] = "ILLUSTRATIVE_INDICATOR"

    return result


def create_summary(df):
    assessed = df.dropna(
        subset=["risk_score"]
    )

    if assessed.empty:
        return pd.DataFrame([{
            "assessed_records": 0,
            "mean_risk_score": np.nan,
            "maximum_risk_score": np.nan,
            "elevated_records": 0
        }])

    return pd.DataFrame([{
        "assessed_records": len(assessed),
        "mean_risk_score": assessed["risk_score"].mean(),
        "maximum_risk_score": assessed["risk_score"].max(),
        "elevated_records": int(
            (assessed["risk_level"] == "ELEVATED").sum()
        ),
        "moderate_records": int(
            (assessed["risk_level"] == "MODERATE").sum()
        ),
        "low_records": int(
            (assessed["risk_level"] == "LOW").sum()
        )
    }])


def create_chart(df):
    plot_df = df.dropna(
        subset=["risk_score"]
    )

    if plot_df.empty:
        print("No assessed data available for chart.")
        return

    fig, ax = plt.subplots(figsize=(13, 6))

    ax.plot(
        plot_df["time_tag"],
        plot_df["risk_score"],
        linewidth=2,
        label="Illustrative Risk Indicator"
    )

    ax.axhline(
        30, linestyle="--", linewidth=1,
        label="Low / Moderate boundary"
    )

    ax.axhline(
        60, linestyle="--", linewidth=1,
        label="Moderate / Elevated boundary"
    )

    ax.set_title(
        "SolarGuard - Illustrative Space Weather Risk"
    )

    ax.set_xlabel("Time (UTC)")
    ax.set_ylabel("Indicator (0-100)")
    ax.set_ylim(0, 100)
    ax.grid(alpha=0.3)
    ax.legend()

    fig.autofmt_xdate()
    plt.tight_layout()
    plt.savefig(CHART_FILE, dpi=200)
    plt.close()


def main():
    df = load_data()

    result = calculate_risk(df)
    summary = create_summary(result)

    result.to_csv(RESULT_FILE, index=False)
    summary.to_csv(SUMMARY_FILE, index=False)

    create_chart(result)

    print("\nDAY 64 FINISHED")
    print("Results:", RESULT_FILE)
    print("Summary:", SUMMARY_FILE)
    print("Chart:", CHART_FILE)
    print("\nSummary:")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()