# ============================================================
# DAY 48 - DIGITAL TWIN AND SPACECRAFT RESOURCE PANELS
# CORRECTED VERSION - PART 1 OF 2
# File: day48_digital_twin_panels.py
# ============================================================

from pathlib import Path
from datetime import datetime, timezone
import json

import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go


# ------------------------------------------------------------
# 1. CONFIGURATION
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

PROFILE_FILE = OUTPUT_DIR / "day37_spacecraft_profile_2.json"
RESOURCE_FILE = OUTPUT_DIR / "day38_resource_simulation_2.csv"
SUMMARY_FILE = OUTPUT_DIR / "day38_resource_summary_2.csv"

SOLAR_RADIUS_KM = 695700.0

st.set_page_config(
    page_title="SolarGuard | Digital Twin",
    page_icon="🛰️",
    layout="wide"
)


# ------------------------------------------------------------
# 2. DASHBOARD STYLE
# ------------------------------------------------------------

st.markdown("""
<style>
    .stApp {
        background-color: #07111f;
        color: #e6edf7;
    }

    [data-testid="stSidebar"] {
        background-color: #0b1728;
    }

    .main-title {
        color: #eaf4ff;
        font-size: 30px;
        font-weight: 700;
        margin-bottom: 2px;
    }

    .subtitle {
        color: #91a9c3;
        font-size: 13px;
        margin-bottom: 18px;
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
        margin-bottom: 8px;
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
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------
# 3. FILE LOADING
# ------------------------------------------------------------

def load_json(path):
    if not path.exists():
        return None, f"File not found: {path.name}"

    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            return None, "JSON root must be an object"

        return data, "Loaded"

    except Exception as error:
        return None, f"JSON read error: {error}"


def load_csv(path):
    if not path.exists():
        return None, f"File not found: {path.name}"

    try:
        dataframe = pd.read_csv(path)

        if dataframe.empty:
            return None, "CSV file is empty"

        return dataframe, "Loaded"

    except Exception as error:
        return None, f"CSV read error: {error}"


profile, profile_status = load_json(PROFILE_FILE)
resource_data, resource_status = load_csv(RESOURCE_FILE)
summary_data, summary_status = load_csv(SUMMARY_FILE)


# ------------------------------------------------------------
# 4. GENERAL DATA HELPERS
# ------------------------------------------------------------

def find_key(dictionary, candidates):
    if not isinstance(dictionary, dict):
        return None

    lookup = {
        str(key).strip().lower(): key
        for key in dictionary.keys()
    }

    for candidate in candidates:
        key = lookup.get(candidate.strip().lower())

        if key is not None:
            return key

    return None


def get_value(dictionary, candidates, default=None):
    key = find_key(dictionary, candidates)

    if key is None:
        return default

    return dictionary[key]


def find_column(dataframe, candidates):
    if dataframe is None:
        return None

    lookup = {
        str(column).strip().lower(): column
        for column in dataframe.columns
    }

    for candidate in candidates:
        column = lookup.get(candidate.strip().lower())

        if column is not None:
            return column

    return None


def get_numeric_profile_value(section, candidates):
    value = get_value(section, candidates)

    try:
        number = float(value)

        if np.isfinite(number):
            return number

    except (TypeError, ValueError):
        pass

    return None


def safe_percentage(numerator, denominator):
    if numerator is None or denominator is None:
        return None

    if denominator <= 0:
        return None

    return float(np.clip(numerator / denominator * 100.0, 0, 100))


def display_value(value, unit="", decimals=1):
    if value is None:
        return "N/A"

    try:
        number = float(value)

        if not np.isfinite(number):
            return "N/A"

        return f"{number:,.{decimals}f}{unit}"

    except (TypeError, ValueError):
        return "N/A"


# ------------------------------------------------------------
# 5. EXTRACT DIGITAL TWIN PROFILE
# ------------------------------------------------------------

def extract_profile_sections(data):
    if not isinstance(data, dict):
        return {}

    sections = {}

    expected_sections = [
        "power_system",
        "communication_system",
        "onboard_computer",
        "radiation_monitoring",
        "thermal_system",
        "initial_status"
    ]

    for section_name in expected_sections:
        key = find_key(data, [section_name])

        if key is not None and isinstance(data[key], dict):
            sections[section_name] = data[key]

    return sections


profile_sections = extract_profile_sections(profile)

power_profile = profile_sections.get("power_system", {})
communication_profile = profile_sections.get(
    "communication_system", {}
)
computer_profile = profile_sections.get("onboard_computer", {})
radiation_profile = profile_sections.get(
    "radiation_monitoring", {}
)
thermal_profile = profile_sections.get("thermal_system", {})


# ------------------------------------------------------------
# 6. EXTRACT INITIAL PROFILE VALUES
# ------------------------------------------------------------

battery_capacity = get_numeric_profile_value(
    power_profile,
    ["battery_capacity_wh", "capacity_wh", "battery_capacity"]
)

initial_energy = get_numeric_profile_value(
    power_profile,
    ["initial_energy_wh", "initial_energy", "energy_wh"]
)

solar_generation = get_numeric_profile_value(
    power_profile,
    ["solar_generation_w", "solar_generation", "generation_w"]
)

nominal_consumption = get_numeric_profile_value(
    power_profile,
    ["nominal_consumption_w", "nominal_consumption", "consumption_w"]
)

protective_consumption = get_numeric_profile_value(
    power_profile,
    ["protective_consumption_w", "protective_consumption"]
)

total_memory = get_numeric_profile_value(
    computer_profile,
    [
        "total_memory_mb",
        "memory_capacity_mb",
        "total_memory"
    ]
)

initial_memory = get_numeric_profile_value(
    computer_profile,
    [
        "initial_memory_mb",
        "initial_memory",
        "memory_used_mb",
        "memory_usage_mb"
    ]
)

initial_cpu = get_numeric_profile_value(
    computer_profile,
    [
        "initial_cpu_load_percent",
        "initial_cpu_load",
        "cpu_load_percent"
    ]
)

initial_radiation = get_numeric_profile_value(
    radiation_profile,
    ["initial_exposure_index", "exposure_index", "radiation_index"]
)

radiation_warning = get_numeric_profile_value(
    radiation_profile,
    ["warning_threshold", "warning_limit"]
)

radiation_critical = get_numeric_profile_value(
    radiation_profile,
    ["critical_threshold", "critical_limit"]
)

nominal_temperature = get_numeric_profile_value(
    thermal_profile,
    ["nominal_temperature_c", "nominal_temperature", "temperature_c"]
)

minimum_temperature = get_numeric_profile_value(
    thermal_profile,
    ["minimum_temperature_c", "min_temperature_c", "minimum_temperature"]
)

maximum_temperature = get_numeric_profile_value(
    thermal_profile,
    ["maximum_temperature_c", "max_temperature_c", "maximum_temperature"]
)


# ------------------------------------------------------------
# 7. NORMALIZE RESOURCE SIMULATION DATA
# ------------------------------------------------------------

def prepare_resource_data(dataframe):
    if dataframe is None:
        return None, "Resource simulation data unavailable"

    scenario_column = find_column(
        dataframe,
        ["scenario", "scenario_name", "case"]
    )

    time_column = find_column(
        dataframe,
        ["time_hours", "time_h", "simulation_time_hours"]
    )

    if scenario_column is None or time_column is None:
        return None, "Scenario or time column is missing"

    prepared = dataframe.copy()

    prepared["scenario_label"] = (
        prepared[scenario_column].astype(str).str.upper()
    )

    prepared["time_hours_normalized"] = pd.to_numeric(
        prepared[time_column],
        errors="coerce"
    )

    numeric_candidates = {
        "battery_energy_wh": [
            "battery_energy_wh",
            "remaining_energy_wh",
            "energy_wh",
            "battery_energy"
        ],
        "battery_remaining_percent": [
            "battery_remaining_percent",
            "battery_level_percent",
            "remaining_battery_percent"
        ],
        "memory_used_mb": [
            "memory_usage_mb",
            "memory_used_mb",
            "used_memory_mb",
            "memory_mb",
            "memory_used"
        ],
        "memory_usage_percent": [
            "memory_usage_percent",
            "memory_used_percent",
            "memory_utilization_percent"
        ],
        "radiation_index": [
            "radiation_exposure_index",
            "radiation_index",
            "exposure_index"
        ],
        "temperature_c": [
            "temperature_c",
            "spacecraft_temperature_c",
            "thermal_temperature_c"
        ],
        "cpu_load_percent": [
            "cpu_load_percent",
            "cpu_load",
            "processor_load_percent"
        ]
    }

    for normalized_name, candidates in numeric_candidates.items():
        source_column = find_column(prepared, candidates)

        if source_column is not None:
            prepared[normalized_name] = pd.to_numeric(
                prepared[source_column],
                errors="coerce"
            )

    prepared = prepared.dropna(
        subset=["time_hours_normalized"]
    )

    prepared = prepared.sort_values(
        ["scenario_label", "time_hours_normalized"]
    )

    if prepared.empty:
        return None, "No valid resource simulation records"

    return prepared, "Loaded"


resource_prepared, resource_prepare_status = prepare_resource_data(
    resource_data
)


# ------------------------------------------------------------
# 8. RECOVER INITIAL VALUES FROM SIMULATION
# ------------------------------------------------------------

def first_scenario_value(dataframe, column, preferred="NOMINAL"):
    if dataframe is None or column not in dataframe.columns:
        return None

    preferred_data = dataframe[
        dataframe["scenario_label"] == preferred
    ]

    if preferred_data.empty:
        preferred_data = dataframe

    preferred_data = preferred_data.sort_values(
        "time_hours_normalized"
    )

    values = preferred_data[column].dropna()

    if values.empty:
        return None

    return float(values.iloc[0])


def recover_profile_value(current_value, dataframe, column):
    if current_value is not None:
        return current_value

    return first_scenario_value(dataframe, column)


initial_memory = recover_profile_value(
    initial_memory,
    resource_prepared,
    "memory_used_mb"
)

initial_cpu = recover_profile_value(
    initial_cpu,
    resource_prepared,
    "cpu_load_percent"
)

initial_radiation = recover_profile_value(
    initial_radiation,
    resource_prepared,
    "radiation_index"
)

if initial_energy is None:
    initial_energy = recover_profile_value(
        None,
        resource_prepared,
        "battery_energy_wh"
    )


# ------------------------------------------------------------
# 9. RESOURCE SUMMARY AND CHART STYLE
# ------------------------------------------------------------

def create_resource_summary(dataframe):
    if dataframe is None:
        return None

    metric_columns = [
        column
        for column in [
            "battery_energy_wh",
            "battery_remaining_percent",
            "memory_used_mb",
            "memory_usage_percent",
            "radiation_index",
            "temperature_c",
            "cpu_load_percent"
        ]
        if column in dataframe.columns
    ]

    if not metric_columns:
        return None

    summary_rows = []

    for scenario_name, group in dataframe.groupby("scenario_label"):
        group = group.sort_values("time_hours_normalized")

        row = {
            "Scenario": scenario_name,
            "Records": len(group),
            "Duration (hours)": group[
                "time_hours_normalized"
            ].max()
        }

        for column in metric_columns:
            valid_values = group[column].dropna()

            if valid_values.empty:
                continue

            row[f"{column} - Initial"] = valid_values.iloc[0]
            row[f"{column} - Final"] = valid_values.iloc[-1]
            row[f"{column} - Minimum"] = valid_values.min()
            row[f"{column} - Maximum"] = valid_values.max()

        summary_rows.append(row)

    if not summary_rows:
        return None

    return pd.DataFrame(summary_rows)


calculated_summary = create_resource_summary(resource_prepared)


def style_figure(figure, title, y_title):
    figure.update_layout(
        title=title,
        template="plotly_dark",
        paper_bgcolor="#101f33",
        plot_bgcolor="#101f33",
        font=dict(color="#dce8f5", family="Arial"),
        margin=dict(l=35, r=20, t=55, b=35),
        height=330,
        xaxis_title="Simulation Time (hours)",
        yaxis_title=y_title,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )

    return figure

# ============================================================
# DAY 48 - DIGITAL TWIN AND SPACECRAFT RESOURCE PANELS
# CORRECTED VERSION - PART 2 OF 2
# Continue directly after Part 1.
# ============================================================


# ------------------------------------------------------------
# 10. 3D SPACECRAFT GEOMETRY
# ------------------------------------------------------------

def add_box(
    figure,
    center,
    dimensions,
    color,
    name,
    opacity=1.0
):
    cx, cy, cz = center
    dx, dy, dz = dimensions

    x = [
        cx - dx / 2, cx + dx / 2,
        cx + dx / 2, cx - dx / 2,
        cx - dx / 2, cx + dx / 2,
        cx + dx / 2, cx - dx / 2
    ]

    y = [
        cy - dy / 2, cy - dy / 2,
        cy + dy / 2, cy + dy / 2,
        cy - dy / 2, cy - dy / 2,
        cy + dy / 2, cy + dy / 2
    ]

    z = [
        cz - dz / 2, cz - dz / 2,
        cz - dz / 2, cz - dz / 2,
        cz + dz / 2, cz + dz / 2,
        cz + dz / 2, cz + dz / 2
    ]

    i = [0, 0, 4, 4, 0, 0, 1, 1, 2, 2, 3, 3]
    j = [1, 2, 5, 6, 1, 5, 2, 6, 3, 7, 0, 4]
    k = [2, 3, 6, 7, 5, 4, 6, 5, 7, 6, 4, 7]

    figure.add_trace(
        go.Mesh3d(
            x=x,
            y=y,
            z=z,
            i=i,
            j=j,
            k=k,
            color=color,
            opacity=opacity,
            name=name,
            flatshading=True,
            hovertemplate=f"{name}<extra></extra>"
        )
    )


def create_spacecraft_figure():
    figure = go.Figure()

    # Central spacecraft bus.
    add_box(
        figure,
        center=(0, 0, 0),
        dimensions=(1.1, 1.1, 1.7),
        color="#9aaec4",
        name="Spacecraft Bus"
    )

    # Left and right solar panel wings.
    add_box(
        figure,
        center=(-2.0, 0, 0),
        dimensions=(2.7, 0.12, 1.15),
        color="#287ec2",
        name="Left Solar Panel"
    )

    add_box(
        figure,
        center=(2.0, 0, 0),
        dimensions=(2.7, 0.12, 1.15),
        color="#287ec2",
        name="Right Solar Panel"
    )

    # Panel grid lines.
    for panel_center in [-2.0, 2.0]:
        for offset in [-1.0, -0.5, 0.0, 0.5, 1.0]:
            figure.add_trace(
                go.Scatter3d(
                    x=[
                        panel_center + offset,
                        panel_center + offset
                    ],
                    y=[-0.07, 0.07],
                    z=[-0.55, 0.55],
                    mode="lines",
                    line=dict(
                        color="#8fdcff",
                        width=2
                    ),
                    showlegend=False,
                    hoverinfo="skip"
                )
            )

    # Communication antenna mast.
    figure.add_trace(
        go.Scatter3d(
            x=[0, 0, 0],
            y=[0, 0, 0],
            z=[0.8, 1.7, 2.0],
            mode="lines",
            line=dict(
                color="#e5b66b",
                width=7
            ),
            name="Antenna Mast"
        )
    )

    # Antenna dish.
    figure.add_trace(
        go.Scatter3d(
            x=[-0.35, 0.35, 0.0],
            y=[0.0, 0.0, 0.0],
            z=[2.0, 2.0, 2.25],
            mode="lines+markers",
            line=dict(
                color="#f0d39a",
                width=5
            ),
            marker=dict(size=4),
            name="Communication Antenna"
        )
    )

    # Orientation axis.
    figure.add_trace(
        go.Scatter3d(
            x=[0, 0],
            y=[0, 0],
            z=[-1.0, -1.8],
            mode="lines",
            line=dict(
                color="#55d5c2",
                width=5
            ),
            name="Lower Instrument Axis"
        )
    )

    figure.update_layout(
        title="Schematic Spacecraft Model",
        template="plotly_dark",
        paper_bgcolor="#101f33",
        plot_bgcolor="#101f33",
        font=dict(color="#dce8f5"),
        height=390,
        margin=dict(l=0, r=0, t=50, b=0),
        scene=dict(
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            zaxis=dict(visible=False),
            bgcolor="#101f33",
            aspectmode="data",
            camera=dict(
                eye=dict(x=1.7, y=1.7, z=1.2)
            )
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=0,
            xanchor="center",
            x=0.5
        )
    )

    return figure


# ------------------------------------------------------------
# 11. SIDEBAR AND PAGE HEADER
# ------------------------------------------------------------

with st.sidebar:
    st.markdown("## SOLARGUARD")
    st.caption("SPACE WEATHER INTELLIGENCE")

    st.divider()

    st.markdown("### DIGITAL TWIN")
    st.markdown("Spacecraft Overview")
    st.markdown("Power System")
    st.markdown("Onboard Computer")
    st.markdown("Radiation Monitoring")
    st.markdown("Thermal System")
    st.markdown("Resource Simulation")

    st.divider()

    st.markdown("### DATA STATUS")

    st.write(
        "Spacecraft profile:",
        "AVAILABLE" if profile is not None else "UNAVAILABLE"
    )

    st.write(
        "Resource simulation:",
        "AVAILABLE" if resource_prepared is not None else "UNAVAILABLE"
    )

    st.caption("Hypothetical spacecraft | Simulation only")


st.markdown(
    '<div class="main-title">SPACECRAFT DIGITAL TWIN</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Simulation-based spacecraft architecture and resource monitoring'
    '</div>',
    unsafe_allow_html=True
)

st.caption(
    datetime.now(timezone.utc).strftime(
        "Dashboard refresh: %Y-%m-%d %H:%M:%S UTC"
    )
)

st.info(
    "This is a simulation-based Digital Twin prototype. "
    "It does not represent live telemetry from a real spacecraft."
)


# ------------------------------------------------------------
# 12. SPACECRAFT OVERVIEW
# ------------------------------------------------------------

st.markdown("## Spacecraft Overview")

overview_left, overview_right = st.columns([1.2, 1])

with overview_left:
    spacecraft_figure = create_spacecraft_figure()

    st.plotly_chart(
        spacecraft_figure,
        width="stretch"
    )

    st.caption(
        "Illustrative spacecraft geometry. "
        "Not a dimensionally accurate model of a real satellite."
    )

with overview_right:
    st.markdown(
        '<div class="panel">'
        '<div class="panel-title">Spacecraft Configuration</div>',
        unsafe_allow_html=True
    )

    st.write("**Model type:** Hypothetical spacecraft profile")
    st.write("**Power subsystem:** Configured")
    st.write("**Communication subsystem:** Configured")
    st.write("**Onboard computer:** Configured")
    st.write("**Radiation monitoring:** Configured")
    st.write("**Thermal subsystem:** Profile parameters available")

    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(
        '<div class="panel">'
        '<div class="panel-title">Simulation Coverage</div>',
        unsafe_allow_html=True
    )

    st.write("**Energy:** SIMULATED")
    st.write("**Memory:** SIMULATED")
    st.write("**Radiation:** SIMULATED")
    st.write("**Temperature:** PROFILE ONLY")

    st.markdown("</div>", unsafe_allow_html=True)


# ------------------------------------------------------------
# 13. POWER SYSTEM
# ------------------------------------------------------------

st.divider()
st.markdown("## Power System")

power_col_1, power_col_2, power_col_3, power_col_4 = st.columns(4)

initial_energy_percentage = safe_percentage(
    initial_energy,
    battery_capacity
)

with power_col_1:
    st.metric(
        "Battery Capacity",
        display_value(battery_capacity, " Wh", 0)
    )

with power_col_2:
    st.metric(
        "Initial Energy",
        display_value(initial_energy, " Wh", 0)
    )

with power_col_3:
    st.metric(
        "Solar Generation",
        display_value(solar_generation, " W", 1)
    )

with power_col_4:
    st.metric(
        "Nominal Consumption",
        display_value(nominal_consumption, " W", 1)
    )

if initial_energy_percentage is not None:
    st.write(
        f"Initial battery level: {initial_energy_percentage:.1f}%"
    )

    st.progress(
        int(round(initial_energy_percentage))
    )

if protective_consumption is not None:
    st.caption(
        f"Configured protective-mode consumption: "
        f"{protective_consumption:.1f} W"
    )

if resource_prepared is not None and "battery_energy_wh" in resource_prepared.columns:
    power_figure = go.Figure()

    for scenario_name in resource_prepared["scenario_label"].unique():
        subset = resource_prepared[
            resource_prepared["scenario_label"] == scenario_name
        ].dropna(subset=["battery_energy_wh"])

        if not subset.empty:
            power_figure.add_trace(
                go.Scatter(
                    x=subset["time_hours_normalized"],
                    y=subset["battery_energy_wh"],
                    mode="lines",
                    name=scenario_name
                )
            )

    power_figure = style_figure(
        power_figure,
        "Battery Energy Across Scenarios",
        "Energy (Wh)"
    )

    st.plotly_chart(power_figure, width="stretch")

else:
    st.info("Battery simulation values are unavailable.")


# ------------------------------------------------------------
# 14. ONBOARD COMPUTER
# ------------------------------------------------------------

st.divider()
st.markdown("## Onboard Computer")

memory_percentage = safe_percentage(
    initial_memory,
    total_memory
)

available_memory = None

if total_memory is not None and initial_memory is not None:
    available_memory = max(total_memory - initial_memory, 0)

computer_col_1, computer_col_2, computer_col_3 = st.columns(3)

with computer_col_1:
    st.metric(
        "Total Memory",
        display_value(total_memory, " MB", 0)
    )

with computer_col_2:
    st.metric(
        "Initial Memory Used",
        display_value(initial_memory, " MB", 0)
    )

with computer_col_3:
    st.metric(
        "Available Memory",
        display_value(available_memory, " MB", 0)
    )

if memory_percentage is not None:
    st.write(
        f"Initial memory utilization: {memory_percentage:.1f}%"
    )

    st.progress(
        int(round(memory_percentage))
    )

st.metric(
    "Initial CPU Load",
    display_value(initial_cpu, "%", 1)
)

if resource_prepared is not None and "memory_used_mb" in resource_prepared.columns:
    memory_figure = go.Figure()

    for scenario_name in resource_prepared["scenario_label"].unique():
        subset = resource_prepared[
            resource_prepared["scenario_label"] == scenario_name
        ].dropna(subset=["memory_used_mb"])

        if not subset.empty:
            memory_figure.add_trace(
                go.Scatter(
                    x=subset["time_hours_normalized"],
                    y=subset["memory_used_mb"],
                    mode="lines",
                    name=scenario_name
                )
            )

    memory_figure = style_figure(
        memory_figure,
        "Memory Usage Across Scenarios",
        "Memory Used (MB)"
    )

    st.plotly_chart(memory_figure, width="stretch")

else:
    st.info("Memory simulation values are unavailable.")

if (
    resource_prepared is not None
    and "memory_usage_percent" in resource_prepared.columns
):
    percentage_figure = go.Figure()

    for scenario_name in resource_prepared["scenario_label"].unique():
        subset = resource_prepared[
            resource_prepared["scenario_label"] == scenario_name
        ].dropna(subset=["memory_usage_percent"])

        if not subset.empty:
            percentage_figure.add_trace(
                go.Scatter(
                    x=subset["time_hours_normalized"],
                    y=subset["memory_usage_percent"],
                    mode="lines",
                    name=scenario_name
                )
            )

    percentage_figure = style_figure(
        percentage_figure,
        "Memory Utilization Across Scenarios",
        "Memory Usage (%)"
    )

    st.plotly_chart(
        percentage_figure,
        width="stretch"
    )


# ------------------------------------------------------------
# 15. RADIATION MONITORING
# ------------------------------------------------------------

st.divider()
st.markdown("## Radiation Monitoring")

radiation_col_1, radiation_col_2, radiation_col_3 = st.columns(3)

with radiation_col_1:
    st.metric(
        "Initial Exposure Index",
        display_value(initial_radiation, decimals=3)
    )

with radiation_col_2:
    st.metric(
        "Warning Threshold",
        display_value(radiation_warning, decimals=3)
    )

with radiation_col_3:
    st.metric(
        "Critical Threshold",
        display_value(radiation_critical, decimals=3)
    )

if resource_prepared is not None and "radiation_index" in resource_prepared.columns:
    radiation_figure = go.Figure()

    for scenario_name in resource_prepared["scenario_label"].unique():
        subset = resource_prepared[
            resource_prepared["scenario_label"] == scenario_name
        ].dropna(subset=["radiation_index"])

        if not subset.empty:
            radiation_figure.add_trace(
                go.Scatter(
                    x=subset["time_hours_normalized"],
                    y=subset["radiation_index"],
                    mode="lines",
                    name=scenario_name
                )
            )

    if radiation_warning is not None:
        radiation_figure.add_hline(
            y=radiation_warning,
            line_dash="dash",
            annotation_text="Warning threshold"
        )

    if radiation_critical is not None:
        radiation_figure.add_hline(
            y=radiation_critical,
            line_dash="dot",
            annotation_text="Critical threshold"
        )

    radiation_figure = style_figure(
        radiation_figure,
        "Radiation Exposure Index",
        "Normalized Index"
    )

    st.plotly_chart(radiation_figure, width="stretch")

else:
    st.info("Radiation simulation values are unavailable.")

st.caption(
    "The radiation index is a normalized simulation variable, "
    "not a physical radiation dose measurement."
)


# ------------------------------------------------------------
# 16. THERMAL SYSTEM
# ------------------------------------------------------------

st.divider()
st.markdown("## Thermal System")

thermal_col_1, thermal_col_2, thermal_col_3 = st.columns(3)

with thermal_col_1:
    st.metric(
        "Nominal Profile Temperature",
        display_value(nominal_temperature, " °C", 1)
    )

with thermal_col_2:
    st.metric(
        "Minimum Configured Temperature",
        display_value(minimum_temperature, " °C", 1)
    )

with thermal_col_3:
    st.metric(
        "Maximum Configured Temperature",
        display_value(maximum_temperature, " °C", 1)
    )

if resource_prepared is not None and "temperature_c" in resource_prepared.columns:
    thermal_figure = go.Figure()

    for scenario_name in resource_prepared["scenario_label"].unique():
        subset = resource_prepared[
            resource_prepared["scenario_label"] == scenario_name
        ].dropna(subset=["temperature_c"])

        if not subset.empty:
            thermal_figure.add_trace(
                go.Scatter(
                    x=subset["time_hours_normalized"],
                    y=subset["temperature_c"],
                    mode="lines",
                    name=scenario_name
                )
            )

    thermal_figure = style_figure(
        thermal_figure,
        "Simulated Thermal Evolution",
        "Temperature (°C)"
    )

    st.plotly_chart(thermal_figure, width="stretch")

else:
    st.info(
        "Thermal evolution is not simulated in the current Day 38 dataset. "
        "The temperature values above come from the configured profile only."
    )


# ------------------------------------------------------------
# 17. RESOURCE SIMULATION COMPARISON
# ------------------------------------------------------------

st.divider()
st.markdown("## Resource Simulation Comparison")

if resource_prepared is None:
    st.warning(resource_prepare_status)

else:
    available_scenarios = sorted(
        resource_prepared["scenario_label"].dropna().unique()
    )

    selected_scenario = st.selectbox(
        "Select simulation scenario",
        available_scenarios
    )

    selected_data = resource_prepared[
        resource_prepared["scenario_label"] == selected_scenario
    ].copy()

    selected_data = selected_data.sort_values(
        "time_hours_normalized"
    )

    st.markdown(f"### {selected_scenario} Scenario")

    st.dataframe(
        selected_data,
        width="stretch",
        hide_index=True
    )

    if calculated_summary is not None:
        st.markdown("### Scenario Summary")

        st.dataframe(
            calculated_summary,
            width="stretch",
            hide_index=True
        )


# ------------------------------------------------------------
# 18. CONFIGURATION AND DATA INSPECTION
# ------------------------------------------------------------

st.divider()
st.markdown("## Configuration and Dataset Inspection")

with st.expander("View spacecraft profile JSON"):
    if profile is not None:
        st.json(profile)
    else:
        st.warning(profile_status)

with st.expander("View Day 38 resource dataset columns"):
    if resource_data is not None:
        st.write(list(resource_data.columns))
    else:
        st.warning(resource_status)

with st.expander("View original Day 38 summary file"):
    if summary_data is not None:
        st.dataframe(
            summary_data,
            width="stretch",
            hide_index=True
        )
    else:
        st.info(summary_status)


# ------------------------------------------------------------
# 19. EXPORT DIGITAL TWIN SNAPSHOT
# ------------------------------------------------------------

if st.button("EXPORT DIGITAL TWIN SNAPSHOT", type="primary"):
    export_rows = [
        {"metric": "battery_capacity_wh", "value": battery_capacity},
        {"metric": "initial_energy_wh", "value": initial_energy},
        {"metric": "solar_generation_w", "value": solar_generation},
        {"metric": "nominal_consumption_w", "value": nominal_consumption},
        {"metric": "total_memory_mb", "value": total_memory},
        {"metric": "initial_memory_mb", "value": initial_memory},
        {"metric": "initial_memory_percent", "value": memory_percentage},
        {"metric": "initial_cpu_load_percent", "value": initial_cpu},
        {"metric": "initial_radiation_index", "value": initial_radiation},
        {"metric": "nominal_temperature_c", "value": nominal_temperature},
        {
            "metric": "resource_records",
            "value": len(resource_prepared)
            if resource_prepared is not None else 0
        }
    ]

    snapshot = pd.DataFrame(export_rows)

    snapshot_path = OUTPUT_DIR / "day48_digital_twin_snapshot_2.csv"

    snapshot.to_csv(
        snapshot_path,
        index=False
    )

    st.success(
        f"Digital Twin snapshot exported to: {snapshot_path}"
    )


# ------------------------------------------------------------
# 20. FOOTER
# ------------------------------------------------------------

st.divider()

st.caption(
    "SolarGuard Research Prototype | Day 48 | "
    "Digital Twin and Spacecraft Resource Panels | "
    "Hypothetical spacecraft simulation only"
)