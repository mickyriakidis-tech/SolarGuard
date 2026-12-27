from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


# ============================================================
# SOLARGUARD - DAY 45
# Data Quality and Forecast Uncertainty Panels
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_DIR / "outputs"

VALIDATION_FILE = OUTPUT_DIR / "day30_validation_results_2.csv"
VALIDATION_SUMMARY_FILE = OUTPUT_DIR / "day30_validation_summary_2.csv"
SCENARIOS_FILE = OUTPUT_DIR / "day33_cme_scenarios_2.csv"
TESTING_FILE = OUTPUT_DIR / "day35_dbm_testing_summary_2.csv"


# ------------------------------------------------------------
# GENERAL DATA FUNCTIONS
# ------------------------------------------------------------

def load_csv(path):
    if not path.exists():
        return pd.DataFrame()

    try:
        return pd.read_csv(path)
    except Exception:
        return pd.DataFrame()


def find_column(df, candidates):
    for column in candidates:
        if column in df.columns:
            return column

    return None


def calculate_percentage(series):
    numeric = pd.to_numeric(series, errors="coerce").dropna()

    if numeric.empty:
        return None

    if numeric.dtype == bool:
        return float(numeric.mean() * 100)

    if numeric.isin([0, 1]).all():
        return float(numeric.mean() * 100)

    return float(numeric.mean())


# ------------------------------------------------------------
# DATA QUALITY ANALYSIS
# ------------------------------------------------------------

def analyze_data_quality():
    df = load_csv(VALIDATION_FILE)

    if df.empty:
        return {
            "available": False,
            "records": 0,
            "valid_percentage": None,
            "invalid_records": None,
            "duplicate_records": None,
            "status_counts": {},
            "message": "Validation dataset is unavailable.",
        }

    valid_column = find_column(
        df,
        ["valid_record", "is_valid", "valid"],
    )

    duplicate_column = find_column(
        df,
        ["duplicate_timestamp", "is_duplicate"],
    )

    status_column = find_column(
        df,
        ["validation_status", "status"],
    )

    if valid_column is not None:
        valid_values = df[valid_column].astype(str).str.lower()

        valid_mask = valid_values.isin(
            ["true", "1", "yes"]
        )

        valid_percentage = float(
            valid_mask.mean() * 100
        )

        invalid_records = int(
            (~valid_mask).sum()
        )

    else:
        valid_percentage = None
        invalid_records = None

    if duplicate_column is not None:
        duplicate_values = (
            df[duplicate_column]
            .astype(str)
            .str.lower()
        )

        duplicate_mask = duplicate_values.isin(
            ["true", "1", "yes"]
        )

        duplicate_records = int(
            duplicate_mask.sum()
        )

    else:
        duplicate_records = None

    if status_column is not None:
        status_counts = (
            df[status_column]
            .fillna("UNKNOWN")
            .astype(str)
            .value_counts()
            .to_dict()
        )
    else:
        status_counts = {}

    if valid_percentage is None:
        quality_status = "SCHEMA NOT RECOGNIZED"
    elif valid_percentage >= 95:
        quality_status = "HIGH COMPLETENESS"
    elif valid_percentage >= 80:
        quality_status = "MODERATE COMPLETENESS"
    else:
        quality_status = "LOW COMPLETENESS"

    return {
        "available": True,
        "records": len(df),
        "valid_percentage": valid_percentage,
        "invalid_records": invalid_records,
        "duplicate_records": duplicate_records,
        "status_counts": status_counts,
        "quality_status": quality_status,
        "message": "Validation results loaded.",
    }


# ------------------------------------------------------------
# CME SCENARIO ANALYSIS
# ------------------------------------------------------------

def analyze_cme_scenarios():
    df = load_csv(SCENARIOS_FILE)

    if df.empty:
        return {
            "available": False,
            "data": pd.DataFrame(),
            "message": "CME scenario dataset is unavailable.",
        }

    scenario_column = find_column(
        df,
        ["scenario", "scenario_name", "case"],
    )

    velocity_column = find_column(
        df,
        [
            "velocity_km_s",
            "cme_speed_km_s",
            "speed_km_s",
            "velocity",
        ],
    )

    time_column = find_column(
        df,
        ["time_hours", "time_h", "time"],
    )

    if scenario_column is None or velocity_column is None:
        return {
            "available": False,
            "data": pd.DataFrame(),
            "message": "CME scenario columns are not recognized.",
        }

    df[velocity_column] = pd.to_numeric(
        df[velocity_column],
        errors="coerce",
    )

    df = df.dropna(
        subset=[velocity_column]
    )

    if time_column is not None:
        df[time_column] = pd.to_numeric(
            df[time_column],
            errors="coerce",
        )

    return {
        "available": not df.empty,
        "data": df,
        "scenario_column": scenario_column,
        "velocity_column": velocity_column,
        "time_column": time_column,
        "message": "CME scenario data loaded.",
    }


