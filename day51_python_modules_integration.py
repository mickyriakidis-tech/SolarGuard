# ============================================================
# SOLARGUARD - DAY 51
# PYTHON MODULES INTEGRATION
# PART 1 OF 2
# Paste Part 2 directly after this section in the same file.
# ============================================================

from pathlib import Path
from datetime import datetime, timezone
import json

import pandas as pd
import streamlit as st
import plotly.express as px


# ============================================================
# 1. APPLICATION CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="SolarGuard | Module Integration",
    page_icon="🌍",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_STATUS = OUTPUT_DIR / "day51_module_integration_status_2.csv"
OUTPUT_REPORT = OUTPUT_DIR / "day51_module_integration_report_2.txt"
OUTPUT_SUMMARY = OUTPUT_DIR / "day51_module_integration_summary_2.csv"

FILES = {
    "NOAA": OUTPUT_DIR / "day29_noaa_unified_data_2.csv",
    "VALIDATION": OUTPUT_DIR / "day30_validation_results_2.csv",
    "DBM": OUTPUT_DIR / "day36_integrated_dbm_results_2.csv",
    "SPACECRAFT": OUTPUT_DIR / "day37_spacecraft_profile_2.json",
    "RESOURCES": OUTPUT_DIR / "day38_resource_simulation_2.csv",
    "RISK": OUTPUT_DIR / "day39_hybrid_risk_results_2.csv",
    "TIMELINE": OUTPUT_DIR / "day46_historical_timeline_2.csv",
    "GATE": OUTPUT_DIR / "day49_decision_gate_results_2.csv",
    "HISTORY": OUTPUT_DIR / "day49_decision_history_2.csv"
}


# ============================================================
# 2. DATA LOADING UTILITIES
# ============================================================

def load_csv_file(path):
    if not path.exists():
        return None, "FILE_NOT_FOUND"

    try:
        dataframe = pd.read_csv(path)

        if dataframe.empty:
            return dataframe, "EMPTY_FILE"

        return dataframe, "LOADED"

    except Exception as error:
        return None, f"READ_ERROR: {error}"


def load_json_file(path):
    if not path.exists():
        return None, "FILE_NOT_FOUND"

    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            return None, "INVALID_JSON_STRUCTURE"

        return data, "LOADED"

    except Exception as error:
        return None, f"READ_ERROR: {error}"


def find_column(dataframe, candidates):
    if dataframe is None:
        return None

    column_lookup = {
        str(column).strip().lower(): column
        for column in dataframe.columns
    }

    for candidate in candidates:
        key = candidate.strip().lower()

        if key in column_lookup:
            return column_lookup[key]

    return None


def convert_numeric(dataframe, column):
    if dataframe is None or column not in dataframe.columns:
        return None

    return pd.to_numeric(
        dataframe[column],
        errors="coerce"
    )


def convert_timestamp(dataframe, column):
    if dataframe is None or column not in dataframe.columns:
        return None

    return pd.to_datetime(
        dataframe[column],
        errors="coerce",
        utc=True
    )


# ============================================================
# 3. LOAD ALL SOURCE MODULES
# ============================================================

RAW_DATA = {}
SOURCE_STATUS = {}

for source_name, source_path in FILES.items():

    if source_path.suffix.lower() == ".json":
        data, status = load_json_file(source_path)
    else:
        data, status = load_csv_file(source_path)

    RAW_DATA[source_name] = data
    SOURCE_STATUS[source_name] = status


# ============================================================
# 4. NOAA DATA STANDARDIZATION
# ============================================================

def prepare_noaa(dataframe):

    if dataframe is None or dataframe.empty:
        return None

    time_column = find_column(
        dataframe,
        ["time_tag", "timestamp", "time"]
    )

    speed_column = find_column(
        dataframe,
        ["speed", "proton_speed", "speed_km_s"]
    )

    bz_column = find_column(
        dataframe,
        ["bz_gsm", "bz", "imf_bz"]
    )

    if time_column is None:
        return None

    prepared = pd.DataFrame()

    prepared["timestamp"] = convert_timestamp(
        dataframe,
        time_column
    )

    if speed_column is not None:
        prepared["solar_wind_speed_km_s"] = convert_numeric(
            dataframe,
            speed_column
        )

    if bz_column is not None:
        prepared["imf_bz_nt"] = convert_numeric(
            dataframe,
            bz_column
        )

    prepared = prepared.dropna(
        subset=["timestamp"]
    ).sort_values("timestamp")

    return prepared.reset_index(drop=True)


