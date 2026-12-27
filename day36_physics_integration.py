import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# DAY 36 - PHYSICS INTEGRATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

PARAMETERS_FILE = OUTPUT_DIR / "day31_dbm_parameters_2.json"
DBM_FILE = OUTPUT_DIR / "day32_dbm_simulation_2.csv"
NOAA_FILE = OUTPUT_DIR / "day29_noaa_unified_data_2.csv"

SOLAR_RADIUS_KM = 695700.0


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def find_column(dataframe, candidates, description):
    for candidate in candidates:
        if candidate in dataframe.columns:
            return candidate

    raise ValueError(
        f"Could not identify the {description} column. "
        f"Available columns: {dataframe.columns.tolist()}"
    )


def load_parameters(file_path):
    if not file_path.exists():
        raise FileNotFoundError(
            f"Parameters file not found: {file_path}"
        )

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    parameters = data.get("parameters", data)

    required_parameters = [
        "initial_cme_speed_km_s",
        "solar_wind_speed_km_s",
        "drag_parameter_per_km",
        "initial_distance_solar_radii"
    ]

    missing = [
        name for name in required_parameters
        if name not in parameters
    ]

    if missing:
        raise ValueError(
            f"Missing parameters in JSON file: {missing}"
        )

    return data, parameters


def load_dbm_data(file_path):
    if not file_path.exists():
        raise FileNotFoundError(
            f"DBM simulation file not found: {file_path}"
        )

    dbm = pd.read_csv(file_path)

    time_column = find_column(
        dbm,
        ["time_hours", "time_h", "simulation_time_hours", "time"],
        "simulation time"
    )

    velocity_column = find_column(
        dbm,
        [
            "velocity_km_s",
            "cme_speed_km_s",
            "speed_km_s",
            "velocity",
            "speed"
        ],
        "CME velocity"
    )

    # Standardize time and velocity columns.
    dbm["time_hours"] = pd.to_numeric(
        dbm[time_column],
        errors="coerce"
    )

    dbm["velocity_km_s"] = pd.to_numeric(
        dbm[velocity_column],
        errors="coerce"
    )

    # Identify distance and convert solar radii to kilometers.
    if "distance_km" in dbm.columns:
        dbm["distance_km"] = pd.to_numeric(
            dbm["distance_km"],
            errors="coerce"
        )

    elif "distance_solar_radii" in dbm.columns:
        dbm["distance_solar_radii"] = pd.to_numeric(
            dbm["distance_solar_radii"],
            errors="coerce"
        )

        dbm["distance_km"] = (
            dbm["distance_solar_radii"] * SOLAR_RADIUS_KM
        )

    elif "cme_distance_km" in dbm.columns:
        dbm["distance_km"] = pd.to_numeric(
            dbm["cme_distance_km"],
            errors="coerce"
        )

    elif "distance" in dbm.columns:
        raise ValueError(
            "The column 'distance' has no explicit unit. "
            "Please inspect the Day 32 output before conversion."
        )

    else:
        raise ValueError(
            "Could not identify a supported CME distance column. "
            f"Available columns: {dbm.columns.tolist()}"
        )

    dbm = dbm[
        [
            "time_hours",
            "velocity_km_s",
            "distance_km"
        ]
    ].copy()

    dbm = dbm.replace([np.inf, -np.inf], np.nan)
    dbm = dbm.dropna()

    dbm = dbm.sort_values("time_hours")
    dbm = dbm.drop_duplicates(
        subset="time_hours",
        keep="first"
    )

    if dbm.empty:
        raise ValueError(
            "No valid DBM records remain after data cleaning."
        )

    if (dbm["time_hours"] < 0).any():
        raise ValueError(
            "DBM simulation contains negative time values."
        )

    if (dbm["distance_km"] <= 0).any():
        raise ValueError(
            "DBM simulation contains non-positive distances."
        )

    return dbm.reset_index(drop=True)


def load_noaa_data(file_path):
    if not file_path.exists():
        raise FileNotFoundError(
            f"NOAA data file not found: {file_path}"
        )

    noaa = pd.read_csv(file_path)

    time_column = find_column(
        noaa,
        ["time_tag", "timestamp", "time"],
        "NOAA timestamp"
    )

    speed_column = find_column(
        noaa,
        ["speed", "proton_speed", "speed_km_s"],
        "solar wind speed"
    )

    bz_column = find_column(
        noaa,
        ["bz_gsm", "bz", "Bz"],
        "IMF Bz"
    )

    noaa["timestamp"] = pd.to_datetime(
        noaa[time_column],
        errors="coerce",
        utc=True
    )

    noaa["solar_wind_speed_km_s"] = pd.to_numeric(
        noaa[speed_column],
        errors="coerce"
    )

    noaa["bz_gsm_nt"] = pd.to_numeric(
        noaa[bz_column],
        errors="coerce"
    )

    noaa = noaa[
        [
            "timestamp",
            "solar_wind_speed_km_s",
            "bz_gsm_nt"
        ]
    ].copy()

    noaa = noaa.replace([np.inf, -np.inf], np.nan)
    noaa = noaa.dropna()

    noaa = noaa.sort_values("timestamp")
    noaa = noaa.drop_duplicates(
        subset="timestamp",
        keep="last"
    )

    if noaa.empty:
        raise ValueError(
            "No valid NOAA records remain after data cleaning."
        )

    return noaa.reset_index(drop=True)


