from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


# ============================================================
# SOLARGUARD - DAY 43
# Central Earth Visualization and Space Weather Overview
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_DIR / "outputs"

NOAA_FILE = OUTPUT_DIR / "day29_noaa_unified_data_2.csv"


# ------------------------------------------------------------
# DATA LOADING
# ------------------------------------------------------------

@st.cache_data
def load_noaa_data():
    if not NOAA_FILE.exists():
        return pd.DataFrame()

    try:
        df = pd.read_csv(NOAA_FILE)

        required_columns = ["time_tag", "speed", "bz_gsm"]

        if not all(column in df.columns for column in required_columns):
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


# ------------------------------------------------------------
# EARTH GEOMETRY
# ------------------------------------------------------------

def create_earth_figure():
    longitude = np.linspace(-np.pi, np.pi, 100)
    latitude = np.linspace(-np.pi / 2, np.pi / 2, 60)

    lon_grid, lat_grid = np.meshgrid(
        longitude,
        latitude,
    )

    x = np.cos(lat_grid) * np.cos(lon_grid)
    y = np.cos(lat_grid) * np.sin(lon_grid)
    z = np.sin(lat_grid)

    fig = go.Figure()

    fig.add_trace(
        go.Surface(
            x=x,
            y=y,
            z=z,
            surfacecolor=z,
            colorscale=[
                [0.0, "#102b49"],
                [0.5, "#17628b"],
                [1.0, "#43d9e8"],
            ],
            showscale=False,
            opacity=0.95,
            hoverinfo="skip",
            lighting={
                "ambient": 0.45,
                "diffuse": 0.8,
                "specular": 0.4,
                "roughness": 0.7,
            },
        )
    )

    # Latitude lines

    for lat_deg in range(-60, 90, 30):
        lat = np.radians(lat_deg)

        lon = np.linspace(-np.pi, np.pi, 120)

        line_x = np.cos(lat) * np.cos(lon)
        line_y = np.cos(lat) * np.sin(lon)
        line_z = np.full_like(lon, np.sin(lat))

        fig.add_trace(
            go.Scatter3d(
                x=line_x,
                y=line_y,
                z=line_z,
                mode="lines",
                line=dict(
                    color="#63d9eb",
                    width=1,
                ),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    # Longitude lines

    for lon_deg in range(-150, 180, 30):
        lon = np.radians(lon_deg)

        lat = np.linspace(
            -np.pi / 2,
            np.pi / 2,
            100,
        )

        line_x = np.cos(lat) * np.cos(lon)
        line_y = np.cos(lat) * np.sin(lon)
        line_z = np.sin(lat)

        fig.add_trace(
            go.Scatter3d(
                x=line_x,
                y=line_y,
                z=line_z,
                mode="lines",
                line=dict(
                    color="#63d9eb",
                    width=1,
                ),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    fig.update_layout(
        height=520,
        margin=dict(
            l=0,
            r=0,
            t=10,
            b=0,
        ),
        paper_bgcolor="#0b1726",
        plot_bgcolor="#0b1726",
        scene=dict(
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            zaxis=dict(visible=False),
            bgcolor="#0b1726",
            aspectmode="cube",
            camera=dict(
                eye=dict(
                    x=1.6,
                    y=1.6,
                    z=1.1,
                )
            ),
        ),
        showlegend=False,
    )

    return fig


# ------------------------------------------------------------
# SPACE WEATHER SUMMARY
# ------------------------------------------------------------

def get_space_weather_summary(df):
    if df.empty:
        return None

    latest = df.iloc[-1]

    return {
        "solar_wind_speed": float(latest["speed"]),
        "imf_bz": float(latest["bz_gsm"]),
        "timestamp": latest["time_tag"],
        "mean_speed": float(df["speed"].tail(60).mean()),
        "mean_bz": float(df["bz_gsm"].tail(60).mean()),
    }


# ------------------------------------------------------------
# DASHBOARD
# ------------------------------------------------------------

def main():
    st.set_page_config(
        page_title="SolarGuard Earth Monitor",
        page_icon="🌍",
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

        .panel {
            background-color: #101f31;
            border: 1px solid #263d55;
            border-radius: 9px;
            padding: 16px;
        }

        .panel-label {
            color: #8ba4bd;
            font-size: 11px;
            letter-spacing: 1.5px;
        }

        .panel-value {
            color: #43d9e8;
            font-size: 25px;
            font-weight: 700;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.sidebar.markdown("## SOLARGUARD")
    st.sidebar.caption("SPACE WEATHER INTELLIGENCE")
    st.sidebar.divider()

    st.sidebar.markdown("### MISSION NAVIGATION")

    st.sidebar.radio(
        "Dashboard section",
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
        label_visibility="collapsed",
        index=0,
    )

    df = load_noaa_data()
    summary = get_space_weather_summary(df)

    st.title("MISSION OVERVIEW")

    st.caption(
        "Central Earth visualization and space weather monitoring"
    )

    st.divider()

    # --------------------------------------------------------
    # MAIN LAYOUT
    # --------------------------------------------------------

    left, right = st.columns(
        [2.2, 1],
        gap="large",
    )

    with left:
        st.markdown("### EARTH / SPACE WEATHER CONTEXT")

        st.plotly_chart(
            create_earth_figure(),
            width="stretch",
            config={
                "displayModeBar": False,
            },
        )

        st.caption(
            "Schematic Earth visualization. "
            "No real satellite positions or CME trajectory are displayed."
        )

    with right:
        st.markdown("### SPACE WEATHER ACTIVITY")

        if summary is None:
            st.warning(
                "NOAA data is unavailable or the expected columns are missing."
            )

            st.metric(
                "Solar Wind Speed",
                "N/A",
            )

            st.metric(
                "IMF Bz",
                "N/A",
            )

            st.info(
                "The dashboard requires the Day 29 unified NOAA dataset."
            )

        else:
            st.metric(
                "Solar Wind Speed",
                f"{summary['solar_wind_speed']:.1f} km/s",
            )

            st.metric(
                "IMF Bz",
                f"{summary['imf_bz']:.2f} nT",
            )

            st.metric(
                "Mean Solar Wind Speed",
                f"{summary['mean_speed']:.1f} km/s",
            )

            st.metric(
                "Mean IMF Bz",
                f"{summary['mean_bz']:.2f} nT",
            )

            st.caption(
                f"Latest observation: {summary['timestamp']}"
            )

    st.divider()

    # --------------------------------------------------------
    # LOWER DATA PANELS
    # --------------------------------------------------------

    st.markdown("### DATA OVERVIEW")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("#### DATA SOURCE")

        if df.empty:
            st.error("NOAA DATA UNAVAILABLE")
        else:
            st.success("LOCAL NOAA DATASET AVAILABLE")

    with col2:
        st.markdown("#### OBSERVATION RECORDS")

        st.metric(
            "Available Records",
            len(df),
        )

    with col3:
        st.markdown("#### LATEST DATA TIMESTAMP")

        if not df.empty:
            st.write(
                df["time_tag"].iloc[-1].strftime(
                    "%Y-%m-%d %H:%M:%S UTC"
                )
            )
        else:
            st.write("N/A")

    st.divider()

    st.markdown("### RECENT SOLAR WIND OBSERVATIONS")

    if not df.empty:
        st.dataframe(
            df.tail(15).sort_values(
                "time_tag",
                ascending=False,
            ),
            width="stretch",
            hide_index=True,
        )

    st.caption(
        "SolarGuard Research Prototype | "
        "Historical and near-real-time context data are not operational forecasts."
    )


if __name__ == "__main__":
    main()