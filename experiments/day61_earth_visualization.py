import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

from pathlib import Path
from datetime import datetime, timezone
import json

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(exist_ok=True)

INPUT_FILE = OUTPUT_DIR / "day60_noaa_provider_2.csv"

JSON_OUTPUT = OUTPUT_DIR / "day61_earth_visualization_2.json"
CSV_OUTPUT = OUTPUT_DIR / "day61_visualization_summary_2.csv"


def load_data():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            "Day 60 output is missing. "
            "Run day60_noaa_provider.py first."
        )

    df = pd.read_csv(INPUT_FILE)

    required = [
        "time_tag",
        "speed",
        "bz_gsm"
    ]

    for column in required:
        if column not in df.columns:
            raise ValueError(
                f"Required field missing: {column}"
            )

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
    ).sort_values("time_tag")


def classify_bz(value):

    if pd.isna(value):
        return "UNKNOWN"

    if value < 0:
        return "SOUTHWARD"

    if value > 0:
        return "NORTHWARD"

    return "NEAR_ZERO"


def main():

    df = load_data()

    latest = df.dropna(
        subset=["speed", "bz_gsm"]
    ).tail(1)

    if latest.empty:
        raise ValueError(
            "No complete Solar Wind and IMF Bz record."
        )

    row = latest.iloc[0]

    speed = float(row["speed"])
    bz = float(row["bz_gsm"])

    visualization_data = {
        "system": "SolarGuard",
        "module": "Earth Visualization",
        "generated_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "visualization": {
            "earth_globe": {
                "enabled": True,
                "type": "VISUAL_CONTEXT",
                "real_time_satellite_tracking": False
            },

            "space_weather_overlay": {
                "enabled": True,
                "data_source": "NOAA_SWPC",
                "measurement_timestamp_utc":
                    row["time_tag"].isoformat(),

                "solar_wind_speed_km_s": speed,
                "imf_bz_nt": bz,
                "imf_orientation": classify_bz(bz)
            },

            "cme_overlay": {
                "enabled": False,
                "status": "NO_CME_TRACKING_DATA_CONNECTED"
            },

            "satellite_overlay": {
                "enabled": False,
                "status": "NO_REAL_ORBIT_DATA_CONNECTED"
            }
        },

        "data_notes": [
            "Solar wind measurements are not geographic coordinates.",
            "The Earth globe is a visual context element.",
            "No real satellite position is inferred.",
            "CME and satellite overlays require separate data sources."
        ]
    }

    with open(
        JSON_OUTPUT,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            visualization_data,
            file,
            indent=4
        )

    summary = pd.DataFrame([{
        "timestamp_utc": row["time_tag"],
        "solar_wind_speed_km_s": speed,
        "imf_bz_nt": bz,
        "imf_orientation": classify_bz(bz),
        "earth_visualization_enabled": True,
        "real_satellite_tracking": False,
        "cme_tracking_enabled": False
    }])

    summary.to_csv(
        CSV_OUTPUT,
        index=False
    )

    print("DAY 61 FINISHED")
    print("Earth visualization data prepared.")
    print("JSON:", JSON_OUTPUT)
    print("CSV:", CSV_OUTPUT)


if __name__ == "__main__":
    main()

