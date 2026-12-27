
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st


# ============================================================
# SOLARGUARD - DAY 46
# Space Weather Timeline and Historical Charts
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_DIR / "outputs"

INPUT_FILE = OUTPUT_DIR / "day29_noaa_unified_data_2.csv"

OUTPUT_CSV = OUTPUT_DIR / "day46_historical_timeline_2.csv"
OUTPUT_REPORT = OUTPUT_DIR / "day46_timeline_report_2.txt"


# ------------------------------------------------------------
# DATA LOADING
# ------------------------------------------------------------

@st.cache_data
def load_data():
    if not INPUT_FILE.exists():
        return pd.DataFrame()

    try:
        df = pd.read_csv(INPUT_FILE)

        required_columns = [
            "time_tag",
            "speed",
            "bz_gsm",
        ]

        if not all(
            column in df.columns
            for column in required_columns
        ):
            return pd.DataFrame()

        df["time_tag"] = pd.to_datetime(
            df["time_tag"],
            errors="coerce",
            utc=True,
        )

        df["speed"] = pd.to_numeric(
            df["speed"],
            errors="coerce",
        )

        df["bz_gsm"] = pd.to_numeric(
            df["bz_gsm"],
            errors="coerce",
        )

        df = df.dropna(
            subset=["time_tag"]
        )

        df = df.sort_values("time_tag")

        df = df.drop_duplicates(
            subset=["time_tag"],
            keep="last",
        )

        return df.reset_index(drop=True)

    except Exception as error:
        st.error(f"Data loading failed: {error}")
        return pd.DataFrame()


# ------------------------------------------------------------
# TIME FILTER
# ------------------------------------------------------------

def filter_time_range(df, hours):
    if df.empty:
        return df

    latest_time = df["time_tag"].max()

    start_time = latest_time - pd.Timedelta(
        hours=hours
    )

    return df[
        df["time_tag"] >= start_time
    ].copy()


# ------------------------------------------------------------
# DATA ANALYSIS
# ------------------------------------------------------------

def calculate_summary(df):
    if df.empty:
        return {}

    return {
        "records": len(df),
        "mean_speed": df["speed"].mean(),
        "maximum_speed": df["speed"].max(),
        "minimum_speed": df["speed"].min(),
        "mean_bz": df["bz_gsm"].mean(),
        "minimum_bz": df["bz_gsm"].min(),
        "maximum_bz": df["bz_gsm"].max(),
        "first_timestamp": df["time_tag"].min(),
        "last_timestamp": df["time_tag"].max(),
    }


def identify_time_gaps(df):
    if len(df) < 2:
        return pd.DataFrame()

    sorted_df = df.sort_values("time_tag").copy()

    sorted_df["gap_minutes"] = (
        sorted_df["time_tag"]
        .diff()
        .dt.total_seconds()
        / 60
    )

    gaps = sorted_df[
        sorted_df["gap_minutes"] > 5
    ].copy()

    return gaps[
        ["time_tag", "gap_minutes"]
    ].reset_index(drop=True)


# ------------------------------------------------------------
# TIMELINE CHART
# ------------------------------------------------------------

def create_timeline_figure(df):
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.12,
        subplot_titles=(
            "Solar Wind Speed",
            "Interplanetary Magnetic Field Bz",
        ),
    )

    fig.add_trace(
        go.Scatter(
            x=df["time_tag"],
            y=df["speed"],
            mode="lines",
            name="Solar Wind Speed",
            line=dict(
                color="#43d9e8",
                width=2,
            ),
            connectgaps=False,
        ),
        row=1,
        col=1,
    )

    fig.add_trace(
        go.Scatter(
            x=df["time_tag"],
            y=df["bz_gsm"],
            mode="lines",
            name="IMF Bz",
            line=dict(
                color="#f0a35e",
                width=2,
            ),
            connectgaps=False,
        ),
        row=2,
        col=1,
    )

    fig.add_hline(
        y=0,
        line_dash="dot",
        line_color="#8295aa",
        row=2,
        col=1,
    )

    fig.update_layout(
        height=650,
        paper_bgcolor="#0b1726",
        plot_bgcolor="#0b1726",
        font=dict(
            color="#e6edf5",
        ),
        margin=dict(
            l=30,
            r=25,
            t=65,
            b=35,
        ),
        hovermode="x unified",
        legend=dict(
            orientation="h",
            y=1.08,
        ),
    )

    fig.update_xaxes(
        gridcolor="#263b52",
        title_text="Time (UTC)",
        row=2,
        col=1,
    )

    fig.update_yaxes(
        title_text="Speed (km/s)",
        gridcolor="#263b52",
        row=1,
        col=1,
    )

    fig.update_yaxes(
        title_text="Bz (nT)",
        gridcolor="#263b52",
        row=2,
        col=1,
    )

    return fig


# ============================================================
# END OF PART 1
# CONTINUE WITH PART 2 BELOW
# ============================================================

# ------------------------------------------------------------
# REPORT GENERATION
# ------------------------------------------------------------

