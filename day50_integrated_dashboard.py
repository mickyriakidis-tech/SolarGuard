# ============================================================
# SOLARGUARD - DAY 50
# FIRST FULL DASHBOARD DATA INTEGRATION
# PART 1 OF 2
# File: day50_integrated_dashboard.py
# ============================================================

from pathlib import Path
from datetime import datetime, timezone
import json

import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go


# ------------------------------------------------------------
# 1. APPLICATION CONFIGURATION
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FILES = {
    "NOAA": OUTPUT_DIR / "day29_noaa_unified_data_2.csv",
    "VALIDATION": OUTPUT_DIR / "day30_validation_results_2.csv",
    "DBM": OUTPUT_DIR / "day36_integrated_dbm_results_2.csv",
    "SPACECRAFT": OUTPUT_DIR / "day37_spacecraft_profile_2.json",
    "RESOURCES": OUTPUT_DIR / "day38_resource_simulation_2.csv",
    "RISK": OUTPUT_DIR / "day39_hybrid_risk_results_2.csv",
    "TIMELINE": OUTPUT_DIR / "day46_historical_timeline_2.csv",
    "CONFIDENCE": OUTPUT_DIR / "day49_decision_gate_results_2.csv",
    "HISTORY": OUTPUT_DIR / "day49_decision_history_2.csv"
}

INTEGRATION_STATUS_FILE = (
    OUTPUT_DIR / "day50_integration_status_2.csv"
)

INTEGRATION_REPORT_FILE = (
    OUTPUT_DIR / "day50_integration_report_2.txt"
)

