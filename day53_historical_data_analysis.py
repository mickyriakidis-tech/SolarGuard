# ============================================================
# SOLARGUARD - DAY 53
# HISTORICAL SPACE WEATHER DATA ANALYSIS
# PART 1 OF 2
# Paste Part 2 directly after this section.
# ============================================================

from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go


# ============================================================
# 1. CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="SolarGuard | Historical Analysis",
    page_icon="🌍",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = (
    OUTPUT_DIR / "day29_noaa_unified_data_2.csv"
)

OUTPUT_HISTORICAL = (
    OUTPUT_DIR / "day53_historical_analysis_2.csv"
)

OUTPUT_SUMMARY = (
    OUTPUT_DIR / "day53_historical_summary_2.csv"
)

OUTPUT_EXTREMES = (
    OUTPUT_DIR / "day53_extreme_observations_2.csv"
)

OUTPUT_REPORT = (
    OUTPUT_DIR / "day53_historical_report_2.txt"
)

SOLAR_WIND_HIGH_THRESHOLD = 600.0
IMF_BZ_NEGATIVE_THRESHOLD = -10.0


# ============================================================
# 2. DATA LOADING
# ============================================================

def load_data(path):

    if not path.exists():
        return None, "FILE_NOT_FOUND"

    try:
        dataframe = pd.read_csv(path)

        if dataframe.empty:
            return dataframe, "EMPTY_FILE"

        return dataframe, "LOADED"

    except Exception as error:
        return None, f"READ_ERROR: {error}"


raw_data, loading_status = load_data(INPUT_FILE)


# ============================================================
# 3. COLUMN DETECTION
# ============================================================

def find_column(dataframe, candidates):

    if dataframe is None:
        return None

    lookup = {
        str(column).strip().lower(): column
        for column in dataframe.columns
    }

    for candidate in candidates:

        key = candidate.lower()

        if key in lookup:
            return lookup[key]

    return None


# ============================================================
# 4. STANDARDIZE HISTORICAL DATA
# ============================================================

def standardize_data(dataframe):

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

    prepared["timestamp"] = pd.to_datetime(
        dataframe[time_column],
        errors="coerce",
        utc=True
    )

    if speed_column is not None:

        prepared["solar_wind_speed_km_s"] = pd.to_numeric(
            dataframe[speed_column],
            errors="coerce"
        )

    else:

        prepared["solar_wind_speed_km_s"] = np.nan

    if bz_column is not None:

        prepared["imf_bz_nt"] = pd.to_numeric(
            dataframe[bz_column],
            errors="coerce"
        )

    else:

        prepared["imf_bz_nt"] = np.nan

    prepared = prepared.dropna(
        subset=["timestamp"]
    )

    prepared = prepared.sort_values(
        "timestamp"
    )

    prepared = prepared.drop_duplicates(
        subset=["timestamp"],
        keep="last"
    )

    return prepared.reset_index(drop=True)


historical_data = standardize_data(raw_data)


# ============================================================
# 5. DATA QUALITY CHECKS
# ============================================================

def validate_historical_data(dataframe):

    if dataframe is None or dataframe.empty:
        return None

    dataframe = dataframe.copy()

    dataframe["valid_speed"] = (
        dataframe["solar_wind_speed_km_s"].between(
            0, 3000
        )
    )

    dataframe["valid_bz"] = (
        dataframe["imf_bz_nt"].between(
            -100, 100
        )
    )

    dataframe["has_speed"] = (
        dataframe["solar_wind_speed_km_s"].notna()
    )

    dataframe["has_bz"] = (
        dataframe["imf_bz_nt"].notna()
    )

    dataframe["valid_record"] = (
        (
            dataframe["valid_speed"]
            | ~dataframe["has_speed"]
        )
        &
        (
            dataframe["valid_bz"]
            | ~dataframe["has_bz"]
        )
        &
        (
            dataframe["has_speed"]
            | dataframe["has_bz"]
        )
    )

    return dataframe


if historical_data is not None:

    historical_data = validate_historical_data(
        historical_data
    )

    historical_data = historical_data[
        historical_data["valid_record"]
    ].copy()


