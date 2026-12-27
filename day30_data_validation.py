from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import matplotlib.pyplot as plt

# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent

INPUT = ROOT / "outputs" / "day29_noaa_unified_data_2.csv"
OUTPUT = ROOT / "outputs"

OUTPUT.mkdir(exist_ok=True)

if not INPUT.exists():
    raise FileNotFoundError(
        f"Input file not found: {INPUT}"
    )

# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

df = pd.read_csv(INPUT)

required_columns = [
    "time_tag",
    "speed",
    "bz_gsm"
]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing columns: {missing_columns}"
    )

print("Loaded records:", len(df))

# --------------------------------------------------
# 3. NUMERIC CONVERSION
# --------------------------------------------------

df["speed"] = pd.to_numeric(
    df["speed"],
    errors="coerce"
)

df["bz_gsm"] = pd.to_numeric(
    df["bz_gsm"],
    errors="coerce"
)

# --------------------------------------------------
# 4. TIMESTAMP VALIDATION
# --------------------------------------------------

df["timestamp_utc"] = pd.to_datetime(
    df["time_tag"],
    utc=True,
    errors="coerce"
)

df["valid_timestamp"] = (
    df["timestamp_utc"].notna()
)

# --------------------------------------------------
# 5. PHYSICAL RANGE CHECKS
# --------------------------------------------------

df["valid_speed"] = (
    df["speed"].between(0, 3000)
)

df["valid_bz"] = (
    df["bz_gsm"].between(-100, 100)
)

# These are prototype screening ranges,
# not official NOAA quality limits.

# --------------------------------------------------
# 6. COMPLETENESS
# --------------------------------------------------

df["complete_record"] = (
    df["timestamp_utc"].notna()
    & df["speed"].notna()
    & df["bz_gsm"].notna()
)

df["valid_record"] = (
    df["complete_record"]
    & df["valid_speed"]
    & df["valid_bz"]
)

# --------------------------------------------------
# 7. DUPLICATE TIMESTAMPS
# --------------------------------------------------

df["duplicate_timestamp"] = (
    df["timestamp_utc"].duplicated(keep=False)
)

# --------------------------------------------------
# 8. FRESHNESS MONITORING
# --------------------------------------------------

now = pd.Timestamp.now(tz="UTC")

df["age_minutes"] = (
    now - df["timestamp_utc"]
).dt.total_seconds() / 60

df["freshness_status"] = "UNKNOWN"

df.loc[
    df["age_minutes"].between(0, 60),
    "freshness_status"
] = "RECENT"

df.loc[
    df["age_minutes"] > 60,
    "freshness_status"
] = "OLDER"

df.loc[
    df["age_minutes"] < 0,
    "freshness_status"
] = "FUTURE_TIMESTAMP"

# --------------------------------------------------
# 9. VALIDATION STATUS
# --------------------------------------------------

df["validation_status"] = "INVALID"

df.loc[
    df["valid_record"],
    "validation_status"
] = "VALID"

df.loc[
    df["duplicate_timestamp"],
    "validation_status"
] = "CHECK_DUPLICATE"

df.loc[
    ~df["valid_timestamp"],
    "validation_status"
] = "INVALID_TIMESTAMP"

# --------------------------------------------------
# 10. SUMMARY
# --------------------------------------------------

total_records = len(df)

valid_records = int(
    df["valid_record"].sum()
)

invalid_records = (
    total_records - valid_records
)

validity_rate = (
    valid_records / total_records * 100
    if total_records > 0 else 0
)

summary = {
    "generated_at_utc": datetime.now(
        timezone.utc
    ).isoformat(),

    "total_records": total_records,

    "valid_records": valid_records,

    "invalid_records": invalid_records,

    "validity_rate_percent": round(
        validity_rate, 2
    ),

    "duplicate_timestamp_rows": int(
        df["duplicate_timestamp"].sum()
    ),

    "future_timestamp_rows": int(
        (
            df["freshness_status"]
            == "FUTURE_TIMESTAMP"
        ).sum()
    ),

    "recent_records": int(
        (
            df["freshness_status"]
            == "RECENT"
        ).sum()
    ),

    "older_records": int(
        (
            df["freshness_status"]
            == "OLDER"
        ).sum()
    )
}

# --------------------------------------------------
# 11. EXPORT CSV FILES
# --------------------------------------------------

results_path = (
    OUTPUT / "day30_validation_results_2.csv"
)

summary_path = (
    OUTPUT / "day30_validation_summary_2.csv"
)

plot_path = (
    OUTPUT / "day30_validation_plot_2.png"
)

df.to_csv(
    results_path,
    index=False
)

pd.DataFrame(
    [summary]
).to_csv(
    summary_path,
    index=False
)

# --------------------------------------------------
# 12. VISUALIZATION
# --------------------------------------------------

plt.figure(figsize=(9, 5))

plt.bar(
    ["Valid", "Invalid"],
    [valid_records, invalid_records]
)

plt.title(
    "SolarGuard - NOAA Data Validation"
)

plt.ylabel("Number of Records")

plt.grid(
    axis="y",
    alpha=0.3
)

plt.tight_layout()

plt.savefig(
    plot_path,
    dpi=150
)

plt.close()

# --------------------------------------------------
# 13. FINAL REPORT
# --------------------------------------------------

print("\n========== DAY 30 REPORT ==========")

for key, value in summary.items():
    print(f"{key}: {value}")

print("\nGenerated files:")
print(results_path)
print(summary_path)
print(plot_path)

print("\nDAY 30 COMPLETED")