# ============================================================
# LOAD INPUT DATA
# ============================================================

print("Starting Day 36 Physics Integration...")

model_data, parameters = load_parameters(PARAMETERS_FILE)

dbm = load_dbm_data(DBM_FILE)
noaa = load_noaa_data(NOAA_FILE)

print(f"DBM records loaded: {len(dbm)}")
print(f"NOAA records loaded: {len(noaa)}")

print("DBM columns after standardization:")
print(dbm.columns.tolist())


# ============================================================
# MODEL PARAMETER SUMMARY
# ============================================================

initial_cme_speed = float(
    parameters["initial_cme_speed_km_s"]
)

solar_wind_speed = float(
    parameters["solar_wind_speed_km_s"]
)

drag_parameter = float(
    parameters["drag_parameter_per_km"]
)

initial_distance_solar_radii = float(
    parameters["initial_distance_solar_radii"]
)

initial_distance_km = (
    initial_distance_solar_radii * SOLAR_RADIUS_KM
)


# ============================================================
# NOAA DATA SUMMARY
# ============================================================

noaa_summary = pd.DataFrame(
    [
        {
            "metric": "record_count",
            "value": len(noaa)
        },
        {
            "metric": "mean_solar_wind_speed_km_s",
            "value": noaa[
                "solar_wind_speed_km_s"
            ].mean()
        },
        {
            "metric": "median_solar_wind_speed_km_s",
            "value": noaa[
                "solar_wind_speed_km_s"
            ].median()
        },
        {
            "metric": "minimum_solar_wind_speed_km_s",
            "value": noaa[
                "solar_wind_speed_km_s"
            ].min()
        },
        {
            "metric": "maximum_solar_wind_speed_km_s",
            "value": noaa[
                "solar_wind_speed_km_s"
            ].max()
        },
        {
            "metric": "mean_bz_gsm_nt",
            "value": noaa["bz_gsm_nt"].mean()
        },
        {
            "metric": "minimum_bz_gsm_nt",
            "value": noaa["bz_gsm_nt"].min()
        },
        {
            "metric": "maximum_bz_gsm_nt",
            "value": noaa["bz_gsm_nt"].max()
        }
    ]
)


# ============================================================
# DBM AND NOAA INTEGRATION
# ============================================================

# The DBM simulation uses elapsed time in hours.
# NOAA observations use UTC timestamps.
# These datasets are not assumed to describe the same event.
# Therefore, they are summarized separately rather than
# artificially matched by timestamp.

dbm["distance_solar_radii"] = (
    dbm["distance_km"] / SOLAR_RADIUS_KM
)

dbm["relative_speed_km_s"] = (
    dbm["velocity_km_s"] - solar_wind_speed
)

dbm["model_initial_distance_km"] = initial_distance_km

dbm["model_initial_speed_km_s"] = initial_cme_speed

dbm["model_drag_parameter_per_km"] = drag_parameter

dbm["model_solar_wind_speed_km_s"] = solar_wind_speed

dbm["integration_status"] = "SIMULATION_ONLY"


# ============================================================
# SAVE INTEGRATED RESULTS
# ============================================================

integrated_file = (
    OUTPUT_DIR / "day36_integrated_dbm_results_2.csv"
)

noaa_summary_file = (
    OUTPUT_DIR / "day36_noaa_context_summary_2.csv"
)

dbm.to_csv(
    integrated_file,
    index=False
)

noaa_summary.to_csv(
    noaa_summary_file,
    index=False
)


# ============================================================
# PLOT 1 - DBM VELOCITY
# ============================================================

plt.figure(figsize=(10, 5))

plt.plot(
    dbm["time_hours"],
    dbm["velocity_km_s"],
    linewidth=2,
    label="CME velocity"
)

plt.axhline(
    y=solar_wind_speed,
    linestyle="--",
    label="Configured solar wind speed"
)

plt.xlabel("Simulation Time (hours)")
plt.ylabel("Velocity (km/s)")
plt.title("Day 36 - DBM CME Velocity")
plt.grid(True, alpha=0.3)
plt.legend()
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "day36_dbm_velocity_2.png",
    dpi=300
)

plt.close()


# ============================================================
# PLOT 2 - DBM DISTANCE
# ============================================================

plt.figure(figsize=(10, 5))

plt.plot(
    dbm["time_hours"],
    dbm["distance_km"],
    linewidth=2,
    label="CME distance"
)

plt.xlabel("Simulation Time (hours)")
plt.ylabel("Distance (km)")
plt.title("Day 36 - DBM CME Distance")
plt.grid(True, alpha=0.3)
plt.legend()
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "day36_dbm_distance_2.png",
    dpi=300
)

