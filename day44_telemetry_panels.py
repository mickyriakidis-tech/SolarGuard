from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


# ============================================================
# SOLARGUARD - DAY 44
# Solar Wind, IMF Bz and Kp Telemetry Panels
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_DIR / "outputs"

NOAA_FILE = OUTPUT_DIR / "day29_noaa_unified_data_2.csv"

KP_CANDIDATES = [
    OUTPUT_DIR / "day44_kp_data_2.csv",
    OUTPUT_DIR / "kp_index_2.csv",
    OUTPUT_DIR / "day29_kp_data_2.csv",
]


# ------------------------------------------------------------
# DATA LOADING
# ------------------------------------------------------------

@st.cache_data
def load_solar_wind_data():
    if not NOAA_FILE.exists():
        return pd.DataFrame()

    try:
        df = pd.read_csv(NOAA_FILE)

        required = ["time_tag", "speed", "bz_gsm"]

        if not all(column in df.columns for column in required):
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
            subset=["time_tag", "speed", "bz_gsm"]
        )

        return df.sort_values("time_tag")

    except Exception:
        return pd.DataFrame()


@st.cache_data
def load_kp_data():
    kp_file = next(
        (path for path in KP_CANDIDATES if path.exists()),
        None,
    )

    if kp_file is None:
        return pd.DataFrame()

    try:
        df = pd.read_csv(kp_file)

        time_column = next(
            (
                column
                for column in ["time_tag", "timestamp", "time"]
                if column in df.columns
            ),
            None,
        )

        kp_column = next(
            (
                column
                for column in ["kp", "Kp", "kp_index"]
                if column in df.columns
            ),
            None,
        )

        if time_column is None or kp_column is None:
            return pd.DataFrame()

        df = df.rename(
            columns={
                time_column: "time_tag",
                kp_column: "kp",
            }
        )

        df["time_tag"] = pd.to_datetime(
            df["time_tag"],
            errors="coerce",
            utc=True,
        )

        df["kp"] = pd.to_numeric(
            df["kp"],
            errors="coerce",
        )

        df = df.dropna(
            subset=["time_tag", "kp"]
        )

        df = df[
            (df["kp"] >= 0)
            & (df["kp"] <= 9)
        ]

        return df.sort_values("time_tag")

    except Exception:
        return pd.DataFrame()


# ------------------------------------------------------------
# METRIC CARDS
# ------------------------------------------------------------