def calculate_scenario_spread(result):
    if not result["available"]:
        return pd.DataFrame()

    df = result["data"]

    scenario_column = result["scenario_column"]
    velocity_column = result["velocity_column"]

    summary = (
        df.groupby(scenario_column)[velocity_column]
        .agg(["mean", "min", "max", "std"])
        .reset_index()
    )

    summary = summary.rename(
        columns={
            scenario_column: "scenario",
            "mean": "mean_velocity_km_s",
            "min": "minimum_velocity_km_s",
            "max": "maximum_velocity_km_s",
            "std": "velocity_std_km_s",
        }
    )

    overall_min = summary["mean_velocity_km_s"].min()
    overall_max = summary["mean_velocity_km_s"].max()

    spread = overall_max - overall_min

    summary["scenario_spread_km_s"] = spread

    return summary


# ------------------------------------------------------------
# NUMERICAL TESTING INFORMATION
# ------------------------------------------------------------

def analyze_numerical_testing():
    df = load_csv(TESTING_FILE)

    if df.empty:
        return {
            "available": False,
            "data": pd.DataFrame(),
        }

    return {
        "available": True,
        "data": df,
    }


# ------------------------------------------------------------
# PLOT FUNCTIONS
# ------------------------------------------------------------

def create_quality_figure(quality):
    fig = go.Figure()

    if not quality["status_counts"]:
        return fig

    labels = list(quality["status_counts"].keys())
    values = list(quality["status_counts"].values())

    fig.add_trace(
        go.Bar(
            x=labels,
            y=values,
            marker_color="#43d9e8",
        )
    )

    fig.update_layout(
        title="Validation Status Distribution",
        height=320,
        paper_bgcolor="#0b1726",
        plot_bgcolor="#0b1726",
        font=dict(color="#e6edf5"),
        xaxis_title="Validation Status",
        yaxis_title="Number of Records",
        margin=dict(l=20, r=20, t=50, b=30),
    )

    return fig


def create_scenario_figure(result):
    fig = go.Figure()

    if not result["available"]:
        return fig

    df = result["data"]

    scenario_column = result["scenario_column"]
    velocity_column = result["velocity_column"]
    time_column = result["time_column"]

    for scenario_name, scenario_data in df.groupby(
        scenario_column
    ):
        if time_column is not None:
            scenario_data = scenario_data.sort_values(
                time_column
            )

            x_values = scenario_data[time_column]
            x_title = "Simulation Time (hours)"
        else:
            x_values = scenario_data.index
            x_title = "Simulation Record"

        fig.add_trace(
            go.Scatter(
                x=x_values,
                y=scenario_data[velocity_column],
                mode="lines",
                name=str(scenario_name),
            )
        )

    fig.update_layout(
        title="CME Scenario Velocity Comparison",
        height=380,
        paper_bgcolor="#0b1726",
        plot_bgcolor="#0b1726",
        font=dict(color="#e6edf5"),
        xaxis_title=x_title,
        yaxis_title="Velocity (km/s)",
        xaxis=dict(gridcolor="#263b52"),
        yaxis=dict(gridcolor="#263b52"),
        legend_title="Scenario",
        margin=dict(l=20, r=20, t=50, b=30),
    )

    return fig


# ------------------------------------------------------------
# DASHBOARD COMPONENTS
# ------------------------------------------------------------

