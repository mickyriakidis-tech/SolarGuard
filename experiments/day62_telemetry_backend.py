import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import numpy as np
import json

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

INPUT_FILE = OUTPUT_DIR / "day60_noaa_provider_2.csv"

CSV_OUTPUT = OUTPUT_DIR / "day62_telemetry_2.csv"
JSON_OUTPUT = OUTPUT_DIR / "day62_telemetry_status_2.json"
REPORT_OUTPUT = OUTPUT_DIR / "day62_telemetry_report_2.txt"


def load_data():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Missing input: {INPUT_FILE}. "
            "Run Day 60 first."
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

    return df.sort_values("time_tag").reset_index(drop=True)


def evaluate_quality(df):
    result = df.copy()

    result["speed_valid"] = result["speed"].between(
        0, 3000
    )
    result["bz_valid"] = result["bz_gsm"].between(
        -100, 100
    )

    result["complete"] = (
        result["time_tag"].notna()
        & result["speed"].notna()
        & result["bz_gsm"].notna()
    )

    result["quality_status"] = np.select(
        [
            ~result["complete"],
            ~result["speed_valid"] | ~result["bz_valid"]
        ],
        [
            "INCOMPLETE",
            "CHECK_REQUIRED"
        ],
        default="VALID"
    )

    return result


def build_status(df):
    latest = df.dropna(
        subset=["time_tag"]
    ).tail(1)

    if latest.empty:
        raise ValueError("No valid timestamps.")

    row = latest.iloc[0]

    now = pd.Timestamp.now(tz="UTC")
    age_minutes = (
        now - row["time_tag"]
    ).total_seconds() / 60

    if age_minutes < 0:
        freshness = "FUTURE_TIMESTAMP"
    elif age_minutes < 10:
        freshness = "RECENT"
    elif age_minutes < 60:
        freshness = "OLDER"
    else:
        freshness = "STALE"

    total = len(df)
    complete = int(df["complete"].sum())

    quality_rate = (
        complete / total * 100 if total else 0
    )

    return {
        "system": "SolarGuard",
        "generated_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "latest_timestamp_utc": row[
            "time_tag"
        ].isoformat(),
        "solar_wind_speed_km_s": (
            None if pd.isna(row["speed"])
            else float(row["speed"])
        ),
        "imf_bz_nt": (
            None if pd.isna(row["bz_gsm"])
            else float(row["bz_gsm"])
        ),
        "data_age_minutes": round(age_minutes, 2),
        "freshness": freshness,
        "total_records": total,
        "complete_records": complete,
        "completeness_percentage": round(
            quality_rate, 2
        ),
        "source": "NOAA_SWPC"
    }


def main():
    df = load_data()
    df = evaluate_quality(df)

    status = build_status(df)

    df.to_csv(CSV_OUTPUT, index=False)

    with open(JSON_OUTPUT, "w", encoding="utf-8") as f:
        json.dump(status, f, indent=4)

    report = (
        "SOLARGUARD TELEMETRY REPORT\n"
        f"Total records: {len(df)}\n"
        f"Complete records: {df['complete'].sum()}\n"
        f"Freshness: {status['freshness']}\n"
        f"Completeness: "
        f"{status['completeness_percentage']}%\n"
        f"Latest speed: "
        f"{status['solar_wind_speed_km_s']} km/s\n"
        f"Latest IMF Bz: {status['imf_bz_nt']} nT\n"
    )

    REPORT_OUTPUT.write_text(
        report, encoding="utf-8"
    )

    print(report)
    print("DAY 62 FINISHED")


if __name__ == "__main__":
    main()
