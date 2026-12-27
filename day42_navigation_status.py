from datetime import datetime, timezone
from pathlib import Path

import streamlit as st


# ============================================================
# SOLARGUARD - DAY 42
# Navigation and Top Status Bar
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_DIR / "outputs"


PAGES = [
    "Mission Overview",
    "Space Weather",
    "CME Analysis",
    "Digital Twin",
    "Risk Analysis",
    "Experiments",
    "Reports",
    "Settings",
]


def check_file_status(filename):
    file_path = OUTPUT_DIR / filename
    return file_path.exists()


def get_system_status():
    required_files = {
        "NOAA Data": "day29_noaa_unified_data_2.csv",
        "DBM Results": "day36_integrated_dbm_results_2.csv",
        "Spacecraft Profile": "day37_spacecraft_profile_2.json",
        "Resource Simulation": "day38_resource_simulation_2.csv",
        "Risk Assessment": "day39_hybrid_risk_results_2.csv",
    }

    statuses = {}

    for name, filename in required_files.items():
        statuses[name] = (
            "AVAILABLE"
            if check_file_status(filename)
            else "MISSING"
        )

    return statuses


def render_sidebar():
    st.sidebar.markdown(
        """
        <div style="
            padding: 12px 4px 20px 4px;
            border-bottom: 1px solid #26364a;
        ">
            <div style="
                color: #43d9e8;
                font-size: 24px;
                font-weight: 800;
                letter-spacing: 2px;
            ">
                SOLARGUARD
            </div>
            <div style="
                color: #8295aa;
                font-size: 11px;
                letter-spacing: 1px;
            ">
                SPACE WEATHER INTELLIGENCE
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.sidebar.markdown("### NAVIGATION")

    selected_page = st.sidebar.radio(
        "Select dashboard page",
        PAGES,
        label_visibility="collapsed",
        key="day42_selected_page",
    )

    st.sidebar.divider()

    st.sidebar.caption("SYSTEM INFORMATION")
    st.sidebar.markdown("**Platform:** SolarGuard Prototype")
    st.sidebar.markdown("**Mode:** Research / Simulation")
    st.sidebar.markdown("**Control:** Read-only")

    return selected_page


def render_status_bar():
    now = datetime.now(timezone.utc)

    st.markdown(
        """
        <style>
        .status-container {
            background-color: #101c2c;
            border: 1px solid #263b52;
            border-radius: 8px;
            padding: 13px 18px;
            margin-bottom: 18px;
        }
        .status-title {
            color: #43d9e8;
            font-size: 11px;
            letter-spacing: 1.5px;
        }
        .status-value {
            color: #e6edf5;
            font-size: 15px;
            font-weight: 600;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1.2, 1, 1.2])

    with col1:
        st.markdown(
            f"""
            <div class="status-container">
                <div class="status-title">SYSTEM STATUS</div>
                <div class="status-value">RESEARCH PROTOTYPE</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            f"""
            <div class="status-container">
                <div class="status-title">UTC TIME</div>
                <div class="status-value">
                    {now.strftime("%Y-%m-%d %H:%M:%S")}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col3:
        st.markdown(
            """
            <div class="status-container">
                <div class="status-title">OPERATIONAL MODE</div>
                <div class="status-value">SIMULATION ONLY</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_data_status():
    statuses = get_system_status()

    st.subheader("Data Source Status")

    columns = st.columns(len(statuses))

    for column, (name, status) in zip(columns, statuses.items()):
        with column:
            if status == "AVAILABLE":
                st.success(f"{name}: AVAILABLE")
            else:
                st.warning(f"{name}: MISSING")


def main():
    st.set_page_config(
        page_title="SolarGuard Navigation",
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
            border-right: 1px solid #263b52;
        }

        h1, h2, h3 {
            color: #e6edf5;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    selected_page = render_sidebar()

    render_status_bar()

    st.title(selected_page)

    st.caption(
        "SolarGuard navigation and system status module."
    )

    render_data_status()

    st.divider()

    st.info(
        "This module is a navigation and status demonstration. "
        "It does not control spacecraft or verify live satellite telemetry."
    )


if __name__ == "__main__":
    main()