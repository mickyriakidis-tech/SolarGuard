# ============================================================
# DAY 47 - RISK ANALYSIS AND CME INFORMATION PANELS
# PART 1 OF 2
# File: day47_risk_cme_panels.py
# ============================================================

from pathlib import Path
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# ------------------------------------------------------------
# 1. CONFIGURATION
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

RISK_FILE = OUTPUT_DIR / "day39_hybrid_risk_results_2.csv"
CME_FILE = OUTPUT_DIR / "day36_integrated_dbm_results_2.csv"
SCENARIO_FILE = OUTPUT_DIR / "day33_cme_scenarios_2.csv"
NOAA_FILE = OUTPUT_DIR / "day29_noaa_unified_data_2.csv"

st.set_page_config(
    page_title="SolarGuard | Risk Analysis",
    page_icon="🌌",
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
        font-size: 30px;
        font-weight: 700;
        color: #eaf4ff;
        margin-bottom: 2px;
    }

    .subtitle {
        color: #8da7c4;
        font-size: 13px;
        margin-bottom: 20px;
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
        padding: 12px;
        border-radius: 9px;
    }
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------
# 3. GENERAL DATA FUNCTIONS
# ------------------------------------------------------------

def load_csv(path):
    if not path.exists():
        return None, f"File not found: {path.name}"

    try:
        dataframe = pd.read_csv(path)

        if dataframe.empty:
            return None, f"File is empty: {path.name}"

        return dataframe, "Loaded"

    except Exception as error:
        return None, f"Read error: {error}"


def find_column(dataframe, candidates):
    if dataframe is None:
        return None

    lookup = {
        str(column).strip().lower(): column
        for column in dataframe.columns
    }

    for candidate in candidates:
        key = candidate.strip().lower()

        if key in lookup:
            return lookup[key]

    return None


def numeric_series(dataframe, candidates):
    column = find_column(dataframe, candidates)

    if column is None:
        return None, None

    values = pd.to_numeric(
        dataframe[column],
        errors="coerce"
    ).dropna()

    return values, column


def format_number(value, decimals=2):
    if value is None or pd.isna(value):
        return "N/A"

    return f"{value:,.{decimals}f}"


def get_latest_row(dataframe):
    if dataframe is None or dataframe.empty:
        return None

    return dataframe.iloc[-1]


# ------------------------------------------------------------
# 4. LOAD PROJECT DATA
# ------------------------------------------------------------

risk_data, risk_status = load_csv(RISK_FILE)
cme_data, cme_status = load_csv(CME_FILE)
scenario_data, scenario_status = load_csv(SCENARIO_FILE)
noaa_data, noaa_status = load_csv(NOAA_FILE)


# ------------------------------------------------------------
# 5. RISK DATA INTERPRETATION
# ------------------------------------------------------------

def analyze_risk_data(dataframe):
    result = {
        "available": False,
        "score": None,
        "category": "NOT AVAILABLE",
        "confidence": "NOT AVAILABLE",
        "decision_status": "NOT AVAILABLE",
        "score_column": None
    }

    if dataframe is None or dataframe.empty:
        return result

    score_values, score_column = numeric_series(
        dataframe,
        [
            "hybrid_risk_score",
            "risk_score",
            "overall_risk_score",
            "weighted_risk_score",
            "risk"
        ]
    )

    latest = get_latest_row(dataframe)

    result["available"] = True

    if score_values is not None and not score_values.empty:
        result["score"] = float(score_values.iloc[-1])
        result["score_column"] = score_column

    category_column = find_column(
        dataframe,
        ["risk_category", "risk_level", "category"]
    )

    confidence_column = find_column(
        dataframe,
        ["confidence_status", "confidence_level", "confidence"]
    )

    decision_column = find_column(
        dataframe,
        ["decision_status", "recommended_status", "status"]
    )

    if category_column:
        result["category"] = str(latest[category_column])

    if confidence_column:
        result["confidence"] = str(latest[confidence_column])

    if decision_column:
        result["decision_status"] = str(latest[decision_column])

    return result


risk_summary = analyze_risk_data(risk_data)


# ------------------------------------------------------------
# 6. CME DATA PREPARATION
# ------------------------------------------------------------