# ============================================================
# 5. DBM DATA STANDARDIZATION
# ============================================================

def prepare_dbm(dataframe):

    if dataframe is None or dataframe.empty:
        return None

    time_column = find_column(
        dataframe,
        ["time_hours", "time_h", "simulation_time_hours"]
    )

    velocity_column = find_column(
        dataframe,
        ["velocity_km_s", "cme_speed_km_s", "speed_km_s", "velocity"]
    )

    distance_km_column = find_column(
        dataframe,
        ["distance_km", "cme_distance_km", "position_km"]
    )

    distance_solar_column = find_column(
        dataframe,
        ["distance_solar_radii", "distance_rsun"]
    )

    if time_column is None:
        return None

    prepared = pd.DataFrame()

    prepared["time_hours"] = convert_numeric(
        dataframe,
        time_column
    )

    if velocity_column is not None:
        prepared["cme_velocity_km_s"] = convert_numeric(
            dataframe,
            velocity_column
        )

    if distance_km_column is not None:
        prepared["cme_distance_km"] = convert_numeric(
            dataframe,
            distance_km_column
        )

    elif distance_solar_column is not None:
        solar_radii = convert_numeric(
            dataframe,
            distance_solar_column
        )

        prepared["distance_solar_radii"] = solar_radii
        prepared["cme_distance_km"] = (
            solar_radii * 695700.0
        )

    prepared = prepared.dropna(
        subset=["time_hours"]
    ).sort_values("time_hours")

    return prepared.reset_index(drop=True)


# ============================================================
# 6. DIGITAL TWIN RESOURCE STANDARDIZATION
# ============================================================

def prepare_resources(dataframe):

    if dataframe is None or dataframe.empty:
        return None

    scenario_column = find_column(
        dataframe,
        ["scenario", "scenario_name"]
    )

    time_column = find_column(
        dataframe,
        ["time_hours", "time_h", "simulation_time_hours"]
    )

    if scenario_column is None or time_column is None:
        return None

    prepared = pd.DataFrame()

    prepared["scenario"] = (
        dataframe[scenario_column].astype(str)
    )

    prepared["time_hours"] = convert_numeric(
        dataframe,
        time_column
    )

    aliases = {
        "battery_energy_wh": [
            "battery_energy_wh",
            "remaining_energy_wh",
            "energy_wh",
            "battery_wh"
        ],
        "memory_used_mb": [
            "memory_used_mb",
            "memory_usage_mb",
            "used_memory_mb"
        ],
        "radiation_index": [
            "radiation_index",
            "radiation_exposure_index",
            "exposure_index"
        ],
        "temperature_c": [
            "temperature_c",
            "temperature",
            "spacecraft_temperature_c"
        ]
    }

    for standard_name, candidates in aliases.items():

        source_column = find_column(
            dataframe,
            candidates
        )

        if source_column is not None:
            prepared[standard_name] = convert_numeric(
                dataframe,
                source_column
            )

    prepared = prepared.dropna(
        subset=["time_hours"]
    ).sort_values(
        ["scenario", "time_hours"]
    )

    return prepared.reset_index(drop=True)


# ============================================================
# 7. RISK AND CONFIDENCE DATA STANDARDIZATION
# ============================================================

def prepare_risk(dataframe):

    if dataframe is None or dataframe.empty:
        return None

    prepared = dataframe.copy()

    score_column = find_column(
        prepared,
        ["risk_score", "hybrid_risk_score", "overall_risk_score"]
    )

    if score_column is not None:
        prepared["standardized_risk_score"] = convert_numeric(
            prepared,
            score_column
        )

    confidence_column = find_column(
        prepared,
        ["confidence_status", "confidence", "confidence_level"]
    )

    if confidence_column is not None:
        prepared["standardized_confidence"] = (
            prepared[confidence_column].astype(str).str.upper()
        )

    return prepared


def prepare_gate(dataframe):

    if dataframe is None or dataframe.empty:
        return None

    prepared = dataframe.copy()

    confidence_column = find_column(
        prepared,
        ["confidence_status", "confidence", "confidence_level"]
    )

    action_column = find_column(
        prepared,
        ["recommended_action", "action", "decision"]
    )

    if confidence_column is not None:
        prepared["standardized_confidence"] = (
            prepared[confidence_column].astype(str).str.upper()
        )

    if action_column is not None:
        prepared["standardized_action"] = (
            prepared[action_column].astype(str).str.upper()
        )

    return prepared