plt.close()


# ============================================================
# PLOT 3 - NOAA SOLAR WIND SPEED
# ============================================================

plt.figure(figsize=(10, 5))

plt.plot(
    noaa["timestamp"],
    noaa["solar_wind_speed_km_s"],
    linewidth=1
)

plt.xlabel("UTC Time")
plt.ylabel("Solar Wind Speed (km/s)")
plt.title("Day 36 - NOAA Solar Wind Observations")
plt.xticks(rotation=30)
plt.grid(True, alpha=0.3)
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "day36_noaa_solar_wind_2.png",
    dpi=300
)

plt.close()


# ============================================================
# PLOT 4 - NOAA IMF BZ
# ============================================================

plt.figure(figsize=(10, 5))

plt.plot(
    noaa["timestamp"],
    noaa["bz_gsm_nt"],
    linewidth=1,
    label="IMF Bz"
)

plt.axhline(
    y=0,
    linestyle="--",
    linewidth=1
)

plt.xlabel("UTC Time")
plt.ylabel("IMF Bz (nT)")
plt.title("Day 36 - NOAA IMF Bz Observations")
plt.xticks(rotation=30)
plt.grid(True, alpha=0.3)
plt.legend()
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "day36_noaa_imf_bz_2.png",
    dpi=300
)

plt.close()


# ============================================================
# GENERATE INTEGRATION REPORT
# ============================================================

report_file = (
    OUTPUT_DIR / "day36_integration_report_2.txt"
)

with open(
    report_file,
    "w",
    encoding="utf-8"
) as report:

    report.write("SOLARGUARD - DAY 36 PHYSICS INTEGRATION\n")
    report.write("=" * 55 + "\n\n")

    report.write("MODEL INFORMATION\n")
    report.write("-" * 30 + "\n")

    report.write(
        f"Model name: {model_data.get('model_name', 'DBM')}\n"
    )

    report.write(
        f"Initial CME speed: {initial_cme_speed:.3f} km/s\n"
    )

    report.write(
        f"Configured solar wind speed: "
        f"{solar_wind_speed:.3f} km/s\n"
    )

    report.write(
        f"Drag parameter: {drag_parameter:.8e} 1/km\n"
    )

    report.write(
        f"Initial distance: "
        f"{initial_distance_solar_radii:.3f} solar radii\n"
    )

    report.write(
        f"Initial distance in kilometers: "
        f"{initial_distance_km:.3f} km\n\n"
    )

    report.write("DBM SIMULATION RESULTS\n")
    report.write("-" * 30 + "\n")

    report.write(
        f"Number of DBM records: {len(dbm)}\n"
    )

    report.write(
        f"Simulation duration: "
        f"{dbm['time_hours'].max():.3f} hours\n"
    )

    report.write(
        f"Final CME velocity: "
        f"{dbm['velocity_km_s'].iloc[-1]:.3f} km/s\n"
    )

    report.write(
        f"Final CME distance: "
        f"{dbm['distance_km'].iloc[-1]:.3f} km\n"
    )

    report.write(
        f"Final CME distance: "
        f"{dbm['distance_solar_radii'].iloc[-1]:.3f} solar radii\n\n"
    )

    report.write("NOAA OBSERVATIONAL CONTEXT\n")
    report.write("-" * 30 + "\n")

    report.write(
        f"Number of NOAA records: {len(noaa)}\n"
    )

    report.write(
        f"Mean solar wind speed: "
        f"{noaa['solar_wind_speed_km_s'].mean():.3f} km/s\n"
    )

    report.write(
        f"Mean IMF Bz: "
        f"{noaa['bz_gsm_nt'].mean():.3f} nT\n"
    )

    report.write(
        f"First NOAA timestamp: "
        f"{noaa['timestamp'].min()}\n"
    )

    report.write(
        f"Last NOAA timestamp: "
        f"{noaa['timestamp'].max()}\n\n"
    )

    report.write("SCIENTIFIC LIMITATIONS\n")
    report.write("-" * 30 + "\n")

    report.write(
        "1. The DBM output is a simplified simulation.\n"
    )

    report.write(
        "2. The configured model parameters are not calibrated "
        "by this integration script.\n"
    )

    report.write(
        "3. NOAA observations are summarized separately and "
        "are not assumed to represent the simulated CME event.\n"
    )

    report.write(
        "4. The integration does not produce an operational "
        "CME arrival forecast.\n"
    )

    report.write(
        "5. The results are intended for research and "
        "educational prototyping only.\n"
    )


# ============================================================
# FINAL STATUS
# ============================================================

print("\nDay 36 completed successfully.")

print("\nGenerated files:")

print(integrated_file)
print(noaa_summary_file)
print(OUTPUT_DIR / "day36_dbm_velocity_2.png")
print(OUTPUT_DIR / "day36_dbm_distance_2.png")
print(OUTPUT_DIR / "day36_noaa_solar_wind_2.png")
print(OUTPUT_DIR / "day36_noaa_imf_bz_2.png")
print(report_file)