def prepare_cme_data(dataframe):
    if dataframe is None:
        return None, "CME data unavailable"

    time_column = find_column(
        dataframe,
        ["time_hours", "time_h", "simulation_time_hours", "time"]
    )

    velocity_column = find_column(
        dataframe,
        ["velocity_km_s", "cme_speed_km_s", "speed_km_s", "velocity"]
    )

    distance_column = find_column(
        dataframe,
        ["distance_km", "cme_distance_km", "distance"]
    )

    if distance_column is None:
        distance_column = find_column(
            dataframe,
            ["distance_solar_radii", "position_solar_radii"]
        )

    if time_column is None or velocity_column is None:
        return None, "Required CME time or velocity column is missing"

    prepared = pd.DataFrame()

    prepared["time_hours"] = pd.to_numeric(
        dataframe[time_column],
        errors="coerce"
    )

    prepared["velocity_km_s"] = pd.to_numeric(
        dataframe[velocity_column],
        errors="coerce"
    )

    if distance_column is not None:
        distance_values = pd.to_numeric(
            dataframe[distance_column],
            errors="coerce"
        )

        if "solar_radii" in distance_column.lower():
            prepared["distance_solar_radii"] = distance_values
            prepared["distance_km"] = distance_values * 695700.0
        else:
            prepared["distance_km"] = distance_values
            prepared["distance_solar_radii"] = (
                distance_values / 695700.0
            )

    prepared = prepared.dropna(
        subset=["time_hours", "velocity_km_s"]
    )

    prepared = prepared.sort_values("time_hours")

    if prepared.empty:
        return None, "No valid CME records found"

    return prepared, "Loaded"


cme_prepared, cme_prepare_status = prepare_cme_data(cme_data)


# ------------------------------------------------------------
# 7. CME SCENARIO PREPARATION
# ------------------------------------------------------------

def prepare_scenarios(dataframe):
    if dataframe is None:
        return None, "Scenario data unavailable"

    scenario_column = find_column(
        dataframe,
        ["scenario", "scenario_name", "case"]
    )

    velocity_column = find_column(
        dataframe,
        ["velocity_km_s", "cme_speed_km_s", "speed_km_s", "velocity"]
    )

    time_column = find_column(
        dataframe,
        ["time_hours", "time_h", "simulation_time_hours"]
    )

    if scenario_column is None or velocity_column is None:
        return None, "Scenario or velocity column is missing"

    prepared = dataframe.copy()

    prepared["scenario_label"] = (
        prepared[scenario_column].astype(str)
    )

    prepared["velocity_value"] = pd.to_numeric(
        prepared[velocity_column],
        errors="coerce"
    )

    if time_column is not None:
        prepared["time_value"] = pd.to_numeric(
            prepared[time_column],
            errors="coerce"
        )

    prepared = prepared.dropna(
        subset=["velocity_value"]
    )

    if prepared.empty:
        return None, "No valid scenario velocity records"

    return prepared, "Loaded"


scenario_prepared, scenario_prepare_status = prepare_scenarios(
    scenario_data
)


# ------------------------------------------------------------
# 8. PLOTLY THEME
# ------------------------------------------------------------