# ============================================================
# 8. PREPARE THE INTEGRATED DATA REGISTRY
# ============================================================

INTEGRATED = {
    "NOAA": prepare_noaa(RAW_DATA["NOAA"]),
    "DBM": prepare_dbm(RAW_DATA["DBM"]),
    "RESOURCES": prepare_resources(RAW_DATA["RESOURCES"]),
    "RISK": prepare_risk(RAW_DATA["RISK"]),
    "GATE": prepare_gate(RAW_DATA["GATE"])
}

INTEGRATED["VALIDATION"] = RAW_DATA["VALIDATION"]
INTEGRATED["SPACECRAFT"] = RAW_DATA["SPACECRAFT"]
INTEGRATED["TIMELINE"] = RAW_DATA["TIMELINE"]
INTEGRATED["HISTORY"] = RAW_DATA["HISTORY"]

# END OF PART 1
# Paste Part 2 directly below this line.

# ============================================================
# SOLARGUARD - DAY 51
# PYTHON MODULES INTEGRATION
# PART 2 OF 2
# Continues directly after Part 1.
# ============================================================


# ============================================================
# 9. MODULE INTEGRATION STATUS
# ============================================================

MODULE_DESCRIPTIONS = {
    "NOAA": "Space weather observations",
    "VALIDATION": "Data quality validation",
    "DBM": "CME propagation model",
    "SPACECRAFT": "Digital Twin spacecraft profile",
    "RESOURCES": "Spacecraft resource simulation",
    "RISK": "Hybrid risk assessment",
    "TIMELINE": "Historical space weather timeline",
    "GATE": "Decision Confidence Gate",
    "HISTORY": "Decision history"
}

status_rows = []

for module_name, raw_data in RAW_DATA.items():

    if module_name in INTEGRATED:
        prepared_data = INTEGRATED[module_name]
    else:
        prepared_data = None

    source_status = SOURCE_STATUS[module_name]

    if source_status != "LOADED":
        integration_status = source_status

    elif module_name in ["SPACECRAFT", "VALIDATION", "TIMELINE", "HISTORY"]:
        integration_status = "LOADED"

    elif prepared_data is None:
        integration_status = "SCHEMA_NOT_RECOGNIZED"

    elif isinstance(prepared_data, pd.DataFrame) and prepared_data.empty:
        integration_status = "EMPTY_AFTER_STANDARDIZATION"

    else:
        integration_status = "INTEGRATED"

    if isinstance(raw_data, pd.DataFrame):
        row_count = len(raw_data)
        column_count = len(raw_data.columns)
    elif isinstance(raw_data, dict):
        row_count = None
        column_count = len(raw_data)
    else:
        row_count = None
        column_count = None

    status_rows.append({
        "module": module_name,
        "description": MODULE_DESCRIPTIONS[module_name],
        "source_status": source_status,
        "integration_status": integration_status,
        "rows": row_count,
        "columns_or_keys": column_count
    })

integration_status_df = pd.DataFrame(status_rows)

integration_status_df.to_csv(
    OUTPUT_STATUS,
    index=False
)


# ============================================================
# 10. INTEGRATION SUMMARY
# ============================================================

summary_rows = []

for module_name, data in INTEGRATED.items():

    if isinstance(data, pd.DataFrame):
        summary_rows.append({
            "module": module_name,
            "available": not data.empty,
            "records": len(data),
            "fields": len(data.columns),
            "status": (
                "AVAILABLE" if not data.empty
                else "EMPTY"
            )
        })

    elif isinstance(data, dict):
        summary_rows.append({
            "module": module_name,
            "available": True,
            "records": None,
            "fields": len(data),
            "status": "AVAILABLE"
        })

    else:
        summary_rows.append({
            "module": module_name,
            "available": False,
            "records": 0,
            "fields": 0,
            "status": "UNAVAILABLE"
        })

integration_summary_df = pd.DataFrame(summary_rows)

integration_summary_df.to_csv(
    OUTPUT_SUMMARY,
    index=False
)

available_modules = int(
    integration_summary_df["available"].sum()
)

total_modules = len(integration_summary_df)