def generate_report(summary, gaps):
    lines = [
        "SOLARGUARD DAY 46",
        "SPACE WEATHER HISTORICAL TIMELINE REPORT",
        "=" * 55,
        "",
        f"Records analyzed: {summary['records']}",
        f"Mean solar wind speed: {summary['mean_speed']:.2f} km/s",
        f"Maximum solar wind speed: {summary['maximum_speed']:.2f} km/s",
        f"Minimum solar wind speed: {summary['minimum_speed']:.2f} km/s",
        f"Mean IMF Bz: {summary['mean_bz']:.2f} nT",
        f"Minimum IMF Bz: {summary['minimum_bz']:.2f} nT",
        f"Maximum IMF Bz: {summary['maximum_bz']:.2f} nT",
        "",
        f"First observation: {summary['first_timestamp']}",
        f"Last observation: {summary['last_timestamp']}",
        "",
        f"Detected time gaps above 5 minutes: {len(gaps)}",
        "",
        "SCIENTIFIC LIMITATIONS",
        "- Historical measurements are not future forecasts.",
        "- Time gaps indicate missing observations.",
        "- The analysis does not establish causal relationships.",
        "- No operational spacecraft decisions are generated.",
    ]

    OUTPUT_REPORT.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )


# ------------------------------------------------------------
# MAIN APPLICATION
# ------------------------------------------------------------

def main():
    st.set_page_config(
        page_title="SolarGuard Historical Timeline",
        page_icon="🌞",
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

        h1, h2, h3 {
            color: #e6edf5;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # --------------------------------------------------------
    # SIDEBAR
    # --------------------------------------------------------

    st.sidebar.title("SOLARGUARD")
    st.sidebar.caption("SPACE WEATHER INTELLIGENCE")
    st.sidebar.divider()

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
        index=1,
    )

    # --------------------------------------------------------
    # PAGE HEADER
    # --------------------------------------------------------

    st.title("SPACE WEATHER TIMELINE")

    st.caption(
        "Historical solar wind and interplanetary magnetic field observations"
    )

    st.divider()

    # --------------------------------------------------------
    # LOAD DATA
    # --------------------------------------------------------

    df = load_data()

    if df.empty:
        st.error(
            "Historical NOAA data is unavailable or has an incompatible schema."
        )
        st.info(
            f"Expected input file: {INPUT_FILE}"
        )
        return

    # --------------------------------------------------------
    # TIME RANGE SELECTION
    # --------------------------------------------------------

    st.markdown("### HISTORICAL TIME RANGE")

    selected_hours = st.selectbox(
        "Select observation window",
        [6, 12, 24, 48, 72, 168],
        index=2,
        format_func=lambda value: f"Last {value} hours",
    )

    filtered_df = filter_time_range(
        df,
        selected_hours,
    )

    if filtered_df.empty:
        st.warning(
            "No records are available in the selected time range."
        )
        return

    summary = calculate_summary(filtered_df)
    gaps = identify_time_gaps(filtered_df)

    # --------------------------------------------------------
    # HISTORICAL SUMMARY
    # --------------------------------------------------------

    st.markdown("### HISTORICAL SUMMARY")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "OBSERVATIONS",
        summary["records"],
    )

    col2.metric(
        "MEAN SOLAR WIND",
        f"{summary['mean_speed']:.1f} km/s",
    )

    col3.metric(
        "MEAN IMF BZ",
        f"{summary['mean_bz']:.2f} nT",
    )

    col4.metric(
        "TIME GAPS",
        len(gaps),
    )

    st.divider()

    # --------------------------------------------------------
    # HISTORICAL TIMELINE
    # --------------------------------------------------------

    st.markdown("### SPACE WEATHER HISTORICAL TIMELINE")

    st.plotly_chart(
        create_timeline_figure(filtered_df),
        width="stretch",
    )

    st.divider()

    # --------------------------------------------------------
    # OBSERVATION CONTINUITY
    # --------------------------------------------------------

    st.markdown("### OBSERVATION CONTINUITY")

    if gaps.empty:
        st.success(
            "No gaps above five minutes were detected."
        )
    else:
        st.warning(
            f"{len(gaps)} observation gaps above five minutes were detected."
        )

        st.dataframe(
            gaps,
            width="stretch",
            hide_index=True,
        )

    st.caption(
        "The five-minute threshold is a prototype monitoring setting, "
        "not an official NOAA data-quality standard."
    )

    st.divider()

    # --------------------------------------------------------
    # RECENT OBSERVATIONS
    # --------------------------------------------------------

    st.markdown("### RECENT OBSERVATIONS")

    st.dataframe(
        filtered_df.tail(30).sort_values(
            "time_tag",
            ascending=False,
        ),
        width="stretch",
        hide_index=True,
    )

    # --------------------------------------------------------
    # SAVE OUTPUTS
    # --------------------------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    filtered_df.to_csv(
        OUTPUT_CSV,
        index=False,
    )

    generate_report(
        summary,
        gaps,
    )

    st.success(
        "Historical timeline analysis completed."
    )

    st.caption(
        "SolarGuard Research Prototype | Historical observations only."
    )


if __name__ == "__main__":
    main()