def render_panel(title, value, description):
    st.markdown(
        f"""
        <div style="
            background-color: #101f31;
            border: 1px solid #263d55;
            border-radius: 9px;
            padding: 16px;
            min-height: 125px;
        ">
            <div style="
                color: #8ba4bd;
                font-size: 11px;
                letter-spacing: 1.3px;
            ">
                {title}
            </div>

            <div style="
                color: #43d9e8;
                font-size: 27px;
                font-weight: 700;
                margin-top: 12px;
            ">
                {value}
            </div>

            <div style="
                color: #8295aa;
                font-size: 11px;
                margin-top: 8px;
            ">
                {description}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------
# MAIN APPLICATION
# ------------------------------------------------------------

def main():
    st.set_page_config(
        page_title="SolarGuard Data Quality",
        page_icon="📊",
        layout="wide",
    )

    st.markdown(
        """
        <style>
        .stApp {
            background-color: #081321;
            color: #e6edf5;
        }

        [data-testid="stSidebar"] {
            background-color: #0c1929;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.sidebar.title("SOLARGUARD")
    st.sidebar.caption("SPACE WEATHER INTELLIGENCE")

    st.sidebar.radio(
        "Navigation",
        [
            "Mission Overview",
            "Space Weather",
            "CME Analysis",
            "Digital Twin",
            "Risk Analysis",
            "Experiments",
            "Reports",
            "Settings",
        ],
        index=0,
    )

    st.title("DATA QUALITY & FORECAST UNCERTAINTY")

    st.caption(
        "Data validation, scenario variability and numerical model assessment"
    )

    st.divider()

    quality = analyze_data_quality()
    scenarios = analyze_cme_scenarios()
    spread_summary = calculate_scenario_spread(scenarios)
    testing = analyze_numerical_testing()

    # --------------------------------------------------------
    # DATA QUALITY PANELS
    # --------------------------------------------------------

    st.markdown("### DATA QUALITY MONITOR")

    col1, col2, col3 = st.columns(3)

    with col1:
        render_panel(
            "VALIDATION RECORDS",
            str(quality["records"]),
            "Records in the Day 30 validation dataset",
        )

    with col2:
        value = (
            f"{quality['valid_percentage']:.1f}%"
            if quality["valid_percentage"] is not None
            else "N/A"
        )

        render_panel(
            "VALID RECORDS",
            value,
            "Percentage based on the validation output",
        )

    with col3:
        value = (
            str(quality["duplicate_records"])
            if quality["duplicate_records"] is not None
            else "N/A"
        )

        render_panel(
            "DUPLICATE RECORDS",
            value,
            "Duplicate timestamps identified by validation",
        )

    if quality["available"]:
        if quality["valid_percentage"] is None:
            st.warning(
                "The validation file exists, but its validity column was not recognized."
            )
        else:
            st.info(
                f"Data quality classification: {quality['quality_status']}"
            )
    else:
        st.warning(quality["message"])

    if quality["status_counts"]:
        st.plotly_chart(
            create_quality_figure(quality),
            width="stretch",
        )

    st.divider()

    # --------------------------------------------------------
    # SCENARIO VARIABILITY
    # --------------------------------------------------------

    st.markdown("### CME SCENARIO VARIABILITY")

    if scenarios["available"]:
        st.plotly_chart(
            create_scenario_figure(scenarios),
            width="stretch",
        )

        if not spread_summary.empty:
            st.dataframe(
                spread_summary,
                width="stretch",
                hide_index=True,
            )

            spread = spread_summary[
                "scenario_spread_km_s"
            ].iloc[0]

            st.metric(
                "Mean Velocity Spread Between Scenarios",
                f"{spread:.2f} km/s",
            )

            st.caption(
                "This value describes the spread between scenario mean velocities. "
                "It is not a calibrated forecast confidence interval."
            )

    else:
        st.warning(scenarios["message"])

    st.divider()

    # --------------------------------------------------------
    # NUMERICAL MODEL TESTING
    # --------------------------------------------------------

    st.markdown("### NUMERICAL MODEL TESTING")

    if testing["available"]:
        st.success(
            "Day 35 numerical testing results are available."
        )

        st.dataframe(
            testing["data"],
            width="stretch",
            hide_index=True,
        )

        st.caption(
            "Numerical convergence results describe sensitivity to the selected "
            "time step, not the complete physical accuracy of the DBM model."
        )

    else:
        st.info(
            "Day 35 numerical testing summary is not available."
        )

    st.divider()

    # --------------------------------------------------------
    # UNCERTAINTY INTERPRETATION
    # --------------------------------------------------------

    st.markdown("### UNCERTAINTY INTERPRETATION")

    st.markdown(
        """
        **Current uncertainty indicators**

        - Data completeness: derived from Day 30 validation.
        - Scenario variability: derived from Day 33 CME simulations.
        - Numerical sensitivity: derived from Day 35 testing.

        These indicators describe different sources of uncertainty and must
        not be combined into a probability without a justified statistical model.
        """
    )

    st.warning(
        "SolarGuard does not currently produce calibrated CME arrival probabilities "
        "or statistically validated forecast confidence intervals."
    )

    st.caption(
        "SolarGuard Research Prototype | Data quality and scenario variability "
        "are research indicators, not operational guarantees."
    )


if __name__ == "__main__":
    main()