# ============================================================
# 6. EXTREME OBSERVATION IDENTIFICATION
# ============================================================

def identify_extremes(dataframe):

    if dataframe is None or dataframe.empty:
        return None

    dataframe = dataframe.copy()

    dataframe["high_solar_wind"] = (
        dataframe["solar_wind_speed_km_s"]
        >= SOLAR_WIND_HIGH_THRESHOLD
    )

    dataframe["strong_negative_bz"] = (
        dataframe["imf_bz_nt"]
        <= IMF_BZ_NEGATIVE_THRESHOLD
    )

    dataframe["extreme_observation"] = (
        dataframe["high_solar_wind"]
        | dataframe["strong_negative_bz"]
    )

    extremes = dataframe[
        dataframe["extreme_observation"]
    ].copy()

    return extremes


if historical_data is not None:

    extreme_data = identify_extremes(
        historical_data
    )

else:

    extreme_data = None


# ============================================================
# 7. STATISTICAL SUMMARY
# ============================================================

def calculate_statistics(dataframe):

    if dataframe is None or dataframe.empty:
        return {}

    statistics = {}

    variables = [
        "solar_wind_speed_km_s",
        "imf_bz_nt"
    ]

    for variable in variables:

        if variable not in dataframe.columns:
            continue

        values = dataframe[variable].dropna()

        if values.empty:
            continue

        statistics[variable] = {
            "count": int(values.count()),
            "mean": float(values.mean()),
            "median": float(values.median()),
            "standard_deviation": float(values.std()),
            "minimum": float(values.min()),
            "maximum": float(values.max())
        }

    return statistics


statistics = calculate_statistics(
    historical_data
)


# ============================================================
# 8. DAILY AGGREGATION
# ============================================================

def calculate_daily_statistics(dataframe):

    if dataframe is None or dataframe.empty:
        return None

    prepared = dataframe.copy()

    prepared["date"] = (
        prepared["timestamp"].dt.floor("D")
    )

    daily = prepared.groupby(
        "date"
    ).agg(
        solar_wind_mean=(
            "solar_wind_speed_km_s",
            "mean"
        ),
        solar_wind_max=(
            "solar_wind_speed_km_s",
            "max"
        ),
        imf_bz_mean=(
            "imf_bz_nt",
            "mean"
        ),
        imf_bz_min=(
            "imf_bz_nt",
            "min"
        ),
        observation_count=(
            "timestamp",
            "count"
        )
    ).reset_index()

    return daily


daily_statistics = calculate_daily_statistics(
    historical_data
)


# ============================================================
# END OF PART 1
# Paste Part 2 directly below this line.
# ============================================================

# ============================================================
# SOLARGUARD - DAY 53
# HISTORICAL SPACE WEATHER DATA ANALYSIS
# PART 2 OF 2
# Continues directly after Part 1.
# ============================================================


# ============================================================
# 9. SAVE PROCESSED DATA
# ============================================================

if historical_data is not None:

    historical_data.to_csv(
        OUTPUT_HISTORICAL,
        index=False
    )

if daily_statistics is not None:

    daily_statistics.to_csv(
        OUTPUT_SUMMARY,
        index=False
    )

if extreme_data is not None:

    extreme_data.to_csv(
        OUTPUT_EXTREMES,
        index=False
    )


# ============================================================
# 10. HISTORICAL COVERAGE
# ============================================================

if historical_data is not None and not historical_data.empty:

    first_timestamp = historical_data["timestamp"].min()
    last_timestamp = historical_data["timestamp"].max()

    coverage_hours = (
        last_timestamp - first_timestamp
    ).total_seconds() / 3600

    coverage_days = coverage_hours / 24

    observation_count = len(historical_data)

    median_interval_minutes = (
        historical_data["timestamp"]
        .diff()
        .dropna()
        .dt.total_seconds()
        .median() / 60
    )

else:

    first_timestamp = None
    last_timestamp = None
    coverage_hours = 0
    coverage_days = 0
    observation_count = 0
    median_interval_minutes = None