integration_percentage = (
    available_modules / total_modules * 100
    if total_modules > 0 else 0
)


# ============================================================
# 11. CROSS-MODULE CONSISTENCY CHECKS
# ============================================================

consistency_checks = []


def add_check(name, passed, details):
    consistency_checks.append({
        "check": name,
        "passed": bool(passed),
        "details": str(details)
    })


noaa_data = INTEGRATED["NOAA"]
dbm_data = INTEGRATED["DBM"]
resource_data = INTEGRATED["RESOURCES"]
risk_data = INTEGRATED["RISK"]
gate_data = INTEGRATED["GATE"]
spacecraft_data = INTEGRATED["SPACECRAFT"]


add_check(
    "NOAA data available",
    noaa_data is not None and not noaa_data.empty,
    "Standardized NOAA observations are available."
    if noaa_data is not None and not noaa_data.empty
    else "NOAA observations are unavailable or could not be standardized."
)

add_check(
    "DBM model available",
    dbm_data is not None and not dbm_data.empty,
    "Standardized DBM results are available."
    if dbm_data is not None and not dbm_data.empty
    else "DBM results are unavailable or could not be standardized."
)

add_check(
    "Digital Twin profile available",
    isinstance(spacecraft_data, dict),
    "Spacecraft profile JSON was loaded."
    if isinstance(spacecraft_data, dict)
    else "Spacecraft profile is unavailable."
)

add_check(
    "Resource simulation available",
    resource_data is not None and not resource_data.empty,
    "Resource simulation data are available."
    if resource_data is not None and not resource_data.empty
    else "Resource simulation data are unavailable or have an unsupported schema."
)

add_check(
    "Risk assessment available",
    risk_data is not None and not risk_data.empty,
    "Risk assessment records are available."
    if risk_data is not None and not risk_data.empty
    else "Risk assessment data are unavailable."
)

add_check(
    "Confidence Gate available",
    gate_data is not None and not gate_data.empty,
    "Confidence Gate records are available."
    if gate_data is not None and not gate_data.empty
    else "Confidence Gate records are unavailable."
)

consistency_df = pd.DataFrame(consistency_checks)


# ============================================================
# 12. INTEGRATION REPORT GENERATION
# ============================================================

report_lines = [
    "SOLARGUARD - DAY 51 MODULE INTEGRATION REPORT",
    "=" * 58,
    f"Generated UTC: {datetime.now(timezone.utc).isoformat()}",
    "",
    "INTEGRATION OVERVIEW",
    "-" * 58,
    f"Available modules: {available_modules}/{total_modules}",
    f"Availability percentage: {integration_percentage:.1f}%",
    "",
    "SOURCE STATUS",
    "-" * 58
]

for _, row in integration_status_df.iterrows():

    report_lines.append(
        f"{row['module']}: {row['integration_status']}"
    )

report_lines.extend([
    "",
    "CONSISTENCY CHECKS",
    "-" * 58
])

for _, row in consistency_df.iterrows():

    result = "PASS" if row["passed"] else "NOT AVAILABLE"

    report_lines.append(
        f"{row['check']}: {result}"
    )

    report_lines.append(
        f"Details: {row['details']}"
    )

report_lines.extend([
    "",
    "SCIENTIFIC AND TECHNICAL LIMITATIONS",
    "-" * 58,
    "1. This integration layer organizes existing module outputs.",
    "2. It does not independently validate the physical accuracy of the models.",
    "3. NOAA observations and DBM simulations are kept as separate datasets.",
    "4. Synthetic spacecraft scenarios are not real spacecraft telemetry.",
    "5. Confidence labels are evidence-sufficiency categories, not event probabilities.",
    "6. Missing or unsupported source files are not replaced with invented values.",
    "7. The dashboard does not control real spacecraft.",
    "",
    "END OF REPORT"
])

report_text = "\n".join(report_lines)

OUTPUT_REPORT.write_text(
    report_text,
    encoding="utf-8"
)


# ============================================================
# 13. DASHBOARD HEADER
# ============================================================

st.markdown(
    """
    <style>
    .stApp {
        background-color: #07111f;
        color: #e6edf7;
    }

    [data-testid="stSidebar"] {
        background-color: #0b1728;
    }

    .integration-panel {
        background-color: #102238;
        padding: 16px;
        border-radius: 10px;
        border: 1px solid #203d58;
        margin-bottom: 12px;
    }

    .integration-muted {
        color: #9fb3c8;
        font-size: 13px;
    }
    </style>
    """,
    unsafe_allow_html=True
)