def render_metric_card(title, value, unit, description):
    st.markdown(
        f"""
        <div style="
            background-color: #101f31;
            border: 1px solid #263d55;
            border-radius: 9px;
            padding: 16px;
            min-height: 135px;
        ">
            <div style="
                color: #8ba4bd;
                font-size: 11px;
                letter-spacing: 1.4px;
            ">
                {title}
            </div>

            <div style="
                color: #43d9e8;
                font-size: 30px;
                font-weight: 700;
                margin-top: 10px;
            ">
                {value}
                <span style="
                    color: #9db1c5;
                    font-size: 14px;
                ">
                    {unit}
                </span>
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
# TIME SERIES CHART
# ------------------------------------------------------------

def create_time_series(df, column, title, y_label):
    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df["time_tag"],
            y=df[column],
            mode="lines",
            name=title,
            line=dict(
                color="#43d9e8",
                width=2,
            ),
        )
    )

    fig.update_layout(
        title=title,
        height=300,
        paper_bgcolor="#0b1726",
        plot_bgcolor="#0b1726",
        font=dict(
            color="#dce8f4",
        ),
        margin=dict(
            l=20,
            r=20,
            t=45,
            b=20,
        ),
        xaxis_title="Time (UTC)",
        yaxis_title=y_label,
        xaxis=dict(
            gridcolor="#263b52",
        ),
        yaxis=dict(
            gridcolor="#263b52",
        ),
        showlegend=False,
    )

    return fig


# ------------------------------------------------------------
# DASHBOARD
# ------------------------------------------------------------

def main():
    st.set_page_config(
        page_title="SolarGuard Telemetry",
        page_icon="📡",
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
        index=1,
    )

    st.title("SPACE WEATHER TELEMETRY")

    st.caption(
        "Solar wind plasma, interplanetary magnetic field and geomagnetic activity"
    )

    st.divider()

    solar_df = load_solar_wind_data()
    kp_df = load_kp_data()

    # --------------------------------------------------------
    # LATEST VALUES
    # --------------------------------------------------------

    st.markdown("### LIVE DATA PANELS")

    col1, col2, col3 = st.columns(3)

    if not solar_df.empty:
        latest = solar_df.iloc[-1]

        with col1:
            render_metric_card(
                "SOLAR WIND SPEED",
                f"{latest['speed']:.1f}",
                "km/s",
                "Latest available dataset observation",
            )

        with col2:
            render_metric_card(
                "IMF BZ",
                f"{latest['bz_gsm']:.2f}",
                "nT",
                "Geocentric solar magnetospheric component",
            )

    else:
        with col1:
            render_metric_card(
                "SOLAR WIND SPEED",
                "N/A",
                "",
                "NOAA dataset unavailable",
            )

        with col2:
            render_metric_card(
                "IMF BZ",
                "N/A",
                "",
                "NOAA dataset unavailable",
            )

    with col3:
        if not kp_df.empty:
            latest_kp = kp_df.iloc[-1]["kp"]

            render_metric_card(
                "KP INDEX",
                f"{latest_kp:.2f}",
                "",
                "Latest available Kp dataset observation",
            )
        else:
            render_metric_card(
                "KP INDEX",
                "N/A",
                "",
                "No compatible Kp file found",
            )

    st.divider()

    # --------------------------------------------------------
    # SOLAR WIND CHART
    # --------------------------------------------------------

    st.markdown("### SOLAR WIND SPEED")

    if not solar_df.empty:
        st.plotly_chart(
            create_time_series(
                solar_df.tail(500),
                "speed",
                "Solar Wind Speed",
                "Speed (km/s)",
            ),
            width="stretch",
        )

    else:
        st.warning(
            "Solar wind time-series data is unavailable."
        )

    st.divider()

    # --------------------------------------------------------
    # IMF BZ CHART
    # --------------------------------------------------------

    st.markdown("### INTERPLANETARY MAGNETIC FIELD")

    if not solar_df.empty:
        st.plotly_chart(
            create_time_series(
                solar_df.tail(500),
                "bz_gsm",
                "IMF Bz",
                "Magnetic Field (nT)",
            ),
            width="stretch",
        )

    else:
        st.warning(
            "IMF Bz time-series data is unavailable."
        )

    st.divider()

    # --------------------------------------------------------
    # KP CHART
    # --------------------------------------------------------

    st.markdown("### GEOMAGNETIC ACTIVITY")

    if not kp_df.empty:
        st.plotly_chart(
            create_time_series(
                kp_df.tail(200),
                "kp",
                "Kp Index",
                "Kp",
            ),
            width="stretch",
        )

        st.caption(
            "Kp data is read from a separate compatible CSV file."
        )

    else:
        st.info(
            "Kp data is not connected yet. "
            "The panel remains unavailable rather than displaying synthetic values."
        )

    st.divider()

    # --------------------------------------------------------
    # DATA QUALITY SUMMARY
    # --------------------------------------------------------

    st.markdown("### TELEMETRY DATA STATUS")

    status_col1, status_col2 = st.columns(2)

    with status_col1:
        if solar_df.empty:
            st.error("SOLAR WIND / IMF BZ: UNAVAILABLE")
        else:
            st.success(
                f"SOLAR WIND / IMF BZ: {len(solar_df)} RECORDS"
            )

    with status_col2:
        if kp_df.empty:
            st.warning("KP INDEX: NOT CONNECTED")
        else:
            st.success(
                f"KP INDEX: {len(kp_df)} RECORDS"
            )

    st.caption(
        "SolarGuard Research Prototype | "
        "Displayed values represent available datasets, not spacecraft telemetry."
    )


if __name__ == "__main__":
    main()