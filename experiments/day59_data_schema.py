import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

from pathlib import Path
import json
import pandas as pd
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

DATA_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

INPUT_FILE = OUTPUT_DIR / "day29_noaa_unified_data_2.csv"
OUTPUT_FILE = OUTPUT_DIR / "day59_dashboard_schema_2.csv"
JSON_FILE = OUTPUT_DIR / "day59_dashboard_schema_2.json"


def create_schema(df):
    required = ["time_tag", "speed", "bz_gsm"]

    for col in required:
        if col not in df.columns:
            raise ValueError(f"Missing column: {col}")

    result = pd.DataFrame()

    result["timestamp_utc"] = pd.to_datetime(
        df["time_tag"], utc=True, errors="coerce"
    )

    result["solar_wind_speed_km_s"] = pd.to_numeric(
        df["speed"], errors="coerce"
    )

    result["imf_bz_nt"] = pd.to_numeric(
        df["bz_gsm"], errors="coerce"
    )

    result["source"] = "NOAA_SWPC"

    if "quality_status" in df.columns:
        result["data_quality"] = df["quality_status"]
    else:
        result["data_quality"] = "NOT_ASSESSED"

    if "data_freshness" in df.columns:
        result["data_freshness"] = df["data_freshness"]
    else:
        result["data_freshness"] = "NOT_ASSESSED"

    result["record_status"] = "VALID"

    invalid = (
        result["timestamp_utc"].isna()
        | result["solar_wind_speed_km_s"].isna()
        | result["imf_bz_nt"].isna()
    )

    result.loc[invalid, "record_status"] = "INCOMPLETE"

    return result


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input not found: {INPUT_FILE}\n"
            "Run the Day 29 NOAA pipeline first."
        )

    source_df = pd.read_csv(INPUT_FILE)

    dashboard_df = create_schema(source_df)

    dashboard_df.to_csv(OUTPUT_FILE, index=False)

    records = dashboard_df.to_dict(orient="records")

    # Convert timestamps into ISO strings for JSON.
    for record in records:
        timestamp = record["timestamp_utc"]
        if pd.notna(timestamp):
            record["timestamp_utc"] = timestamp.isoformat()
        else:
            record["timestamp_utc"] = None

    payload = {
        "system": "SolarGuard",
        "schema_version": "1.0",
        "generated_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "record_count": len(records),
        "records": records
    }

    with open(JSON_FILE, "w", encoding="utf-8") as file:
        json.dump(payload, file, indent=4, default=str)

    print("DAY 59 FINISHED")
    print("Records:", len(dashboard_df))
    print("Complete records:",
          (dashboard_df["record_status"] == "VALID").sum())
    print("CSV:", OUTPUT_FILE)
    print("JSON:", JSON_FILE)


if __name__ == "__main__":
    main()
