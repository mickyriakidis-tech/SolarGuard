from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import matplotlib.pyplot as plt
import requests

# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent

OUTPUT = ROOT / "outputs"
OUTPUT.mkdir(exist_ok=True)

CSV_PATH = OUTPUT / "day29_noaa_unified_data_2.csv"
PLOT_PATH = OUTPUT / "day29_noaa_unified_data_2.png"
REPORT_PATH = OUTPUT / "day29_pipeline_report_2.txt"

# --------------------------------------------------
# 2. NEW NOAA ENDPOINTS
# --------------------------------------------------

WIND_URL = (
    "https://services.swpc.noaa.gov/"
    "json/rtsw/rtsw_wind_1m.json"
)

MAG_URL = (
    "https://services.swpc.noaa.gov/"
    "json/rtsw/rtsw_mag_1m.json"
)

# --------------------------------------------------
# 3. DOWNLOAD FUNCTION
# --------------------------------------------------

def download_noaa_data(url):

    response = requests.get(
        url,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, list) or not data:
        raise ValueError(
            f"Unexpected NOAA response: {url}"
        )

    df = pd.DataFrame(data)

    if df.empty:
        raise ValueError(
            f"No records returned: {url}"
        )

    return df


# --------------------------------------------------
# 4. ACTIVE RECORD SELECTION
# --------------------------------------------------

def select_active_records(df):

    if "active" not in df.columns:
        raise ValueError(
            "NOAA response does not contain active field."
        )

    active_values = (
        df["active"]
        .astype(str)
        .str.lower()
    )

    active_df = df[
        active_values == "true"
    ].copy()

    if active_df.empty:
        raise ValueError(
            "No active NOAA records were returned."
        )

    return active_df


# --------------------------------------------------
# 5. DOWNLOAD WIND DATA
# --------------------------------------------------

print("Downloading NOAA Solar Wind...")

wind = download_noaa_data(WIND_URL)

required_wind = [
    "time_tag",
    "proton_speed"
]

for column in required_wind:
    if column not in wind.columns:
        raise ValueError(
            f"Missing wind field: {column}"
        )

wind = select_active_records(wind)

wind["speed"] = pd.to_numeric(
    wind["proton_speed"],
    errors="coerce"
)

wind["time_tag"] = pd.to_datetime(
    wind["time_tag"],
    utc=True,
    errors="coerce"
)

if "source" in wind.columns:
    wind["wind_source"] = wind["source"]

wind = wind[
    ["time_tag", "speed"] +
    (["wind_source"] if "wind_source" in wind.columns else [])
].dropna(subset=["time_tag"])

# --------------------------------------------------
# 6. DOWNLOAD MAGNETIC FIELD DATA
# --------------------------------------------------

print("Downloading NOAA Magnetic Field...")

mag = download_noaa_data(MAG_URL)

required_mag = [
    "time_tag",
    "bz_gsm"
]

for column in required_mag:
    if column not in mag.columns:
        raise ValueError(
            f"Missing magnetic field: {column}"
        )

mag = select_active_records(mag)

mag["bz_gsm"] = pd.to_numeric(
    mag["bz_gsm"],
    errors="coerce"
)

mag["time_tag"] = pd.to_datetime(
    mag["time_tag"],
    utc=True,
    errors="coerce"
)

if "source" in mag.columns:
    mag["mag_source"] = mag["source"]

mag = mag[
    ["time_tag", "bz_gsm"] +
    (["mag_source"] if "mag_source" in mag.columns else [])
].dropna(subset=["time_tag"])

# --------------------------------------------------
# 7. SORT DATA
# --------------------------------------------------

wind = wind.sort_values("time_tag")

mag = mag.sort_values("time_tag")

# --------------------------------------------------
# 8. MERGE DATASETS
# --------------------------------------------------

combined = pd.merge_asof(
    wind,
    mag,
    on="time_tag",
    direction="nearest",
    tolerance=pd.Timedelta("60s")
)

# --------------------------------------------------
# 9. VALIDATION
# --------------------------------------------------

combined["valid_speed"] = (
    combined["speed"].between(0, 3000)
)

combined["valid_bz"] = (
    combined["bz_gsm"].between(-100, 100)
)

combined["complete_record"] = (
    combined["speed"].notna()
    & combined["bz_gsm"].notna()
)

combined["record_status"] = "INVALID"

combined.loc[
    combined["complete_record"]
    & combined["valid_speed"]
    & combined["valid_bz"],
    "record_status"
] = "VALID"

# --------------------------------------------------
# 10. DATA FRESHNESS
# --------------------------------------------------

now = pd.Timestamp.now(tz="UTC")

combined["age_minutes"] = (
    now - combined["time_tag"]
).dt.total_seconds() / 60

combined["data_freshness"] = "UNKNOWN"

combined.loc[
    combined["age_minutes"].between(0, 60),
    "data_freshness"
] = "RECENT"

combined.loc[
    combined["age_minutes"] > 60,
    "data_freshness"
] = "OLDER"

combined.loc[
    combined["age_minutes"] < 0,
    "data_freshness"
] = "FUTURE_TIMESTAMP"

# --------------------------------------------------
# 11. EXPORT CSV
# --------------------------------------------------

combined.to_csv(
    CSV_PATH,
    index=False
)

# --------------------------------------------------
# 12. VISUALIZATION
# --------------------------------------------------

valid_data = combined[
    combined["record_status"] == "VALID"
]

if not valid_data.empty:

    fig, ax1 = plt.subplots(
        figsize=(12, 6)
    )

    ax1.plot(
        valid_data["time_tag"],
        valid_data["speed"],
        label="Solar Wind Speed",
        color="blue"
    )

    ax1.set_xlabel("Time UTC")
    ax1.set_ylabel("Speed (km/s)")
    ax1.grid(alpha=0.3)

    ax2 = ax1.twinx()

    ax2.plot(
        valid_data["time_tag"],
        valid_data["bz_gsm"],
        label="IMF Bz",
        color="red"
    )

    ax2.set_ylabel("IMF Bz (nT)")

    plt.title(
        "SolarGuard - NOAA Unified Space Weather Data"
    )

    fig.tight_layout()

    plt.savefig(
        PLOT_PATH,
        dpi=150
    )

    plt.close()

else:
    print(
        "WARNING: No valid merged records for plotting."
    )

# --------------------------------------------------
# 13. REPORT
# --------------------------------------------------

total = len(combined)

valid_count = int(
    (combined["record_status"] == "VALID").sum()
)

invalid_count = total - valid_count

validity_rate = (
    valid_count / total * 100
    if total > 0 else 0
)

report = f"""
SOLARGUARD - DAY 29 PIPELINE REPORT

Generated UTC:
{datetime.now(timezone.utc).isoformat()}

Total records: {total}
Valid records: {valid_count}
Invalid records: {invalid_count}

Validity rate: {validity_rate:.2f}%

Solar Wind source:
{WIND_URL}

Magnetic field source:
{MAG_URL}

Merge tolerance:
60 seconds

Active NOAA records selected: YES

Validation ranges are prototype screening
criteria, not official NOAA standards.

The pipeline does not produce a CME forecast.
"""

with open(
    REPORT_PATH,
    "w",
    encoding="utf-8"
) as file:
    file.write(report)

# --------------------------------------------------
# 14. FINAL OUTPUT
# --------------------------------------------------

print("\n========== DAY 29 REPORT ==========")

print(report)

print("CSV:", CSV_PATH)
print("Plot:", PLOT_PATH)
print("Report:", REPORT_PATH)

print("\nDAY 29 COMPLETED")