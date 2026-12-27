import os
import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# ==========================================
# SOLARGUARD - DAY 25
# CME MAGNETIC FIELD ORIENTATION
# + FIRST NOAA API CONNECTION
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ------------------------------------------
# PART 1: SYNTHETIC CME SCENARIOS
# ------------------------------------------

print("\nSOLARGUARD - DAY 25")
print("=" * 50)

cme_data = {
    "scenario": ["A", "B", "C", "D", "E"],
    "cme_speed_km_s": [400, 600, 900, 1200, 1500],
    "bz_nT": [5, 2, 0, -8, -15],
    "distance_km": [
        100_000_000,
        100_000_000,
        100_000_000,
        100_000_000,
        100_000_000
    ]
}

df = pd.DataFrame(cme_data)

# Classify magnetic orientation.
def classify_bz(bz):
    if bz > 1:
        return "NORTHWARD"
    elif bz < -1:
        return "SOUTHWARD"
    return "NEAR_ZERO"


df["magnetic_orientation"] = df["bz_nT"].apply(classify_bz)

# Educational coupling indicator.
# This is NOT a physical storm probability.
df["coupling_indicator"] = (
    np.maximum(0, -df["bz_nT"]) *
    np.minimum(df["cme_speed_km_s"] / 800, 1)
)

# Simplified constant-speed travel time.
# This is NOT a drag-based CME propagation model.
df["travel_time_hours"] = (
    df["distance_km"] / df["cme_speed_km_s"] / 3600
)

df["data_type"] = "SYNTHETIC_EDUCATIONAL"

print("\nSYNTHETIC CME SCENARIOS")
print(df.to_string(index=False))

synthetic_path = os.path.join(
    OUTPUT_DIR,
    "day25_cme_orientation_2.csv"
)

df.to_csv(synthetic_path, index=False)

# ------------------------------------------
# PART 2: NOAA API CONNECTION
# ------------------------------------------

MAG_URL = (
    "https://services.swpc.noaa.gov/"
    "json/rtsw/rtsw_mag_1m.json"
)

WIND_URL = (
    "https://services.swpc.noaa.gov/"
    "json/rtsw/rtsw_wind_1m.json"
)


def download_noaa_data(url):
    response = requests.get(url, timeout=20)
    response.raise_for_status()

    data = response.json()

    if not isinstance(data, list):
        raise ValueError("Unexpected NOAA JSON format.")

    return pd.DataFrame(data)


try:
    print("\nConnecting to NOAA SWPC...")

    mag_df = download_noaa_data(MAG_URL)
    wind_df = download_noaa_data(WIND_URL)

    required_mag = ["time_tag", "bz_gsm"]
    required_wind = ["time_tag", "proton_speed"]

    for column in required_mag:
        if column not in mag_df.columns:
            raise ValueError(
                f"Missing magnetic field column: {column}"
            )

    for column in required_wind:
        if column not in wind_df.columns:
            raise ValueError(
                f"Missing solar wind column: {column}"
            )

    # Keep only the required fields.
    mag_df = mag_df[
        ["time_tag", "bz_gsm"]
        + (["source"] if "source" in mag_df.columns else [])
        + (["active"] if "active" in mag_df.columns else [])
    ].copy()

    wind_df = wind_df[
        ["time_tag", "proton_speed"]
        + (["source"] if "source" in wind_df.columns else [])
        + (["active"] if "active" in wind_df.columns else [])
    ].copy()

    # Convert measurements to numeric values.
    mag_df["bz_gsm"] = pd.to_numeric(
        mag_df["bz_gsm"], errors="coerce"
    )

    wind_df["proton_speed"] = pd.to_numeric(
        wind_df["proton_speed"], errors="coerce"
    )

    # Convert timestamps to UTC.
    mag_df["time_tag"] = pd.to_datetime(
        mag_df["time_tag"], errors="coerce", utc=True
    )

    wind_df["time_tag"] = pd.to_datetime(
        wind_df["time_tag"], errors="coerce", utc=True
    )

    # Merge measurements by timestamp.
    noaa_df = pd.merge(
        mag_df,
        wind_df,
        on="time_tag",
        how="inner",
        suffixes=("_mag", "_wind")
    )

    noaa_df = noaa_df.dropna(
        subset=["time_tag", "bz_gsm", "proton_speed"]
    )

    if noaa_df.empty:
        raise ValueError(
            "No matching valid NOAA measurements found."
        )

    noaa_df = noaa_df.sort_values("time_tag")

    # This is measured upstream IMF Bz,
    # NOT a direct measurement of CME orientation.
    noaa_df["bz_orientation"] = noaa_df[
        "bz_gsm"
    ].apply(classify_bz)

    noaa_df["data_type"] = "REAL_NOAA_SWPC"

    noaa_path = os.path.join(
        OUTPUT_DIR,
        "day25_noaa_solar_wind_2.csv"
    )

    noaa_df.to_csv(noaa_path, index=False)

    print("\nNOAA CONNECTION SUCCESSFUL")
    print("Valid merged records:", len(noaa_df))
    print("\nLatest NOAA measurements:")
    print(noaa_df.tail(5).to_string(index=False))

    print("\nSaved:", noaa_path)

except (
    requests.RequestException,
    ValueError,
    KeyError
) as error:

    print("\nNOAA DATA CONNECTION FAILED")
    print("Reason:", error)
    print(
        "Synthetic CME analysis is still available."
    )

# ------------------------------------------
# PART 3: VISUALIZATION
# ------------------------------------------

plt.figure(figsize=(10, 6))

plt.bar(
    df["scenario"],
    df["coupling_indicator"]
)

plt.xlabel("Synthetic CME Scenario")
plt.ylabel("Educational Coupling Indicator")
plt.title("SolarGuard - CME Bz Scenario Comparison")
plt.grid(axis="y", alpha=0.3)

plt.tight_layout()

graph_path = os.path.join(
    OUTPUT_DIR,
    "day25_cme_orientation_2.png"
)

plt.savefig(graph_path, dpi=300)
plt.show()

# ------------------------------------------
# PART 4: SUMMARY
# ------------------------------------------

print("\nDAY 25 COMPLETED")
print("=" * 50)
print("Synthetic CSV:", synthetic_path)
print("Graph:", graph_path)
print("NOAA data file is created if API succeeds.")