import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

INPUT_FILE = OUTPUT_DIR / "day60_noaa_provider_2.csv"

CSV_OUTPUT = OUTPUT_DIR / "day63_historical_timeline_2.csv"
CHART_OUTPUT = OUTPUT_DIR / "day63_historical_timeline_2.png"
SUMMARY_OUTPUT = OUTPUT_DIR / "day63_historical_summary_2.csv"


def load_data():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            "Day 60 output is missing."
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

    df = df.dropna(
        subset=["time_tag"]
    )

    return df.sort_values("time_tag")


def create_hourly_timeline(df):
    indexed = df.set_index("time_tag")

    hourly = indexed.resample("1h").agg({
        "speed": "mean",
        "bz_gsm": "mean"
    })

    hourly["speed_measurements"] = (
        indexed["speed"].resample("1h").count()
    )

    hourly["bz_measurements"] = (
        indexed["bz_gsm"].resample("1h").count()
    )

    hourly["data_complete"] = (
        hourly["speed"].notna()
        & hourly["bz_gsm"].notna()
    )

    return hourly.reset_index()


def create_summary(hourly):
    summary = pd.DataFrame([{
        "records": len(hourly),
        "complete_hours": int(
            hourly["data_complete"].sum()
        ),
        "mean_speed_km_s": hourly["speed"].mean(),
        "max_speed_km_s": hourly["speed"].max(),
        "min_speed_km_s": hourly["speed"].min(),
        "mean_bz_nt": hourly["bz_gsm"].mean(),
        "minimum_bz_nt": hourly["bz_gsm"].min(),
        "maximum_bz_nt": hourly["bz_gsm"].max()
    }])

    return summary


def create_chart(hourly):
    plot_df = hourly.dropna(
        subset=["speed", "bz_gsm"]
    )

    if plot_df.empty:
        print("No complete hourly data for chart.")
        return

    fig, axes = plt.subplots(
        2, 1, figsize=(13, 8), sharex=True
    )

    axes[0].plot(
        plot_df["time_tag"],
        plot_df["speed"],
        linewidth=2
    )
    axes[0].set_title("Historical Solar Wind Speed")
    axes[0].set_ylabel("Speed (km/s)")
    axes[0].grid(alpha=0.3)

    axes[1].plot(
        plot_df["time_tag"],
        plot_df["bz_gsm"],
        linewidth=2
    )
    axes[1].axhline(0, linestyle="--", linewidth=1)
    axes[1].set_title("Historical IMF Bz")
    axes[1].set_ylabel("Bz (nT)")
    axes[1].set_xlabel("Time (UTC)")
    axes[1].grid(alpha=0.3)

    fig.autofmt_xdate()
    plt.tight_layout()
    plt.savefig(CHART_OUTPUT, dpi=200)
    plt.close()


def main():
    df = load_data()

    hourly = create_hourly_timeline(df)
    summary = create_summary(hourly)

    hourly.to_csv(CSV_OUTPUT, index=False)
    summary.to_csv(SUMMARY_OUTPUT, index=False)

    create_chart(hourly)

    print("\nDAY 63 FINISHED")
    print("Timeline:", CSV_OUTPUT)
    print("Summary:", SUMMARY_OUTPUT)
    print("Chart:", CHART_OUTPUT)
    print("\nSummary:")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()