st.set_page_config(
    page_title="SolarGuard | Integrated Dashboard",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ------------------------------------------------------------
# 2. VISUAL STYLE
# ------------------------------------------------------------

st.markdown("""
<style>
    .stApp {
        background-color: #07111f;
        color: #e6edf7;
    }

    [data-testid="stSidebar"] {
        background-color: #0b1728;
        border-right: 1px solid #203752;
    }

    .main-title {
        color: #eaf4ff;
        font-size: 30px;
        font-weight: 750;
        letter-spacing: 1px;
    }

    .subtitle {
        color: #91a9c3;
        font-size: 13px;
        margin-bottom: 16px;
    }

    .panel {
        background-color: #101f33;
        border: 1px solid #203752;
        border-radius: 10px;
        padding: 15px;
        margin-bottom: 12px;
    }

    .panel-title {
        color: #70d7f5;
        font-size: 15px;
        font-weight: 650;
    }

    .small-note {
        color: #91a6bd;
        font-size: 12px;
    }

    div[data-testid="stMetric"] {
        background-color: #101f33;
        border: 1px solid #203752;
        border-radius: 9px;
        padding: 12px;
    }

    div[data-testid="stDataFrame"] {
        border: 1px solid #203752;
        border-radius: 8px;
    }

    hr {
        border-color: #203752;
    }
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------
# 3. GENERIC FILE LOADERS
# ------------------------------------------------------------

def load_csv(path):
    if not path.exists():
        return None, "MISSING"

    try:
        dataframe = pd.read_csv(path)

        if dataframe.empty:
            return dataframe, "EMPTY"

        return dataframe, "LOADED"

    except Exception as error:
        return None, f"READ_ERROR: {error}"


def load_json(path):
    if not path.exists():
        return None, "MISSING"

    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            return None, "INVALID_JSON_ROOT"

        return data, "LOADED"

    except Exception as error:
        return None, f"READ_ERROR: {error}"


# ------------------------------------------------------------
# 4. LOAD ALL AVAILABLE SOURCES
# ------------------------------------------------------------

noaa_data, noaa_status = load_csv(FILES["NOAA"])

validation_data, validation_status = load_csv(
    FILES["VALIDATION"]
)

dbm_data, dbm_status = load_csv(FILES["DBM"])

spacecraft_profile, spacecraft_status = load_json(
    FILES["SPACECRAFT"]
)

resource_data, resource_status = load_csv(
    FILES["RESOURCES"]
)

risk_data, risk_status = load_csv(FILES["RISK"])

timeline_data, timeline_status = load_csv(
    FILES["TIMELINE"]
)

confidence_data, confidence_status = load_csv(
    FILES["CONFIDENCE"]
)

history_data, history_status = load_csv(
    FILES["HISTORY"]
)

DATASETS = {
    "NOAA": noaa_data,
    "VALIDATION": validation_data,
    "DBM": dbm_data,
    "SPACECRAFT": spacecraft_profile,
    "RESOURCES": resource_data,
    "RISK": risk_data,
    "TIMELINE": timeline_data,
    "CONFIDENCE": confidence_data,
    "HISTORY": history_data
}

SOURCE_STATUSES = {
    "NOAA": noaa_status,
    "VALIDATION": validation_status,
    "DBM": dbm_status,
    "SPACECRAFT": spacecraft_status,
    "RESOURCES": resource_status,
    "RISK": risk_status,
    "TIMELINE": timeline_status,
    "CONFIDENCE": confidence_status,
    "HISTORY": history_status
}


# ------------------------------------------------------------
# 5. COLUMN DETECTION
# ------------------------------------------------------------

def find_column(dataframe, candidates):
    if dataframe is None:
        return None

    columns = {
        str(column).strip().lower(): column
        for column in dataframe.columns
    }

    for candidate in candidates:
        match = columns.get(candidate.strip().lower())

        if match is not None:
            return match

    return None


def numeric_column(dataframe, candidates):
    column = find_column(dataframe, candidates)

    if column is None:
        return None

    return pd.to_numeric(
        dataframe[column],
        errors="coerce"
    )


def timestamp_column(dataframe, candidates):
    column = find_column(dataframe, candidates)

    if column is None:
        return None

    return pd.to_datetime(
        dataframe[column],
        errors="coerce",
        utc=True
    )


def safe_latest_value(series):
    if series is None:
        return None

    cleaned = series.dropna()

    if cleaned.empty:
        return None

    return cleaned.iloc[-1]


def format_metric(value, suffix="", decimals=2):
    if value is None:
        return "N/A"

    try:
        number = float(value)

        if pd.isna(number):
            return "N/A"

        return f"{number:,.{decimals}f}{suffix}"

    except (TypeError, ValueError):
        return "N/A"


# ------------------------------------------------------------
# 6. STANDARDIZE NOAA DATA
# ------------------------------------------------------------

def prepare_noaa(dataframe):
    if dataframe is None:
        return None

    time_values = timestamp_column(
        dataframe,
        ["time_tag", "timestamp", "time", "datetime"]
    )

    speed_values = numeric_column(
        dataframe,
        ["speed", "proton_speed", "speed_km_s"]
    )

    bz_values = numeric_column(
        dataframe,
        ["bz_gsm", "bz", "imf_bz"]
    )

    if time_values is None:
        return None

    result = pd.DataFrame({
        "timestamp_utc": time_values
    })

    if speed_values is not None:
        result["solar_wind_speed_km_s"] = speed_values

    if bz_values is not None:
        result["imf_bz_nt"] = bz_values

    result = result.dropna(
        subset=["timestamp_utc"]
    ).sort_values("timestamp_utc")

    return result.reset_index(drop=True)


# ------------------------------------------------------------
# 7. STANDARDIZE DBM DATA
# ------------------------------------------------------------

def prepare_dbm(dataframe):
    if dataframe is None:
        return None

    time_values = numeric_column(
        dataframe,
        [
            "time_hours",
            "time_h",
            "simulation_time_hours",
            "time"
        ]
    )

    velocity_values = numeric_column(
        dataframe,
        [
            "velocity_km_s",
            "cme_speed_km_s",
            "speed_km_s",
            "velocity"
        ]
    )

    distance_km_values = numeric_column(
        dataframe,
        [
            "distance_km",
            "cme_distance_km",
            "position_km",
            "cme_position_km"
        ]
    )

    distance_solar_values = numeric_column(
        dataframe,
        [
            "distance_solar_radii",
            "distance_rsun"
        ]
    )

    if time_values is None:
        return None

    result = pd.DataFrame({
        "time_hours": time_values
    })

    if velocity_values is not None:
        result["velocity_km_s"] = velocity_values

    if distance_km_values is not None:
        result["distance_km"] = distance_km_values

    elif distance_solar_values is not None:
        result["distance_solar_radii"] = distance_solar_values
        result["distance_km"] = (
            distance_solar_values * 695700.0
        )

    result = result.dropna(
        subset=["time_hours"]
    ).sort_values("time_hours")

    return result.reset_index(drop=True)


# ------------------------------------------------------------
# 8. STANDARDIZE RESOURCE SIMULATION
# ------------------------------------------------------------

def prepare_resources(dataframe):
    if dataframe is None:
        return None

    scenario_column = find_column(
        dataframe,
        ["scenario", "scenario_name", "case"]
    )

    time_column = find_column(
        dataframe,
        ["time_hours", "time_h", "hour", "time"]
    )

    if scenario_column is None or time_column is None:
        return None

    result = dataframe.copy()

    result["scenario_label"] = (
        result[scenario_column]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    result["time_hours_normalized"] = pd.to_numeric(
        result[time_column],
        errors="coerce"
    )

    aliases = {
        "battery_energy_wh": [
            "battery_energy_wh",
            "energy_wh",
            "remaining_energy_wh"
        ],
        "battery_remaining_percent": [
            "battery_remaining_percent",
            "battery_level_percent",
            "energy_percentage"
        ],
        "memory_used_mb": [
            "memory_usage_mb",
            "memory_used_mb",
            "memory_mb"
        ],
        "memory_usage_percent": [
            "memory_usage_percent",
            "memory_percent"
        ],
        "radiation_index": [
            "radiation_index",
            "radiation_exposure_index"
        ]
    }

    for standardized_name, candidates in aliases.items():
        source_column = find_column(
            result,
            candidates
        )

        if source_column is not None:
            result[standardized_name] = pd.to_numeric(
                result[source_column],
                errors="coerce"
            )

    result = result.dropna(
        subset=["time_hours_normalized"]
    )

    return result.sort_values(
        ["scenario_label", "time_hours_normalized"]
    ).reset_index(drop=True)


# ------------------------------------------------------------
# 9. SOURCE INVENTORY AND INTEGRATION STATUS
# ------------------------------------------------------------

def build_source_inventory():
    rows = []

    for source_name, source_status in SOURCE_STATUSES.items():
        dataset = DATASETS[source_name]

        if isinstance(dataset, pd.DataFrame):
            record_count = len(dataset)
            columns = ", ".join(
                map(str, dataset.columns)
            )

        elif isinstance(dataset, dict):
            record_count = len(dataset)
            columns = ", ".join(
                map(str, dataset.keys())
            )

        else:
            record_count = 0
            columns = "N/A"

        rows.append({
            "source": source_name,
            "status": source_status,
            "records_or_keys": record_count,
            "available_fields": columns
        })

    return pd.DataFrame(rows)


source_inventory = build_source_inventory()

noaa_prepared = prepare_noaa(noaa_data)
dbm_prepared = prepare_dbm(dbm_data)
resource_prepared = prepare_resources(resource_data)


# ------------------------------------------------------------
# 10. BASIC INTEGRATION CHECKS
# ------------------------------------------------------------

def integration_check(source_name, prepared_data):
    original_status = SOURCE_STATUSES[source_name]

    if original_status != "LOADED":
        return original_status

    if prepared_data is None:
        return "SCHEMA_NOT_RECOGNIZED"

    if isinstance(prepared_data, pd.DataFrame) and prepared_data.empty:
        return "NO_USABLE_RECORDS"

    return "PREPARED"


PREPARED_STATUSES = {
    "NOAA": integration_check("NOAA", noaa_prepared),
    "DBM": integration_check("DBM", dbm_prepared),
    "RESOURCES": integration_check("RESOURCES", resource_prepared),
    "RISK": (
        "AVAILABLE"
        if risk_data is not None and not risk_data.empty
        else risk_status
    ),
    "CONFIDENCE": (
        "AVAILABLE"
        if confidence_data is not None and not confidence_data.empty
        else confidence_status
    )
}


def build_integration_status():
    rows = []

    for source_name, status in PREPARED_STATUSES.items():
        rows.append({
            "source": source_name,
            "integration_status": status
        })

    return pd.DataFrame(rows)


integration_status = build_integration_status()

integration_status.to_csv(
    INTEGRATION_STATUS_FILE,
    index=False
)

# ============================================================
# SOLARGUARD - DAY 50
# FIRST FULL DASHBOARD DATA INTEGRATION
# PART 2 OF 2
# Continue directly after Part 1.
# ============================================================


# ------------------------------------------------------------
# 11. CHART STYLE
# ------------------------------------------------------------

def apply_chart_style(figure, title, y_title=None):
    figure.update_layout(
        title=title,
        template="plotly_dark",
        paper_bgcolor="#101f33",
        plot_bgcolor="#101f33",
        font=dict(color="#dce8f5"),
        height=370,
        margin=dict(l=35, r=20, t=55, b=35),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )

    if y_title:
        figure.update_yaxes(title=y_title)

    return figure


def show_missing(message):
    st.info(message)


def show_dataframe(dataframe, max_rows=300):
    if dataframe is None:
        show_missing("Dataset is not available.")
        return

    if dataframe.empty:
        show_missing("Dataset contains no records.")
        return

    st.dataframe(
        dataframe.tail(max_rows),
        width="stretch",
        hide_index=True
    )


# ------------------------------------------------------------
# 12. HEADER AND NAVIGATION
# ------------------------------------------------------------

with st.sidebar:
    st.markdown("## SOLARGUARD")
    st.caption("SPACE WEATHER INTELLIGENCE")

    st.divider()

    selected_page = st.radio(
        "MAIN NAVIGATION",
        [
            "Mission Overview",
            "Space Weather",
            "CME Analysis",
            "Digital Twin",
            "Risk Analysis",
            "Confidence Gate",
            "Data Integration"
        ],
        index=0
    )

    st.divider()

    st.markdown("### SYSTEM STATUS")

    prepared_count = sum(
        1 for status in PREPARED_STATUSES.values()
        if status in {"PREPARED", "AVAILABLE"}
    )

    st.metric(
        "Prepared Data Sources",
        f"{prepared_count}/{len(PREPARED_STATUSES)}"
    )

    st.caption("Research prototype | Read-only dashboard")


st.markdown(
    '<div class="main-title">SOLARGUARD</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Integrated Space Weather and Spacecraft Decision Support'
    '</div>',
    unsafe_allow_html=True
)

header_col_1, header_col_2, header_col_3 = st.columns(3)

with header_col_1:
    st.caption(
        "UTC: "
        + datetime.now(timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    )

with header_col_2:
    st.caption("SYSTEM: RESEARCH PROTOTYPE")

with header_col_3:
    st.caption("MODE: SIMULATION / HISTORICAL DATA")

st.info(
    "SolarGuard is a research prototype. Historical observations, "
    "simplified physics simulations and hypothetical spacecraft "
    "profiles are presented separately. No real spacecraft is controlled."
)


# ------------------------------------------------------------
# 13. MISSION OVERVIEW
# ------------------------------------------------------------

if selected_page == "Mission Overview":

    st.markdown("## Mission Overview")

    metric_col_1, metric_col_2, metric_col_3, metric_col_4 = (
        st.columns(4)
    )

    latest_speed = None
    latest_bz = None
    latest_velocity = None
    latest_confidence = "N/A"

    if noaa_prepared is not None and not noaa_prepared.empty:
        if "solar_wind_speed_km_s" in noaa_prepared.columns:
            latest_speed = safe_latest_value(
                noaa_prepared["solar_wind_speed_km_s"]
            )

        if "imf_bz_nt" in noaa_prepared.columns:
            latest_bz = safe_latest_value(
                noaa_prepared["imf_bz_nt"]
            )

    if dbm_prepared is not None and not dbm_prepared.empty:
        if "velocity_km_s" in dbm_prepared.columns:
            latest_velocity = safe_latest_value(
                dbm_prepared["velocity_km_s"]
            )

    if confidence_data is not None and not confidence_data.empty:
        confidence_column = find_column(
            confidence_data,
            [
                "confidence_status",
                "confidence_level",
                "decision_confidence"
            ]
        )

        if confidence_column is not None:
            latest_confidence = str(
                confidence_data.iloc[-1][confidence_column]
            ).upper()

    with metric_col_1:
        st.metric(
            "Solar Wind Speed",
            format_metric(latest_speed, " km/s", 1)
        )

    with metric_col_2:
        st.metric(
            "IMF Bz",
            format_metric(latest_bz, " nT", 2)
        )

    with metric_col_3:
        st.metric(
            "DBM CME Velocity",
            format_metric(latest_velocity, " km/s", 1)
        )

    with metric_col_4:
        st.metric(
            "Confidence Status",
            latest_confidence
        )

    st.divider()

    left_col, right_col = st.columns([1.5, 1])

    with left_col:
        st.markdown("### Integrated Data Availability")

        availability_figure = px.bar(
            source_inventory,
            x="source",
            y="records_or_keys",
            color="status",
            title="Available Source Records and Profile Keys"
        )

        availability_figure = apply_chart_style(
            availability_figure,
            "Source Availability"
        )

        st.plotly_chart(
            availability_figure,
            width="stretch"
        )

    with right_col:
        st.markdown("### Integration Status")

        st.dataframe(
            integration_status,
            width="stretch",
            hide_index=True
        )

        st.caption(
            "Prepared means that a recognized data structure "
            "was found. It does not mean scientific validation."
        )

    st.markdown("### Latest NOAA Observations")

    if noaa_prepared is not None:
        show_dataframe(noaa_prepared, 15)
    else:
        show_missing(
            "NOAA data could not be standardized. "
            "Check the Day 29 CSV schema."
        )


# ------------------------------------------------------------
# 14. SPACE WEATHER
# ------------------------------------------------------------

elif selected_page == "Space Weather":

    st.markdown("## Space Weather Monitoring")

    if noaa_prepared is None or noaa_prepared.empty:
        show_missing(
            "NOAA observations are unavailable or have an "
            "unrecognized schema."
        )

    else:
        if "solar_wind_speed_km_s" in noaa_prepared.columns:
            speed_figure = go.Figure()

            speed_figure.add_trace(
                go.Scatter(
                    x=noaa_prepared["timestamp_utc"],
                    y=noaa_prepared["solar_wind_speed_km_s"],
                    mode="lines",
                    name="Solar Wind Speed"
                )
            )

            speed_figure = apply_chart_style(
                speed_figure,
                "Solar Wind Speed",
                "Speed (km/s)"
            )

            st.plotly_chart(
                speed_figure,
                width="stretch"
            )

        else:
            show_missing(
                "Solar wind speed column was not recognized."
            )

        if "imf_bz_nt" in noaa_prepared.columns:
            bz_figure = go.Figure()

            bz_figure.add_trace(
                go.Scatter(
                    x=noaa_prepared["timestamp_utc"],
                    y=noaa_prepared["imf_bz_nt"],
                    mode="lines",
                    name="IMF Bz"
                )
            )

            bz_figure.add_hline(
                y=0,
                line_dash="dash"
            )

            bz_figure = apply_chart_style(
                bz_figure,
                "Interplanetary Magnetic Field - Bz",
                "Bz (nT)"
            )

            st.plotly_chart(
                bz_figure,
                width="stretch"
            )

        else:
            show_missing("IMF Bz column was not recognized.")

        st.markdown("### NOAA Observation Table")
        show_dataframe(noaa_prepared)


# ------------------------------------------------------------
# 15. CME ANALYSIS
# ------------------------------------------------------------

elif selected_page == "CME Analysis":

    st.markdown("## CME Propagation Analysis")

    if dbm_prepared is None or dbm_prepared.empty:
        show_missing(
            "DBM results are unavailable or their schema "
            "could not be recognized."
        )

    else:
        if "velocity_km_s" in dbm_prepared.columns:
            velocity_figure = go.Figure()

            velocity_figure.add_trace(
                go.Scatter(
                    x=dbm_prepared["time_hours"],
                    y=dbm_prepared["velocity_km_s"],
                    mode="lines",
                    name="DBM Velocity"
                )
            )

            velocity_figure = apply_chart_style(
                velocity_figure,
                "Simulated CME Velocity",
                "Velocity (km/s)"
            )

            st.plotly_chart(
                velocity_figure,
                width="stretch"
            )

        if "distance_km" in dbm_prepared.columns:
            distance_figure = go.Figure()

            distance_figure.add_trace(
                go.Scatter(
                    x=dbm_prepared["time_hours"],
                    y=dbm_prepared["distance_km"],
                    mode="lines",
                    name="DBM Distance"
                )
            )

            distance_figure = apply_chart_style(
                distance_figure,
                "Simulated CME Distance",
                "Distance (km)"
            )

            st.plotly_chart(
                distance_figure,
                width="stretch"
            )

        st.caption(
            "The DBM curves are outputs of the simplified "
            "simulation. They are not verified real-time CME forecasts."
        )

        st.markdown("### DBM Integrated Dataset")
        show_dataframe(dbm_prepared)


# ------------------------------------------------------------
# 16. DIGITAL TWIN
# ------------------------------------------------------------

elif selected_page == "Digital Twin":

    st.markdown("## Spacecraft Digital Twin")

    st.info(
        "This is a hypothetical spacecraft profile and a "
        "simulation-based resource model, not live telemetry."
    )

    if spacecraft_profile is None:
        show_missing(
            "Spacecraft profile is unavailable. "
            "Check the Day 37 JSON file."
        )

    else:
        power = spacecraft_profile.get(
            "power_system", {}
        )

        computer = spacecraft_profile.get(
            "onboard_computer", {}
        )

        radiation = spacecraft_profile.get(
            "radiation_monitoring", {}
        )

        thermal = spacecraft_profile.get(
            "thermal_system", {}
        )

        power_col_1, power_col_2, power_col_3 = st.columns(3)

        with power_col_1:
            st.metric(
                "Battery Capacity",
                format_metric(
                    power.get("battery_capacity_wh"),
                    " Wh",
                    0
                )
            )

        with power_col_2:
            st.metric(
                "Initial Energy",
                format_metric(
                    power.get("initial_energy_wh"),
                    " Wh",
                    0
                )
            )

        with power_col_3:
            st.metric(
                "Solar Generation",
                format_metric(
                    power.get("solar_generation_w"),
                    " W",
                    1
                )
            )

        st.markdown("### Onboard Computer")

        computer_col_1, computer_col_2 = st.columns(2)

        with computer_col_1:
            st.metric(
                "Total Memory",
                format_metric(
                    computer.get("total_memory_mb"),
                    " MB",
                    0
                )
            )

        with computer_col_2:
            st.metric(
                "Initial Memory",
                format_metric(
                    computer.get("initial_memory_mb"),
                    " MB",
                    0
                )
            )

        st.markdown("### Radiation Profile")

        radiation_col_1, radiation_col_2, radiation_col_3 = (
            st.columns(3)
        )

        with radiation_col_1:
            st.metric(
                "Initial Index",
                format_metric(
                    radiation.get("initial_exposure_index"),
                    decimals=3
                )
            )

        with radiation_col_2:
            st.metric(
                "Warning Threshold",
                format_metric(
                    radiation.get("warning_threshold"),
                    decimals=3
                )
            )

        with radiation_col_3:
            st.metric(
                "Critical Threshold",
                format_metric(
                    radiation.get("critical_threshold"),
                    decimals=3
                )
            )

        st.markdown("### Thermal Profile")

        thermal_col_1, thermal_col_2, thermal_col_3 = (
            st.columns(3)
        )

        with thermal_col_1:
            st.metric(
                "Nominal Temperature",
                format_metric(
                    thermal.get("nominal_temperature_c"),
                    " °C",
                    1
                )
            )

        with thermal_col_2:
            st.metric(
                "Minimum Temperature",
                format_metric(
                    thermal.get("minimum_temperature_c"),
                    " °C",
                    1
                )
            )

        with thermal_col_3:
            st.metric(
                "Maximum Temperature",
                format_metric(
                    thermal.get("maximum_temperature_c"),
                    " °C",
                    1
                )
            )

    st.divider()
    st.markdown("### Resource Simulation")

    if resource_prepared is None or resource_prepared.empty:
        show_missing(
            "Resource simulation data is unavailable or "
            "its scenario/time columns were not recognized."
        )

    else:
        scenarios = sorted(
            resource_prepared["scenario_label"].unique()
        )

        selected_scenario = st.selectbox(
            "Select resource scenario",
            scenarios
        )

        selected_resources = resource_prepared[
            resource_prepared["scenario_label"] == selected_scenario
        ]

        if "battery_energy_wh" in selected_resources.columns:
            battery_figure = px.line(
                selected_resources,
                x="time_hours_normalized",
                y="battery_energy_wh",
                title=f"{selected_scenario} - Battery Energy"
            )

            battery_figure = apply_chart_style(
                battery_figure,
                f"{selected_scenario} - Battery Energy",
                "Energy (Wh)"
            )

            st.plotly_chart(
                battery_figure,
                width="stretch"
            )

        if "memory_used_mb" in selected_resources.columns:
            memory_figure = px.line(
                selected_resources,
                x="time_hours_normalized",
                y="memory_used_mb",
                title=f"{selected_scenario} - Memory Usage"
            )

            memory_figure = apply_chart_style(
                memory_figure,
                f"{selected_scenario} - Memory Usage",
                "Memory (MB)"
            )

            st.plotly_chart(
                memory_figure,
                width="stretch"
            )

        if "radiation_index" in selected_resources.columns:
            radiation_figure = px.line(
                selected_resources,
                x="time_hours_normalized",
                y="radiation_index",
                title=f"{selected_scenario} - Radiation Index"
            )

            radiation_figure = apply_chart_style(
                radiation_figure,
                f"{selected_scenario} - Radiation Index",
                "Normalized Index"
            )

            st.plotly_chart(
                radiation_figure,
                width="stretch"
            )

        show_dataframe(selected_resources)


# ------------------------------------------------------------
# 17. RISK ANALYSIS
# ------------------------------------------------------------

elif selected_page == "Risk Analysis":

    st.markdown("## Hybrid Risk Assessment")

    if risk_data is None or risk_data.empty:
        show_missing(
            "Day 39 risk assessment results are unavailable."
        )

    else:
        st.markdown("### Risk Dataset")

        st.caption(
            "Values below are displayed from the Day 39 output. "
            "No new risk score is calculated in this dashboard."
        )

        show_dataframe(risk_data)

        score_column = find_column(
            risk_data,
            [
                "risk_score",
                "hybrid_risk_score",
                "total_risk_score",
                "risk"
            ]
        )

        category_column = find_column(
            risk_data,
            [
                "risk_category",
                "risk_level",
                "category"
            ]
        )

        if score_column is not None:
            score_values = pd.to_numeric(
                risk_data[score_column],
                errors="coerce"
            )

            risk_figure = go.Figure()

            risk_figure.add_trace(
                go.Scatter(
                    x=list(range(1, len(score_values) + 1)),
                    y=score_values,
                    mode="lines+markers",
                    name="Source Risk Score"
                )
            )

            risk_figure = apply_chart_style(
                risk_figure,
                "Risk Score in Source Record Order",
                "Risk Score"
            )

            risk_figure.update_xaxes(
                title="Source Record"
            )

            st.plotly_chart(
                risk_figure,
                width="stretch"
            )

        if category_column is not None:
            category_counts = (
                risk_data[category_column]
                .astype(str)
                .value_counts()
                .reset_index()
            )

            category_counts.columns = [
                "Risk Category",
                "Records"
            ]

            category_figure = px.bar(
                category_counts,
                x="Risk Category",
                y="Records",
                title="Risk Category Distribution"
            )

            category_figure = apply_chart_style(
                category_figure,
                "Risk Category Distribution"
            )

            st.plotly_chart(
                category_figure,
                width="stretch"
            )


# ------------------------------------------------------------

# ------------------------------------------------------------
# 18. CONFIDENCE GATE
# ------------------------------------------------------------

elif selected_page == "Confidence Gate":

    st.markdown("## Decision Confidence Gate")

    st.info(
        "Confidence labels represent evidence sufficiency, "
        "not calibrated probabilities of an event."
    )

    if confidence_data is None or confidence_data.empty:
        show_missing(
            "Day 49 Confidence Gate results are unavailable. "
            "Run the Day 49 application first."
        )

    else:
        confidence_column = find_column(
            confidence_data,
            [
                "confidence_status",
                "confidence_level",
                "decision_confidence"
            ]
        )

        action_column = find_column(
            confidence_data,
            [
                "recommended_action",
                "action"
            ]
        )

        decision_column = find_column(
            confidence_data,
            [
                "decision_status",
                "gate_decision"
            ]
        )

        if confidence_column is not None:
            latest_confidence = str(
                confidence_data.iloc[-1][confidence_column]
            ).upper()

            st.metric(
                "Latest Confidence Label",
                latest_confidence
            )

            distribution = (
                confidence_data[confidence_column]
                .astype(str)
                .str.upper()
                .value_counts()
                .reindex(
                    ["HIGH", "MEDIUM", "LOW", "INVALID"],
                    fill_value=0
                )
                .reset_index()
            )

            distribution.columns = [
                "Confidence",
                "Records"
            ]

            confidence_figure = px.bar(
                distribution,
                x="Confidence",
                y="Records",
                title="Confidence Label Distribution"
            )

            confidence_figure = apply_chart_style(
                confidence_figure,
                "Confidence Label Distribution"
            )

            st.plotly_chart(
                confidence_figure,
                width="stretch"
            )

        display_columns = [
            column for column in [
                confidence_column,
                action_column,
                decision_column
            ]
            if column is not None
        ]

        if display_columns:
            st.markdown("### Latest Gate Records")

            st.dataframe(
                confidence_data[display_columns].tail(30),
                width="stretch",
                hide_index=True
            )

        st.markdown("### Decision History")

        if history_data is not None:
            show_dataframe(history_data, 100)
        else:
            show_missing(
                "Day 49 decision history file is unavailable."
            )

        st.warning(
            "The dashboard displays source recommendations only. "
            "Human review remains necessary; no action is executed."
        )


# ------------------------------------------------------------
# 19. DATA INTEGRATION
# ------------------------------------------------------------

elif selected_page == "Data Integration":

    st.markdown("## Data Integration Monitor")

    st.markdown("### Source Inventory")

    st.dataframe(
        source_inventory,
        width="stretch",
        hide_index=True
    )

    st.markdown("### Prepared Dataset Status")

    st.dataframe(
        integration_status,
        width="stretch",
        hide_index=True
    )

    st.markdown("### Original Source Schemas")

    for source_name, dataset in DATASETS.items():
        with st.expander(f"{source_name} source details"):
            if isinstance(dataset, pd.DataFrame):
                st.write("Columns:")
                st.code(", ".join(map(str, dataset.columns)))
                st.write("Rows:", len(dataset))

            elif isinstance(dataset, dict):
                st.write("Top-level keys:")
                st.code(", ".join(map(str, dataset.keys())))

            else:
                st.write(
                    SOURCE_STATUSES[source_name]
                )

    st.markdown("### Integration Limitations")

    st.warning(
        "This integration connects files by their role in the "
        "research pipeline. It does not establish that NOAA "
        "observations, simulated CME results and hypothetical "
        "spacecraft scenarios describe the same real event."
    )

    st.caption(
        "A prepared dataset means that the expected structure "
        "could be read. It does not establish scientific accuracy."
    )


# ------------------------------------------------------------
# 20. GENERATE INTEGRATION REPORT
# ------------------------------------------------------------

report_lines = [
    "SOLARGUARD DAY 50 - INTEGRATED DASHBOARD REPORT",
    "=" * 62,
    "",
    f"Generated UTC: {datetime.now(timezone.utc).isoformat()}",
    "",
    "SOURCE INVENTORY",
    "-" * 62
]

for _, row in source_inventory.iterrows():
    report_lines.append(
        f"{row['source']}: {row['status']} "
        f"| Records or keys: {row['records_or_keys']}"
    )

report_lines.extend([
    "",
    "PREPARED DATASETS",
    "-" * 62
])

for source_name, status in PREPARED_STATUSES.items():
    report_lines.append(
        f"{source_name}: {status}"
    )

report_lines.extend([
    "",
    "SCIENTIFIC LIMITATIONS",
    "-" * 62,
    "The dashboard combines historical data and simulations.",
    "NOAA observations are not automatically linked to the",
    "simulated CME as the same event.",
    "The spacecraft profile is hypothetical.",
    "Confidence labels are not calibrated probabilities.",
    "No real spacecraft is tracked or controlled.",
    "Dashboard integration is not scientific validation."
])

INTEGRATION_REPORT_FILE.write_text(
    "\n".join(report_lines),
    encoding="utf-8"
)


# ------------------------------------------------------------
# 21. REPORT DOWNLOAD
# ------------------------------------------------------------

st.divider()
st.markdown("## Integration Report")

if INTEGRATION_REPORT_FILE.exists():
    report_content = INTEGRATION_REPORT_FILE.read_text(
        encoding="utf-8"
    )

    st.download_button(
        label="DOWNLOAD INTEGRATION REPORT",
        data=report_content,
        file_name="day50_integration_report_2.txt",
        mime="text/plain"
    )

st.caption(
    "SolarGuard Research Prototype | Day 50 | "
    "First Full Dashboard Data Integration"
)