# ============================================================
# 11. GENERATE REPORT
# ============================================================

report_lines = [
    "SOLARGUARD - DAY 53 HISTORICAL DATA ANALYSIS",
    "=" * 60,
    f"Generated UTC: {datetime.now(timezone.utc).isoformat()}",
    "",
    "DATA SOURCE",
    "-" * 60,
    f"Input file: {INPUT_FILE.name}",
    f"Loading status: {loading_status}",
    f"Observation count: {observation_count}",
    f"Coverage hours: {coverage_hours:.2f}",
    f"Coverage days: {coverage_days:.2f}",
    f"Median observation interval (minutes): {median_interval_minutes}",
    "",
    "STATISTICAL RESULTS",
    "-" * 60
]

for variable, values in statistics.items():

    report_lines.append(
        f"Variable: {variable}"
    )

    for metric, value in values.items():

        report_lines.append(
            f"{metric}: {value}"
        )

report_lines.extend([
    "",
    "EXTREME OBSERVATIONS",
    "-" * 60,
    f"Threshold solar wind speed: {SOLAR_WIND_HIGH_THRESHOLD} km/s",
    f"Threshold IMF Bz: {IMF_BZ_NEGATIVE_THRESHOLD} nT",
    f"Flagged observations: {len(extreme_data) if extreme_data is not None else 0}",
    "",
    "LIMITATIONS",
    "-" * 60,
    "1. Statistical thresholds are configurable research parameters.",
    "2. Flagged observations are not automatically geomagnetic storms.",
    "3. This analysis does not independently establish CME arrival times.",
    "4. Historical coverage depends on the input file.",
    "5. Missing observations may affect the statistical summaries.",
    "6. Data quality ranges are prototype checks, not official NOAA standards.",
    "",
    "END OF REPORT"
])

report_text = "\n".join(report_lines)

OUTPUT_REPORT.write_text(
    report_text,
    encoding="utf-8"
)


# ============================================================
# 12. DASHBOARD STYLE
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
    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# 13. DASHBOARD HEADER
# ============================================================

st.title("SOLARGUARD")
st.subheader("Day 53 | Historical Space Weather Analysis")

st.caption(
    "Statistical analysis of available solar wind and IMF observations"
)


# ============================================================
# 14. TOP METRICS
# ============================================================

metric_columns = st.columns(4)

metric_columns[0].metric(
    "Observations",
    observation_count
)

metric_columns[1].metric(
    "Coverage",
    f"{coverage_days:.2f} days"
)

metric_columns[2].metric(
    "Extreme Flags",
    len(extreme_data) if extreme_data is not None else 0
)

metric_columns[3].metric(
    "Median Interval",
    (
        f"{median_interval_minutes:.1f} min"
        if median_interval_minutes is not None
        else "N/A"
    )
)


# ============================================================
# 15. NAVIGATION
# ============================================================

selected_page = st.sidebar.radio(
    "Navigation",
    [
        "Historical Overview",
        "Solar Wind Analysis",
        "IMF Bz Analysis",
        "Daily Statistics",
        "Extreme Observations",
        "Reports"
    ]
)


# ============================================================
# 16. HISTORICAL OVERVIEW
# ============================================================

if selected_page == "Historical Overview":

    st.header("Historical Dataset Overview")

    if historical_data is None or historical_data.empty:

        st.warning(
            "No valid historical observations are available."
        )

    else:

        st.write(
            f"First observation: {first_timestamp}"
        )

        st.write(
            f"Last observation: {last_timestamp}"
        )

        st.dataframe(
            historical_data.tail(100),
            use_container_width=True,
            hide_index=True
        )

        if coverage_days < 1:

            st.warning(
                "The available data cover less than one day. "
                "This is a recent observation window, not a long-term archive."
            )

        elif coverage_days < 30:

            st.info(
                "The dataset covers a limited observation period."
            )

        else:

            st.success(
                "The dataset contains more than 30 days of observations."
            )


# ============================================================
# 17. SOLAR WIND ANALYSIS
# ============================================================

