import os
import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# ==========================================
# 1. PROJECT PATHS
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ==========================================
# 2. NOAA API URLS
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
# 3. DOWNLOAD NOAA DATA
# ==========================================

def download_noaa_data(url, dataset_name):

    print(f"\nDownloading {dataset_name}...")

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    data = response.json()

    if not isinstance(data, list) or len(data) == 0:
        raise ValueError(
            f"{dataset_name}: NOAA returned no usable records."
        )

    df = pd.DataFrame(data)

    print(f"{dataset_name}: {len(df)} records downloaded.")

    return df


try:

    wind_df = download_noaa_data(
        WIND_URL,
        "Solar Wind"
    )

    mag_df = download_noaa_data(
        MAG_URL,
        "Magnetic Field"
    )

except (requests.RequestException, ValueError) as error:

    print("\nNOAA download failed.")
    print("Error:", error)
    raise SystemExit(1)


# ==========================================
# 4. CHECK REQUIRED COLUMNS
# ==========================================

wind_required = ["time_tag", "proton_speed"]
mag_required = ["time_tag", "bz_gsm"]

for column in wind_required:

    if column not in wind_df.columns:
        raise ValueError(
            f"Missing wind column: {column}"
        )

for column in mag_required:

    if column not in mag_df.columns:
        raise ValueError(
            f"Missing magnetic field column: {column}"
        )


# ==========================================
# 5. SELECT AND CLEAN DATA
# ==========================================

wind_df = wind_df[
    ["time_tag", "proton_speed"]
].copy()

mag_df = mag_df[
    ["time_tag", "bz_gsm"]
].copy()

wind_df["time_tag"] = pd.to_datetime(
    wind_df["time_tag"],
    utc=True,
    errors="coerce"
)

mag_df["time_tag"] = pd.to_datetime(
    mag_df["time_tag"],
    utc=True,
    errors="coerce"
)

wind_df["proton_speed"] = pd.to_numeric(
    wind_df["proton_speed"],
    errors="coerce"
)

mag_df["bz_gsm"] = pd.to_numeric(
    mag_df["bz_gsm"],
    errors="coerce"
)

wind_df = wind_df.dropna(
    subset=["time_tag"]
)

mag_df = mag_df.dropna(
    subset=["time_tag"]
)

wind_df = wind_df.sort_values("time_tag")
mag_df = mag_df.sort_values("time_tag")

# ==========================================
# 6. MERGE THE TWO NOAA DATASETS
# ==========================================

df = pd.merge_asof(
    wind_df,
    mag_df,
    on="time_tag",
    direction="nearest",
    tolerance=pd.Timedelta("60s")
)

df = df.dropna(
    subset=["proton_speed", "bz_gsm"]
).copy()

if df.empty:
    raise ValueError(
        "No matching wind and magnetic field records."
    )

# ==========================================
# 7. DATA QUALITY VALIDATION
# ==========================================

df["speed_valid"] = (
    df["proton_speed"].between(0, 3000)
)

df["bz_valid"] = (
    df["bz_gsm"].between(-100, 100)
)

df["quality_status"] = np.where(
    df["speed_valid"] & df["bz_valid"],
    "VALID",
    "CHECK_REQUIRED"
)

df["data_source"] = "REAL_NOAA_SWPC"

df["bz_orientation"] = np.select(
    [
        df["bz_gsm"] < -1,
        df["bz_gsm"] > 1
    ],
    [
        "SOUTHWARD",
        "NORTHWARD"
    ],
    default="NEAR_ZERO"
)

# ==========================================
# 8. EDUCATIONAL ENVIRONMENTAL INDICATOR
# ==========================================

df["speed_component"] = (
    df["proton_speed"] / 800
).clip(0, 1) * 100

df["southward_component"] = (
    (-df["bz_gsm"]) / 20
).clip(0, 1) * 100

df["environmental_indicator"] = (
    0.5 * df["speed_component"]
    + 0.5 * df["southward_component"]
)

df["indicator_category"] = np.select(
    [
        df["environmental_indicator"] < 30,
        df["environmental_indicator"] < 60
    ],
    [
        "LOW",
        "MEDIUM"
    ],
    default="HIGH"
)

# This is an educational indicator,
# not an official NOAA risk score.

# ==========================================
# 9. DATA QUALITY SUMMARY
# ==========================================

valid_count = (
    df["quality_status"] == "VALID"
).sum()

total_count = len(df)

quality_ratio = valid_count / total_count

print("\n========== NOAA DATA SUMMARY ==========")

print("Total matched records:", total_count)
print("Valid records:", valid_count)
print("Quality ratio:", round(quality_ratio, 3))

print(
    "Average solar wind speed:",
    round(df["proton_speed"].mean(), 2),
    "km/s"
)

print(
    "Average IMF Bz:",
    round(df["bz_gsm"].mean(), 2),
    "nT"
)

print("\nLatest measurements:")
print(df.tail(5).to_string(index=False))

# ==========================================
# 10. SAVE CSV
# ==========================================

csv_path = os.path.join(
    OUTPUT_DIR,
    "day27_noaa_combined_data_2.csv"
)

df.to_csv(
    csv_path,
    index=False
)

print("\nCSV saved:", csv_path)

# ==========================================
# 11. CREATE GRAPH
# ==========================================

fig, axes = plt.subplots(
    2,
    1,
    figsize=(12, 9),
    sharex=True
)

axes[0].plot(
    df["time_tag"],
    df["proton_speed"],
    label="Solar Wind Speed"
)

axes[0].set_title(
    "NOAA Solar Wind Speed"
)

axes[0].set_ylabel(
    "Speed (km/s)"
)

axes[0].grid(True)
axes[0].legend()

axes[1].plot(
    df["time_tag"],
    df["bz_gsm"],
    label="IMF Bz"
)

axes[1].axhline(
    y=0,
    linestyle="--",
    label="Bz = 0"
)

axes[1].set_title(
    "NOAA Interplanetary Magnetic Field Bz"
)

axes[1].set_ylabel(
    "Bz (nT)"
)

axes[1].set_xlabel(
    "Time (UTC)"
)

axes[1].grid(True)
axes[1].legend()

plt.tight_layout()

graph_path = os.path.join(
    OUTPUT_DIR,
    "day27_noaa_combined_data_2.png"
)

plt.savefig(
    graph_path,
    dpi=300
)

plt.show()

print("\nGraph saved:", graph_path)

print("\nDAY 27 COMPLETED!")