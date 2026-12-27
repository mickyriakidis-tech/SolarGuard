import os
import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# ==========================================
# 1. PATHS
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ==========================================
# 2. NOAA API
# ==========================================

WIND_URL = (
    "https://services.swpc.noaa.gov/json/"
    "rtsw/rtsw_wind_1m.json"
)

MAG_URL = (
    "https://services.swpc.noaa.gov/json/"
    "rtsw/rtsw_mag_1m.json"
)

# ==========================================
# 3. DOWNLOAD FUNCTION
# ==========================================

def download_data(url, name):

    print(f"Downloading {name}...")

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    data = response.json()

    if not isinstance(data, list) or not data:
        raise ValueError(f"No data received for {name}")

    return pd.DataFrame(data)


try:

    wind = download_data(WIND_URL, "Solar Wind")
    magnetic = download_data(MAG_URL, "IMF Bz")

except (requests.RequestException, ValueError) as error:

    print("NOAA API error:", error)
    raise SystemExit(1)


# ==========================================
# 4. CHECK COLUMNS
# ==========================================

if not {"time_tag", "proton_speed"}.issubset(wind.columns):
    raise ValueError("Unexpected NOAA wind data structure.")

if not {"time_tag", "bz_gsm"}.issubset(magnetic.columns):
    raise ValueError("Unexpected NOAA magnetic data structure.")


# ==========================================
# 5. CLEAN DATA
# ==========================================

wind = wind[["time_tag", "proton_speed"]].copy()
magnetic = magnetic[["time_tag", "bz_gsm"]].copy()

wind["time_tag"] = pd.to_datetime(
    wind["time_tag"], utc=True, errors="coerce"
)

magnetic["time_tag"] = pd.to_datetime(
    magnetic["time_tag"], utc=True, errors="coerce"
)

wind["proton_speed"] = pd.to_numeric(
    wind["proton_speed"], errors="coerce"
)

magnetic["bz_gsm"] = pd.to_numeric(
    magnetic["bz_gsm"], errors="coerce"
)

# ==========================================
# 6. DUPLICATE CHECK
# ==========================================

wind_duplicates = wind["time_tag"].duplicated().sum()
mag_duplicates = magnetic["time_tag"].duplicated().sum()

# Keep one record per timestamp for this analysis.
wind = wind.drop_duplicates(
    subset="time_tag"
)

magnetic = magnetic.drop_duplicates(
    subset="time_tag"
)

wind = wind.dropna(subset=["time_tag"])
magnetic = magnetic.dropna(subset=["time_tag"])

wind = wind.sort_values("time_tag")
magnetic = magnetic.sort_values("time_tag")

# ==========================================
# 7. MERGE DATA
# ==========================================

df = pd.merge_asof(
    wind,
    magnetic,
    on="time_tag",
    direction="nearest",
    tolerance=pd.Timedelta("60s")
)

original_matched_rows = len(df)

# ==========================================
# 8. MISSING VALUES
# ==========================================

df["missing_speed"] = df["proton_speed"].isna()
df["missing_bz"] = df["bz_gsm"].isna()

df["missing_any"] = (
    df["missing_speed"] | df["missing_bz"]
)

# ==========================================
# 9. VALIDATION
# ==========================================

df["speed_valid"] = (
    df["proton_speed"].between(0, 3000)
)

df["bz_valid"] = (
    df["bz_gsm"].between(-100, 100)
)

df["valid_record"] = (
    df["speed_valid"]
    & df["bz_valid"]
    & ~df["missing_any"]
)

df["quality_status"] = np.where(
    df["valid_record"],
    "VALID",
    "CHECK_REQUIRED"
)

# ==========================================
# 10. TEMPORAL GAP ANALYSIS
# ==========================================

df["time_difference_minutes"] = (
    df["time_tag"].diff().dt.total_seconds() / 60
)

df["temporal_gap"] = (
    df["time_difference_minutes"] > 2
)

# A gap above two minutes is flagged for review.
# It is not automatically proof of bad data.

# ==========================================
# 11. DATA FRESHNESS
# ==========================================

now = pd.Timestamp.now(tz="UTC")

df["age_minutes"] = (
    now - df["time_tag"]
).dt.total_seconds() / 60

df["freshness_status"] = np.select(
    [
        df["age_minutes"] < 10,
        df["age_minutes"] < 60
    ],
    [
        "RECENT",
        "OLDER"
    ],
    default="STALE"
)

# ==========================================
# 12. QUALITY SUMMARY
# ==========================================

total_rows = len(df)

valid_rows = int(
    df["valid_record"].sum()
)

if total_rows > 0:
    quality_ratio = valid_rows / total_rows
else:
    quality_ratio = 0

missing_rows = int(
    df["missing_any"].sum()
)

temporal_gaps = int(
    df["temporal_gap"].sum()
)

print("\n========== DATA QUALITY REPORT ==========")

print("Matched rows:", original_matched_rows)
print("Valid rows:", valid_rows)
print("Missing rows:", missing_rows)

print("Wind duplicate timestamps:", wind_duplicates)
print("Magnetic duplicate timestamps:", mag_duplicates)

print("Temporal gaps:", temporal_gaps)

print(
    "Quality ratio:",
    round(quality_ratio, 3)
)

if quality_ratio >= 0.95:
    overall_status = "HIGH"
elif quality_ratio >= 0.75:
    overall_status = "MEDIUM"
else:
    overall_status = "LOW"

print("Overall quality:", overall_status)

# ==========================================
# 13. SAVE CSV
# ==========================================

csv_path = os.path.join(
    OUTPUT_DIR,
    "day28_noaa_quality_results_2.csv"
)

df.to_csv(csv_path, index=False)

print("\nCSV saved:", csv_path)

# ==========================================
# 14. VISUALIZATION
# ==========================================

fig, axes = plt.subplots(
    3, 1,
    figsize=(13, 11),
    sharex=True
)

axes[0].plot(
    df["time_tag"],
    df["proton_speed"],
    label="Solar Wind Speed"
)

axes[0].set_ylabel("Speed (km/s)")
axes[0].set_title("Solar Wind Speed Quality Monitoring")
axes[0].grid(True)
axes[0].legend()

axes[1].plot(
    df["time_tag"],
    df["bz_gsm"],
    label="IMF Bz"
)

axes[1].axhline(0, linestyle="--")
axes[1].set_ylabel("Bz (nT)")
axes[1].set_title("Magnetic Field Monitoring")
axes[1].grid(True)
axes[1].legend()

axes[2].plot(
    df["time_tag"],
    df["age_minutes"],
    label="Data Age (minutes)"
)

axes[2].set_ylabel("Age (minutes)")
axes[2].set_xlabel("Time (UTC)")
axes[2].set_title("Data Freshness")
axes[2].grid(True)
axes[2].legend()

plt.tight_layout()

graph_path = os.path.join(
    OUTPUT_DIR,
    "day28_noaa_quality_results_2.png"
)

plt.savefig(graph_path, dpi=300)
plt.show()

print("\nGraph saved:", graph_path)
print("\nDAY 28 COMPLETED!")