elif selected_page == "Solar Wind Analysis":

    st.header("Solar Wind Speed Analysis")

    if (
        historical_data is not None
        and "solar_wind_speed_km_s" in historical_data.columns
    ):

        valid_speed = historical_data.dropna(
            subset=["solar_wind_speed_km_s"]
        )

        if not valid_speed.empty:

            speed_chart = px.line(
                valid_speed,
                x="timestamp",
                y="solar_wind_speed_km_s",
                title="Solar Wind Speed Over Time"
            )

            speed_chart.add_hline(
                y=SOLAR_WIND_HIGH_THRESHOLD,
                line_dash="dash",
                annotation_text="Research threshold"
            )

            st.plotly_chart(
                speed_chart,
                use_container_width=True
            )

            st.write(
                valid_speed["solar_wind_speed_km_s"].describe()
            )

        else:

            st.warning(
                "No valid solar wind speed observations are available."
            )


# ============================================================
# 18. IMF BZ ANALYSIS
# ============================================================

elif selected_page == "IMF Bz Analysis":

    st.header("Interplanetary Magnetic Field Bz")

    if (
        historical_data is not None
        and "imf_bz_nt" in historical_data.columns
    ):

        valid_bz = historical_data.dropna(
            subset=["imf_bz_nt"]
        )

        if not valid_bz.empty:

            bz_chart = px.line(
                valid_bz,
                x="timestamp",
                y="imf_bz_nt",
                title="IMF Bz Over Time"
            )

            bz_chart.add_hline(
                y=0,
                line_dash="dot"
            )

            bz_chart.add_hline(
                y=IMF_BZ_NEGATIVE_THRESHOLD,
                line_dash="dash",
                annotation_text="Research threshold"
            )

            st.plotly_chart(
                bz_chart,
                use_container_width=True
            )

            st.write(
                valid_bz["imf_bz_nt"].describe()
            )

        else:

            st.warning(
                "No valid IMF Bz observations are available."
            )


# ============================================================
# 19. DAILY STATISTICS
# ============================================================

elif selected_page == "Daily Statistics":

    st.header("Daily Aggregated Statistics")

    if daily_statistics is not None and not daily_statistics.empty:

        st.dataframe(
            daily_statistics,
            use_container_width=True,
            hide_index=True
        )

        if "solar_wind_mean" in daily_statistics.columns:

            daily_chart = px.line(
                daily_statistics,
                x="date",
                y="solar_wind_mean",
                title="Daily Mean Solar Wind Speed"
            )

            st.plotly_chart(
                daily_chart,
                use_container_width=True
            )

    else:

        st.warning(
            "Daily statistics are unavailable."
        )


# ============================================================
# 20. EXTREME OBSERVATIONS
# ============================================================

elif selected_page == "Extreme Observations":

    st.header("Threshold-Based Observation Flags")

    st.caption(
        "These flags identify observations crossing configured "
        "research thresholds. They do not independently classify storms."
    )

    if extreme_data is not None and not extreme_data.empty:

        st.dataframe(
            extreme_data,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "No observations crossed the configured thresholds "
            "or no usable data were available."
        )


# ============================================================
# 21. REPORTS
# ============================================================

elif selected_page == "Reports":

    st.header("Historical Analysis Report")

    st.text(report_text)

    st.download_button(
        label="Download Historical Dataset",
        data=(
            historical_data.to_csv(index=False)
            if historical_data is not None
            else ""
        ),
        file_name="day53_historical_analysis_2.csv",
        mime="text/csv"
    )

    st.download_button(
        label="Download Daily Summary",
        data=(
            daily_statistics.to_csv(index=False)
            if daily_statistics is not None
            else ""
        ),
        file_name="day53_historical_summary_2.csv",
        mime="text/csv"
    )

    st.download_button(
        label="Download Analysis Report",
        data=report_text,
        file_name="day53_historical_report_2.txt",
        mime="text/plain"
    )


# ============================================================
# 22. FOOTER
# ============================================================

st.divider()

st.caption(
    "SolarGuard Research Prototype | Day 53 | "
    "Historical Data Analysis | Read Only"
)

st.caption(
    f"Generated UTC: "
    f"{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}"
)