def apply_chart_layout(figure, title, y_title):
    figure.update_layout(
        title=title,
        template="plotly_dark",
        paper_bgcolor="#101f33",
        plot_bgcolor="#101f33",
        font=dict(
            color="#dce8f5",
            family="Arial"
        ),
        margin=dict(l=35, r=20, t=55, b=35),
        height=340,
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
# DAY 47 - RISK ANALYSIS AND CME INFORMATION PANELS
# PART 2 OF 2
# Continue directly after Part 1.
# ============================================================


# ------------------------------------------------------------
# 9. SIDEBAR AND PAGE HEADER
# ------------------------------------------------------------

with st.sidebar:
    st.markdown("## SOLARGUARD")
    st.caption("SPACE WEATHER INTELLIGENCE")

    st.divider()

    st.markdown("### ANALYSIS MODULE")
    st.markdown("Risk Analysis")
    st.markdown("CME Information")
    st.markdown("Scenario Comparison")

    st.divider()

    st.markdown("### DATA SOURCES")

    st.write(
        "Risk assessment:",
        "AVAILABLE" if risk_data is not None else "UNAVAILABLE"
    )

    st.write(
        "CME simulation:",
        "AVAILABLE" if cme_prepared is not None else "UNAVAILABLE"
    )

    st.write(
        "CME scenarios:",
        "AVAILABLE" if scenario_prepared is not None else "UNAVAILABLE"
    )

    st.divider()

    st.caption("Research prototype | Simulation only")


st.markdown(
    '<div class="main-title">RISK ANALYSIS & CME INTELLIGENCE</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Hybrid risk assessment, CME propagation and scenario analysis'
    '</div>',
    unsafe_allow_html=True
)

st.caption(
    f"Dashboard refresh time: "
    f"{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"
)


# ------------------------------------------------------------
# 10. RISK OVERVIEW
# ------------------------------------------------------------

st.markdown("## Risk Overview")

metric_1, metric_2, metric_3, metric_4 = st.columns(4)

with metric_1:
    st.metric(
        "Hybrid Risk Score",
        format_number(risk_summary["score"], 1)
    )

with metric_2:
    st.metric(
        "Risk Category",
        risk_summary["category"]
    )

with metric_3:
    st.metric(
        "Confidence Status",
        risk_summary["confidence"]
    )

with metric_4:
    st.metric(
        "Assessment Status",
        risk_summary["decision_status"]
    )

if risk_data is None:
    st.warning(
        "Risk assessment data is unavailable. "
        "Run the Day 39 module before using this panel."
    )
elif risk_summary["score"] is None:
    st.warning(
        "The risk file exists, but no recognized numeric risk score "
        "was found. Available columns: "
        + ", ".join(map(str, risk_data.columns))
    )

st.markdown(
    '<div class="small-note">'
    'Confidence labels describe evidence sufficiency. '
    'They are not probabilities of a space-weather event.'
    '</div>',
    unsafe_allow_html=True
)


# ------------------------------------------------------------
# 11. CME PROPAGATION PANEL
# ------------------------------------------------------------

st.divider()
st.markdown("## CME Propagation Analysis")

if cme_prepared is None:
    st.warning(cme_prepare_status)

else:
    latest_cme = cme_prepared.iloc[-1]

    cme_metric_1, cme_metric_2, cme_metric_3 = st.columns(3)

    with cme_metric_1:
        st.metric(
            "Latest Simulated Speed",
            f"{latest_cme['velocity_km_s']:,.1f} km/s"
        )

    with cme_metric_2:
        st.metric(
            "Simulation Time",
            f"{latest_cme['time_hours']:.1f} hours"
        )

    with cme_metric_3:
        if "distance_km" in cme_prepared.columns:
            distance = cme_prepared["distance_km"].dropna()

            if not distance.empty:
                st.metric(
                    "Simulated Distance",
                    f"{distance.iloc[-1]:,.0f} km"
                )
            else:
                st.metric("Simulated Distance", "N/A")
        else:
            st.metric("Simulated Distance", "N/A")

    velocity_figure = go.Figure()

    velocity_figure.add_trace(
        go.Scatter(
            x=cme_prepared["time_hours"],
            y=cme_prepared["velocity_km_s"],
            mode="lines",
            name="CME Velocity",
            line=dict(width=2, color="#45c7f0")
        )
    )

    velocity_figure = apply_chart_layout(
        velocity_figure,
        "CME Velocity Evolution",
        "Velocity (km/s)"
    )

    st.plotly_chart(
        velocity_figure,
        width="stretch"
    )

    if "distance_km" in cme_prepared.columns:
        distance_data = cme_prepared.dropna(
            subset=["distance_km"]
        )

        if not distance_data.empty:
            distance_figure = go.Figure()

            distance_figure.add_trace(
                go.Scatter(
                    x=distance_data["time_hours"],
                    y=distance_data["distance_km"],
                    mode="lines",
                    name="CME Distance",
                    line=dict(width=2, color="#f0a45b")
                )
            )

            distance_figure = apply_chart_layout(
                distance_figure,
                "CME Distance Evolution",
                "Distance (km)"
            )

            st.plotly_chart(
                distance_figure,
                width="stretch"
            )

    st.caption(
        "The curves represent the configured DBM simulation. "
        "They are not a live CME observation or an operational arrival forecast."
    )


# ------------------------------------------------------------
# 12. CME SCENARIO COMPARISON
# ------------------------------------------------------------

st.divider()
st.markdown("## CME Scenario Comparison")

if scenario_prepared is None:
    st.warning(scenario_prepare_status)

else:
    scenario_summary = (
        scenario_prepared
        .groupby("scenario_label")["velocity_value"]
        .agg(["mean", "min", "max", "std", "count"])
        .reset_index()
    )

    scenario_summary = scenario_summary.rename(
        columns={
            "scenario_label": "Scenario",
            "mean": "Mean Velocity (km/s)",
            "min": "Minimum Velocity (km/s)",
            "max": "Maximum Velocity (km/s)",
            "std": "Velocity Standard Deviation",
            "count": "Records"
        }
    )

    st.dataframe(
        scenario_summary,
        width="stretch",
        hide_index=True
    )

    scenario_figure = go.Figure()

    for scenario_name in scenario_prepared[
        "scenario_label"
    ].dropna().unique():

        subset = scenario_prepared[
            scenario_prepared["scenario_label"] == scenario_name
        ]

        if "time_value" in subset.columns:
            subset = subset.sort_values("time_value")

            scenario_figure.add_trace(
                go.Scatter(
                    x=subset["time_value"],
                    y=subset["velocity_value"],
                    mode="lines",
                    name=str(scenario_name)
                )
            )
        else:
            scenario_figure.add_trace(
                go.Scatter(
                    x=list(range(len(subset))),
                    y=subset["velocity_value"],
                    mode="lines",
                    name=str(scenario_name)
                )
            )

    scenario_figure.update_layout(
        title="Velocity Comparison Across CME Scenarios",
        template="plotly_dark",
        paper_bgcolor="#101f33",
        plot_bgcolor="#101f33",
        font=dict(color="#dce8f5"),
        xaxis_title="Simulation Time (hours) or Record Index",
        yaxis_title="Velocity (km/s)",
        height=380
    )

    st.plotly_chart(
        scenario_figure,
        width="stretch"
    )

    st.caption(
        "Scenario differences describe the configured simulation inputs. "
        "They are not calibrated forecast confidence intervals."
    )


# ------------------------------------------------------------
# 13. RISK COMPONENT INSPECTION
# ------------------------------------------------------------

st.divider()
st.markdown("## Risk Component Inspection")

if risk_data is None:
    st.info("Risk component data is not available.")

else:
    component_candidates = {
        "CME Context": [
            "cme_context_score",
            "cme_risk_score"
        ],
        "Energy Stress": [
            "energy_stress_score",
            "energy_stress"
        ],
        "Memory Stress": [
            "memory_stress_score",
            "memory_stress"
        ],
        "Radiation Stress": [
            "radiation_stress_score",
            "radiation_stress"
        ],
        "Data Quality": [
            "data_quality_score",
            "data_quality"
        ]
    }

    latest_risk_row = get_latest_row(risk_data)
    component_values = []

    for component_name, candidates in component_candidates.items():
        column = find_column(risk_data, candidates)

        if column is None:
            continue

        value = pd.to_numeric(
            pd.Series([latest_risk_row[column]]),
            errors="coerce"
        ).iloc[0]

        if pd.notna(value):
            component_values.append(
                {
                    "Component": component_name,
                    "Value": float(value)
                }
            )

    if component_values:
        component_dataframe = pd.DataFrame(component_values)

        st.dataframe(
            component_dataframe,
            width="stretch",
            hide_index=True
        )

        component_figure = go.Figure(
            go.Bar(
                x=component_dataframe["Component"],
                y=component_dataframe["Value"],
                text=[
                    format_number(value, 1)
                    for value in component_dataframe["Value"]
                ],
                textposition="outside"
            )
        )

        component_figure.update_layout(
            title="Available Risk Component Values",
            template="plotly_dark",
            paper_bgcolor="#101f33",
            plot_bgcolor="#101f33",
            font=dict(color="#dce8f5"),
            yaxis_title="Value",
            height=330
        )

        st.plotly_chart(
            component_figure,
            width="stretch"
        )

        st.caption(
            "Only components found in the Day 39 output are displayed. "
            "The original component scales are preserved."
        )

    else:
        st.info(
            "No recognized component score columns were found. "
            "Available columns: "
            + ", ".join(map(str, risk_data.columns))
        )


# ------------------------------------------------------------
# 14. DECISION CONTEXT
# ------------------------------------------------------------

st.divider()
st.markdown("## Decision Context")

context_left, context_right = st.columns(2)

with context_left:
    st.markdown(
        '<div class="panel">'
        '<div class="panel-title">Assessment Information</div>',
        unsafe_allow_html=True
    )

    st.write(
        "**Confidence:**",
        risk_summary["confidence"]
    )

    st.write(
        "**Decision status:**",
        risk_summary["decision_status"]
    )

    st.write(
        "**Risk category:**",
        risk_summary["category"]
    )

    st.markdown("</div>", unsafe_allow_html=True)

with context_right:
    st.markdown(
        '<div class="panel">'
        '<div class="panel-title">System Limitations</div>'
        '<div class="small-note">'
        'This dashboard displays research outputs and simulated scenarios. '
        'It does not control spacecraft, issue commands, or replace '
        'human assessment. Historical NOAA observations and hypothetical '
        'CME simulations must not be interpreted as measurements of '
        'the same physical event unless independently established.'
        '</div></div>',
        unsafe_allow_html=True
    )


# ------------------------------------------------------------
# 15. DATA AVAILABILITY
# ------------------------------------------------------------

st.divider()
st.markdown("## Data Availability")

availability_rows = [
    {
        "Dataset": "Day 39 - Hybrid Risk",
        "Status": risk_status,
        "Records": len(risk_data) if risk_data is not None else 0
    },
    {
        "Dataset": "Day 36 - Integrated DBM",
        "Status": cme_status,
        "Records": len(cme_data) if cme_data is not None else 0
    },
    {
        "Dataset": "Day 33 - CME Scenarios",
        "Status": scenario_status,
        "Records": len(scenario_data) if scenario_data is not None else 0
    },
    {
        "Dataset": "Day 29 - NOAA Observations",
        "Status": noaa_status,
        "Records": len(noaa_data) if noaa_data is not None else 0
    }
]

availability_dataframe = pd.DataFrame(availability_rows)

st.dataframe(
    availability_dataframe,
    width="stretch",
    hide_index=True
)


# ------------------------------------------------------------
# 16. EXPORT ANALYSIS SNAPSHOT
# ------------------------------------------------------------

if st.button("EXPORT RISK ANALYSIS SNAPSHOT", type="primary"):

    export_rows = []

    export_rows.append(
        {
            "metric": "hybrid_risk_score",
            "value": risk_summary["score"]
        }
    )

    export_rows.append(
        {
            "metric": "risk_category",
            "value": risk_summary["category"]
        }
    )

    export_rows.append(
        {
            "metric": "confidence_status",
            "value": risk_summary["confidence"]
        }
    )

    export_rows.append(
        {
            "metric": "decision_status",
            "value": risk_summary["decision_status"]
        }
    )

    export_rows.append(
        {
            "metric": "cme_records",
            "value": (
                len(cme_prepared)
                if cme_prepared is not None
                else 0
            )
        }
    )

    export_rows.append(
        {
            "metric": "scenario_records",
            "value": (
                len(scenario_prepared)
                if scenario_prepared is not None
                else 0
            )
        }
    )

    export_dataframe = pd.DataFrame(export_rows)

    export_path = OUTPUT_DIR / "day47_risk_analysis_snapshot_2.csv"

    export_dataframe.to_csv(
        export_path,
        index=False
    )

    st.success(
        f"Analysis snapshot exported to: {export_path}"
    )


# ------------------------------------------------------------
# 17. FOOTER
# ------------------------------------------------------------

st.divider()

st.caption(
    "SolarGuard Research Prototype | Day 47 | "
    "Risk Analysis and CME Information Panels | "
    "Simulation and decision-support research only"
)