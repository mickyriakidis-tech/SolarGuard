import os
import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# ==========================================
# SOLARGUARD - DAY 26
# NOAA SOLAR WIND API INTEGRATION
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")

os.makedirs(OUTPUT_DIR, exist_ok=True)

API_URL = (
    "https://services.swpc.noaa.gov/"
    "json/rtsw/rtsw_wind_1m.json"
)

CSV_PATH = os.path.join(
    OUTPUT_DIR,
    "day26_noaa_solar_wind_2.csv"
)

GRAPH_PATH = os.path.join(
    OUTPUT_DIR,
    "day26_noaa_solar_wind_2.png"
)

print("=" * 55)
print("SOLARGUARD - DAY 26")
print("NOAA SOLAR WIND DATA INTEGRATION")
print("=" * 55)


# ==========================================
# PART 1: DOWNLOAD DATA
# ==========================================

def download_noaa_data():

    print("\nConnecting to NOAA SWPC...")

    response = requests.get(
        API_URL,
        timeout=30,
        headers={"User-Agent": "SolarGuard-Educational-Research"}
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, list):
        raise ValueError("Unexpected JSON structure.")

    if len(data) == 0:
        raise ValueError("NOAA returned an empty dataset.")

    return pd.DataFrame(data)


try:

    df = download_noaa_data()

    print("NOAA connection successful.")
    print("Downloaded records:", len(df))

except requests.RequestException as error:

    print("\nNETWORK ERROR:")
    print(error)
    raise SystemExit(
        "Could not download NOAA data. Check your connection."
    )

except (ValueError, TypeError) as error:

    print("\nDATA FORMAT ERROR:")
    print(error)
    raise SystemExit(
        "NOAA data could not be processed."
    )


# ==========================================
# PART 2: INSPECT DATA
# ==========================================

print("\nAvailable columns:")
print(df.columns.tolist())

required_columns = [
    "time_tag",
    "proton_speed"
]

for column in required_columns:

    if column not in df.columns:

        raise ValueError(
            f"Required NOAA column not found: {column}"
        )


# Keep a copy of the original downloaded data.
raw_df = df.copy()

# ==========================================
# PART 3: DATA PROCESSING
# ==========================================

df["time_tag"] = pd.to_datetime(
    df["time_tag"],
    errors="coerce",
    utc=True
)

df["proton_speed"] = pd.to_numeric(
    df["proton_speed"],
    errors="coerce"
)

original_rows = len(df)

# Remove rows with missing essential measurements.
df = df.dropna(
    subset=["time_tag", "proton_speed"]
).copy()

# Check physically plausible values.
# This is a broad validation range, not a NOAA warning threshold.
df["valid_speed"] = (
    (df["proton_speed"] >= 0) &
    (df["proton_speed"] <= 3000)
)

df["quality_status"] = np.where(
    df["valid_speed"],
    "VALID",
    "CHECK_REQUIRED"
)

# Keep all measurements for transparency.
# Do not silently delete unusual values.
df = df.sort_values("time_tag")

# Identify duplicate timestamps.
df["duplicate_timestamp"] = df.duplicated(
    subset=["time_tag"],
    keep=False
)

# Label data origin.
df["data_type"] = "REAL_NOAA_SWPC"

# Calculate data quality information.
valid_count = int(df["valid_speed"].sum())
invalid_count = int((~df["valid_speed"]).sum())

if original_rows > 0:
    processing_ratio = len(df) / original_rows
else:
    processing_ratio = 0

print("\nDATA QUALITY SUMMARY")
print("-" * 40)

print("Original records:", original_rows)
print("Processed records:", len(df))
print("Valid speed records:", valid_count)
print("Records requiring checks:", invalid_count)
print("Processing ratio:", round(processing_ratio, 4))
print(
    "Duplicate timestamps:",
    int(df["duplicate_timestamp"].sum())
)


# ==========================================
# PART 4: STATISTICAL ANALYSIS
# ==========================================

valid_df = df[df["valid_speed"]].copy()

if valid_df.empty:

    raise ValueError(
        "No valid solar wind speed measurements available."
    )

mean_speed = valid_df["proton_speed"].mean()
median_speed = valid_df["proton_speed"].median()
maximum_speed = valid_df["proton_speed"].max()
minimum_speed = valid_df["proton_speed"].min()
std_speed = valid_df["proton_speed"].std()

print("\nSOLAR WIND STATISTICS")
print("-" * 40)

print(f"Mean speed: {mean_speed:.2f} km/s")
print(f"Median speed: {median_speed:.2f} km/s")
print(f"Maximum speed: {maximum_speed:.2f} km/s")
print(f"Minimum speed: {minimum_speed:.2f} km/s")
print(f"Standard deviation: {std_speed:.2f} km/s")


# ==========================================
# PART 5: DATA FRESHNESS
# ==========================================

latest_timestamp = valid_df["time_tag"].max()

current_time = pd.Timestamp.now(tz="UTC")

data_age_minutes = (
    current_time - latest_timestamp
).total_seconds() / 60

print("\nDATA FRESHNESS")
print("-" * 40)

print("Latest timestamp:", latest_timestamp)
print(
    f"Data age: {data_age_minutes:.2f} minutes"
)

if data_age_minutes < 10:
    freshness_status = "RECENT"
elif data_age_minutes < 60:
    freshness_status = "OLDER"
else:
    freshness_status = "STALE"

print("Freshness status:", freshness_status)


# ==========================================
# PART 6: SAVE PROCESSED DATA
# ==========================================

df.to_csv(
    CSV_PATH,
    index=False
)

print("\nCSV SAVED:")
print(CSV_PATH)


# ==========================================
# PART 7: VISUALIZATION
# ==========================================

plot_df = valid_df.tail(300)

plt.figure(figsize=(12, 6))

plt.plot(
    plot_df["time_tag"],
    plot_df["proton_speed"],
    linewidth=1.5,
    label="NOAA Solar Wind Speed"
)

plt.axhline(
    mean_speed,
    linestyle="--",
    label="Mean Speed"
)

plt.xlabel("Time (UTC)")
plt.ylabel("Proton Speed (km/s)")

plt.title(
    "SolarGuard - Real NOAA Solar Wind Measurements"
)

plt.xticks(rotation=30)
plt.legend()
plt.grid(alpha=0.3)

plt.tight_layout()

plt.savefig(
    GRAPH_PATH,
    dpi=300
)

plt.show()

print("\nGRAPH SAVED:")
print(GRAPH_PATH)


# ==========================================
# PART 8: FINAL SUMMARY
# ==========================================

print("\n" + "=" * 55)
print("DAY 26 COMPLETED")
print("=" * 55)

print("Data source: NOAA SWPC")
print("Data type: REAL OBSERVATIONS")
print("Variable: Proton speed")
print("Unit: km/s")
print("CSV:", CSV_PATH)
print("Graph:", GRAPH_PATH)

print("\nIMPORTANT:")
print(
    "Solar wind speed is not a direct measurement "
    "of spacecraft damage or storm probability."
)

print(
    "The validation range and freshness labels "
    "are educational processing rules."
)