st.title("SOLARGUARD")
st.subheader("Day 51 | Python Modules Integration")

st.caption(
    "Integrated research prototype | Read-only scientific dashboard"
)

st.markdown(
    f"**Integration availability:** {available_modules}/{total_modules} modules"
)


# ============================================================
# 14. TOP-LEVEL METRICS
# ============================================================

metric_columns = st.columns(4)

metric_columns[0].metric(
    "Available Modules",
    f"{available_modules}/{total_modules}"
)

metric_columns[1].metric(
    "Integration Availability",
    f"{integration_percentage:.1f}%"
)

metric_columns[2].metric(
    "NOAA Records",
    len(noaa_data) if noaa_data is not None else 0
)

metric_columns[3].metric(
    "DBM Records",
    len(dbm_data) if dbm_data is not None else 0
)


# ============================================================
# 15. DASHBOARD NAVIGATION
# ============================================================

selected_page = st.sidebar.radio(
    "Integration Navigation",
    [
        "Integration Overview",
        "Space Weather",
        "CME Model",
        "Digital Twin",
        "Risk and Confidence",
        "Module Status",
        "Integration Report"
    ]
)


# ============================================================
# 16. INTEGRATION OVERVIEW
# ============================================================

if selected_page == "Integration Overview":

    st.header("System Integration Overview")

    st.markdown(
        "The following modules are organized through a shared "
        "data integration layer."
    )

    st.dataframe(
        integration_summary_df,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Module Availability")

    availability_chart = px.bar(
        integration_summary_df,
        x="module",
        y="records",
        color="status",
        title="Available Records by Module"
    )

    st.plotly_chart(
        availability_chart,
        use_container_width=True
    )

    st.info(
        "Record counts describe loaded files. They do not measure "
        "scientific accuracy or model performance."
    )


# ============================================================
# 17. SPACE WEATHER
# ============================================================

elif selected_page == "Space Weather":

    st.header("Space Weather Data")

    if noaa_data is None or noaa_data.empty:

        st.warning(
            "NOAA data are unavailable or could not be standardized."
        )

    else:

        if "solar_wind_speed_km_s" in noaa_data.columns:

            valid_speed = noaa_data.dropna(
                subset=["solar_wind_speed_km_s"]
            )

            if not valid_speed.empty:

                st.metric(
                    "Latest Available Solar Wind Speed",
                    f"{valid_speed.iloc[-1]['solar_wind_speed_km_s']:.1f} km/s"
                )

                speed_chart = px.line(
                    valid_speed,
                    x="timestamp",
                    y="solar_wind_speed_km_s",
                    title="Solar Wind Speed"
                )

                st.plotly_chart(
                    speed_chart,
                    use_container_width=True
                )

        if "imf_bz_nt" in noaa_data.columns:

            valid_bz = noaa_data.dropna(
                subset=["imf_bz_nt"]
            )

            if not valid_bz.empty:

                bz_chart = px.line(
                    valid_bz,
                    x="timestamp",
                    y="imf_bz_nt",
                    title="IMF Bz"
                )

                st.plotly_chart(
                    bz_chart,
                    use_container_width=True
                )

        st.dataframe(
            noaa_data.tail(100),
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# 18. CME MODEL
# ============================================================

elif selected_page == "CME Model":

    st.header("Drag-Based Model Results")

    if dbm_data is None or dbm_data.empty:

        st.warning(
            "DBM results are unavailable."
        )

    else:

        if "cme_velocity_km_s" in dbm_data.columns:

            velocity_chart = px.line(
                dbm_data,
                x="time_hours",
                y="cme_velocity_km_s",
                title="CME Velocity Simulation"
            )

            st.plotly_chart(
                velocity_chart,
                use_container_width=True
            )

        if "cme_distance_km" in dbm_data.columns:

            distance_chart = px.line(
                dbm_data,
                x="time_hours",
                y="cme_distance_km",
                title="CME Distance Simulation"
            )

            st.plotly_chart(
                distance_chart,
                use_container_width=True
            )

        st.dataframe(
            dbm_data,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "DBM output is a model simulation, not a confirmed live CME forecast."
        )


# ============================================================
# 19. DIGITAL TWIN
# ============================================================

elif selected_page == "Digital Twin":

    st.header("Spacecraft Digital Twin")

    if isinstance(spacecraft_data, dict):

        st.subheader("Spacecraft Profile")

        st.json(spacecraft_data)

    else:

        st.warning(
            "Spacecraft profile is unavailable."
        )

    if resource_data is not None and not resource_data.empty:

        st.subheader("Resource Simulation")

        scenarios = sorted(
            resource_data["scenario"].dropna().unique().tolist()
        )

        if scenarios:

            selected_scenario = st.selectbox(
                "Select Simulation Scenario",
                scenarios
            )

            scenario_data = resource_data[
                resource_data["scenario"] == selected_scenario
            ].copy()

            if "battery_energy_wh" in scenario_data.columns:

                battery_chart = px.line(
                    scenario_data,
                    x="time_hours",
                    y="battery_energy_wh",
                    title="Simulated Battery Energy"
                )

                st.plotly_chart(
                    battery_chart,
                    use_container_width=True
                )

            if "memory_used_mb" in scenario_data.columns:

                memory_chart = px.line(
                    scenario_data,
                    x="time_hours",
                    y="memory_used_mb",
                    title="Simulated Memory Usage"
                )

                st.plotly_chart(
                    memory_chart,
                    use_container_width=True
                )

            if "radiation_index" in scenario_data.columns:

                radiation_chart = px.line(
                    scenario_data,
                    x="time_hours",
                    y="radiation_index",
                    title="Simulated Radiation Exposure Index"
                )

                st.plotly_chart(
                    radiation_chart,
                    use_container_width=True
                )

            st.dataframe(
                scenario_data,
                use_container_width=True,
                hide_index=True
            )

    else:

        st.warning(
            "Resource simulation data are unavailable."
        )

    st.info(
        "This is a simulation-based Digital Twin prototype. "
        "It does not display live spacecraft telemetry."
    )


# ============================================================
# 20. RISK AND CONFIDENCE
# ============================================================

elif selected_page == "Risk and Confidence":

    st.header("Risk Assessment")

    if risk_data is not None and not risk_data.empty:

        if "standardized_risk_score" in risk_data.columns:

            risk_chart = px.line(
                risk_data,
                y="standardized_risk_score",
                title="Available Risk Scores"
            )

            st.plotly_chart(
                risk_chart,
                use_container_width=True
            )

        st.dataframe(
            risk_data,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.warning(
            "Risk assessment data are unavailable."
        )

    st.divider()

    st.header("Decision Confidence Gate")

    if gate_data is not None and not gate_data.empty:

        st.dataframe(
            gate_data,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.warning(
            "Confidence Gate records are unavailable."
        )

    st.caption(
        "Confidence labels represent evidence sufficiency, "
        "not the probability of a space weather event."
    )


# ============================================================
# 21. MODULE STATUS
# ============================================================

elif selected_page == "Module Status":

    st.header("Module Integration Status")

    st.dataframe(
        integration_status_df,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Consistency Checks")

    st.dataframe(
        consistency_df,
        use_container_width=True,
        hide_index=True
    )

    passed_checks = int(
        consistency_df["passed"].sum()
    )

    total_checks = len(consistency_df)

    st.metric(
        "Available Integration Checks",
        f"{passed_checks}/{total_checks}"
    )

    st.caption(
        "A passed availability check confirms that data were loaded. "
        "It does not establish scientific validity."
    )


# ============================================================
# 22. INTEGRATION REPORT
# ============================================================

elif selected_page == "Integration Report":

    st.header("Day 51 Integration Report")

    st.text(report_text)

    st.download_button(
        label="Download Integration Report",
        data=report_text,
        file_name="day51_module_integration_report_2.txt",
        mime="text/plain"
    )

    st.download_button(
        label="Download Module Status CSV",
        data=integration_status_df.to_csv(index=False),
        file_name="day51_module_integration_status_2.csv",
        mime="text/csv"
    )

    st.download_button(
        label="Download Integration Summary CSV",
        data=integration_summary_df.to_csv(index=False),
        file_name="day51_module_integration_summary_2.csv",
        mime="text/csv"
    )


# ============================================================
# 23. FOOTER
# ============================================================

st.divider()

st.caption(
    "SolarGuard Research Prototype | Day 51 | "
    "Read-only integration | No real spacecraft control"
)

st.caption(
    f"Last report generation: "
    f"{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"
)