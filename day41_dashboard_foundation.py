from pathlib import Path
from datetime import datetime, timezone

import json
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go


# ============================================================
# SOLARGUARD - DAY 41
# Streamlit Foundation and Dark Mission-Control Interface
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_DIR / "outputs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CONTRACT_FILE = OUTPUT_DIR / "day40_dashboard_data_contract_2.json"
INVENTORY_FILE = OUTPUT_DIR / "day40_dashboard_inventory_2.csv"
NOAA_FILE = OUTPUT_DIR / "day29_noaa_unified_data_2.csv"
RISK_FILE = OUTPUT_DIR / "day39_hybrid_risk_results_2.csv"


# ------------------------------------------------------------
# 1. Streamlit configuration
# ------------------------------------------------------------

st.set_page_config(
    page_title="SolarGuard | Mission Control",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ------------------------------------------------------------
# 2. Global CSS
# ------------------------------------------------------------

st.markdown(
    """
    <style>
    .stApp {
        background-color: #07111f;
        color: #e6f1ff;
    }

    [data-testid="stSidebar"] {
        background-color: #0b192b;
        border-right: 1px solid #18334d;
    }

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span {
        color: #c6d9eb;
    }

    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        max-width: 100%;
    }

    h1, h2, h3 {
        color: #e8f4ff;
    }

    .topbar {
        background: linear-gradient(90deg, #10243b, #0b1a2c);
        border: 1px solid #1c3c59;
        border-radius: 10px;
        padding: 14px 20px;
        margin-bottom: 20px;
    }

    .brand {
        font-size: 24px;
        font-weight: 800;
        color: #48d7ff;
        letter-spacing: 2px;
    }

    .subtitle {
        color: #8ca9c4;
        font-size: 12px;
        letter-spacing: 1px;
    }

    .panel {
        background-color: #0d1d30;
        border: 1px solid #1b3853;
        border-radius: 10px;
        padding: 16px;
        min-height: 120px;
    }

    .panel-title {
        color: #8ca9c4;
        font-size: 12px;
        letter-spacing: 1px;
        text-transform: uppercase;
        margin-bottom: 8px;
    }

    .metric-value {
        color: #eaf6ff;
        font-size: 27px;
        font-weight: 700;
    }

    .metric-note {
        color: #7694af;
        font-size: 11px;
        margin-top: 5px;
    }

    .status-line {
        color: #8ca9c4;
        font-size: 12px;
    }

    .section-heading {
        color: #48d7ff;
        font-size: 14px;
        font-weight: 700;
        letter-spacing: 1.2px;
        margin-top: 8px;
        margin-bottom: 10px;
    }

    .info-box {
        background-color: #10243a;
        border-left: 3px solid #39bfe8;
        padding: 12px;
        border-radius: 5px;
        color: #b9d1e5;
        font-size: 13px;
    }

    div[data-testid="stMetric"] {
        background-color: #0d1d30;
        border: 1px solid #1b3853;
        padding: 12px;
        border-radius: 9px;
    }

    div[data-testid="stPlotlyChart"] {
        border: 1px solid #1b3853;
        border-radius: 9px;
        padding: 5px;
        background-color: #0b192b;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# ------------------------------------------------------------
# 3. Data loading functions
# ------------------------------------------------------------

@st.cache_data(ttl=60)
def load_csv(path_string):
    path = Path(path_string)

    if not path.exists():
        return None

    try:
        return pd.read_csv(path)
    except Exception:
        return None


@st.cache_data(ttl=60)
def load_json(path_string):
    path = Path(path_string)

    if not path.exists():
        return None

    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception:
        return None


def get_file_status(path):
    return "AVAILABLE" if path.exists() else "MISSING"


# ------------------------------------------------------------
# 4. Load project data
# ------------------------------------------------------------

contract = load_json(str(CONTRACT_FILE))
inventory = load_csv(str(INVENTORY_FILE))
noaa_data = load_csv(str(NOAA_FILE))
risk_data = load_csv(str(RISK_FILE))

noaa_status = get_file_status(NOAA_FILE)
risk_status = get_file_status(RISK_FILE)
contract_status = get_file_status(CONTRACT_FILE)


# ------------------------------------------------------------
# 5. Earth visualization function
# ------------------------------------------------------------

def create_earth_figure():
    """
    Create a stylized 3D Earth sphere.
    This is a visual context model, not a geographic map.
    """

    longitude = np.linspace(0, 2 * np.pi, 100)
    latitude = np.linspace(-np.pi / 2, np.pi / 2, 60)

    lon_grid, lat_grid = np.meshgrid(longitude, latitude)

    x = np.cos(lat_grid) * np.cos(lon_grid)
    y = np.cos(lat_grid) * np.sin(lon_grid)
    z = np.sin(lat_grid)

    figure = go.Figure()

    figure.add_trace(
        go.Surface(
            x=x,
            y=y,
            z=z,
            surfacecolor=z,
            colorscale=[
                [0.0, "#071c35"],
                [0.35, "#124a78"],
                [0.65, "#1676a5"],
                [1.0, "#65c7e8"]
            ],
            showscale=False,
            opacity=1.0,
            lighting=dict(
                ambient=0.45,
                diffuse=0.8,
                specular=0.35,
                roughness=0.7
            ),
            lightposition=dict(
                x=2,
                y=2,
                z=1
            ),
            hoverinfo="skip"
        )
    )

    # Add latitude and longitude reference lines.
    for lat_deg in [-60, -30, 0, 30, 60]:
        lat_rad = np.radians(lat_deg)
        line_lon = np.linspace(0, 2 * np.pi, 100)

        line_x = np.cos(lat_rad) * np.cos(line_lon)
        line_y = np.cos(lat_rad) * np.sin(line_lon)
        line_z = np.full_like(line_lon, np.sin(lat_rad))

        figure.add_trace(
            go.Scatter3d(
                x=line_x,
                y=line_y,
                z=line_z,
                mode="lines",
                line=dict(color="#5bb8d8", width=1),
                hoverinfo="skip",
                showlegend=False
            )
        )

    for lon_deg in range(0, 180, 30):
        lon_rad = np.radians(lon_deg)
        line_lat = np.linspace(-np.pi / 2, np.pi / 2, 100)

        line_x = np.cos(line_lat) * np.cos(lon_rad)
        line_y = np.cos(line_lat) * np.sin(lon_rad)
        line_z = np.sin(line_lat)

        figure.add_trace(
            go.Scatter3d(
                x=line_x,
                y=line_y,
                z=line_z,
                mode="lines",
                line=dict(color="#5bb8d8", width=1),
                hoverinfo="skip",
                showlegend=False
            )
        )

    figure.update_layout(
        height=430,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="#0b192b",
        scene=dict(
            bgcolor="#0b192b",
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            zaxis=dict(visible=False),
            aspectmode="cube",
            camera=dict(
                eye=dict(x=1.6, y=1.6, z=1.0)
            )
        ),
        showlegend=False
    )

    return figure


# ------------------------------------------------------------
# 6. Sidebar navigation
# ------------------------------------------------------------

with st.sidebar:

    st.markdown(
        """
        <div style="padding: 10px 0 20px 0;">
            <div class="brand">SOLARGUARD</div>
            <div class="subtitle">SPACE WEATHER INTELLIGENCE</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("---")

    selected_page = st.radio(
        "NAVIGATION",
        [
            "Mission Overview",
            "Space Weather",
            "CME Analysis",
            "Digital Twin",
            "Risk Analysis",
            "Experiments",
            "Reports",
            "Settings"
        ],
        index=0
    )

    st.markdown("---")
    st.markdown("**SYSTEM INFORMATION**")

    st.caption("Application: SolarGuard")
    st.caption("Environment: Research Prototype")
    st.caption("Mode: Read-only Dashboard")

    st.markdown("---")
    st.caption("Dashboard Foundation | Version 1.0")


# ------------------------------------------------------------
# 7. Top status bar
# ------------------------------------------------------------

current_time = datetime.now(timezone.utc)

st.markdown(
    f"""
    <div class="topbar">
        <div style="display:flex; justify-content:space-between;
                    align-items:center; flex-wrap:wrap; gap:12px;">
            <div>
                <div class="brand">SOLARGUARD</div>
                <div class="subtitle">
                    SPACE WEATHER DECISION SUPPORT SYSTEM
                </div>
            </div>

            <div style="text-align:right;">
                <div style="color:#48d7ff;font-size:13px;">
                    MISSION CONTROL
                </div>
                <div class="status-line">
                    UTC: {current_time.strftime("%Y-%m-%d %H:%M:%S")}
                </div>
                <div class="status-line">
                    Environment: Simulation / Research
                </div>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


# ------------------------------------------------------------
# 8. Page heading
# ------------------------------------------------------------

st.markdown(
    f"""
    <div class="section-heading">
        {selected_page.upper()}
    </div>
    """,
    unsafe_allow_html=True
)


# ------------------------------------------------------------
# 9. Mission Overview and Space Weather
# ------------------------------------------------------------

if selected_page == "Mission Overview":

    st.markdown("## Mission Overview")

    st.caption(
        "Integrated view of available space-weather and "
        "simulation outputs."
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("NOAA DATA", noaa_status)

    with col2:
        st.metric("RISK OUTPUT", risk_status)

    with col3:
        st.metric("DATA CONTRACT", contract_status)

    with col4:
        if inventory is not None and "status" in inventory.columns:
            available_count = int(
                (inventory["status"] == "AVAILABLE").sum()
            )
            total_count = len(inventory)
            st.metric(
                "AVAILABLE DATASETS",
                f"{available_count}/{total_count}"
            )
        else:
            st.metric("AVAILABLE DATASETS", "UNKNOWN")

    st.markdown("---")

    left_column, right_column = st.columns([2.2, 1], gap="large")

    with left_column:

        st.markdown("### Earth and Space Weather Context")

        earth_figure = create_earth_figure()

        st.plotly_chart(
            earth_figure,
            width="stretch",
            config={"displayModeBar": False}
        )

        st.caption(
            "Stylized 3D Earth visualization for geographic context. "
            "It does not show live spacecraft tracking or CME trajectories."
        )

    with right_column:

        st.markdown("### System Status")

        st.markdown(
            f"""
            <div class="panel">
                <div class="panel-title">NOAA DATA PIPELINE</div>
                <div class="metric-value" style="font-size:19px;">
                    {noaa_status}
                </div>
                <div class="metric-note">
                    Local dataset availability
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.write("")

        st.markdown(
            f"""
            <div class="panel">
                <div class="panel-title">HYBRID RISK OUTPUT</div>
                <div class="metric-value" style="font-size:19px;">
                    {risk_status}
                </div>
                <div class="metric-note">
                    Local model output availability
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.write("")

        st.markdown(
            """
            <div class="info-box">
                <b>System mode</b><br>
                Research prototype<br>
                Read-only visualization<br>
                Human review remains mandatory
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("---")
    st.markdown("### Latest Available Space Weather Observations")

    if noaa_data is not None and not noaa_data.empty:

        required_columns = ["speed", "bz_gsm"]

        if all(column in noaa_data.columns for column in required_columns):

            speed_values = pd.to_numeric(
                noaa_data["speed"],
                errors="coerce"
            ).dropna()

            bz_values = pd.to_numeric(
                noaa_data["bz_gsm"],
                errors="coerce"
            ).dropna()

            metric_col1, metric_col2 = st.columns(2)

            with metric_col1:
                if not speed_values.empty:
                    st.metric(
                        "Latest Solar Wind Speed",
                        f"{speed_values.iloc[-1]:.1f} km/s"
                    )
                else:
                    st.metric("Latest Solar Wind Speed", "Unavailable")

            with metric_col2:
                if not bz_values.empty:
                    st.metric(
                        "Latest IMF Bz",
                        f"{bz_values.iloc[-1]:.2f} nT"
                    )
                else:
                    st.metric("Latest IMF Bz", "Unavailable")

        else:
            st.warning(
                "The NOAA dataset does not contain the expected columns."
            )

    else:
        st.warning(
            "NOAA observations are unavailable. "
            "No substitute measurements will be generated."
        )


elif selected_page == "Space Weather":

    st.markdown("## Space Weather")

    if noaa_data is None or noaa_data.empty:

        st.warning("NOAA data is currently unavailable.")

    else:

        if "speed" in noaa_data.columns:

            speed_data = pd.to_numeric(
                noaa_data["speed"],
                errors="coerce"
            )

            st.markdown("### Solar Wind Speed")
            st.line_chart(speed_data)

        if "bz_gsm" in noaa_data.columns:

            bz_data = pd.to_numeric(
                noaa_data["bz_gsm"],
                errors="coerce"
            )

            st.markdown("### IMF Bz")
            st.line_chart(bz_data)

        st.caption(
            "These charts display available local observations. "
            "They are not forecasts."
        )

# STOP HERE ONLY TEMPORARILY.
# Paste Part 2 directly below this line.

# ------------------------------------------------------------
# 10. CME Analysis page
# ------------------------------------------------------------

elif selected_page == "CME Analysis":

    st.markdown("## CME Analysis")

    cme_file = OUTPUT_DIR / "day36_integrated_dbm_results_2.csv"
    cme_data = load_csv(str(cme_file))

    if cme_data is None or cme_data.empty:

        st.warning("Integrated DBM data is unavailable.")

    else:

        if (
            "time_hours" in cme_data.columns
            and "velocity_km_s" in cme_data.columns
        ):

            figure = go.Figure()

            figure.add_trace(
                go.Scatter(
                    x=cme_data["time_hours"],
                    y=cme_data["velocity_km_s"],
                    mode="lines",
                    name="DBM Velocity",
                    line=dict(color="#48d7ff", width=3)
                )
            )

            figure.update_layout(
                title="Simulated CME Velocity",
                xaxis_title="Simulation Time (hours)",
                yaxis_title="Velocity (km/s)",
                template="plotly_dark",
                paper_bgcolor="#0b192b",
                plot_bgcolor="#0b192b",
                height=400
            )

            st.plotly_chart(
                figure,
                width="stretch"
            )

        else:

            st.warning(
                "The DBM dataset does not contain the required columns."
            )

            st.write("Available columns:", list(cme_data.columns))

    st.caption(
        "The DBM output is a simplified simulation, "
        "not a verified real-event CME forecast."
    )


# ------------------------------------------------------------
# 11. Digital Twin page
# ------------------------------------------------------------

elif selected_page == "Digital Twin":

    st.markdown("## Spacecraft Digital Twin")

    profile_file = OUTPUT_DIR / "day37_spacecraft_profile_2.json"
    profile = load_json(str(profile_file))

    if profile is None:

        st.warning("Spacecraft profile is unavailable.")

    else:

        st.info(
            "This is a hypothetical spacecraft configuration "
            "used for simulation experiments."
        )

        st.json(profile)

    resource_file = OUTPUT_DIR / "day38_resource_simulation_2.csv"
    resource_data = load_csv(str(resource_file))

    if resource_data is not None and not resource_data.empty:

        st.markdown("### Resource Simulation")

        st.dataframe(
            resource_data.tail(20),
            width="stretch"
        )

        if "scenario" in resource_data.columns:

            selected_scenario = st.selectbox(
                "Select simulation scenario",
                sorted(resource_data["scenario"].dropna().unique())
            )

            scenario_data = resource_data[
                resource_data["scenario"] == selected_scenario
            ]

            numeric_columns = [
                column for column in scenario_data.columns
                if pd.api.types.is_numeric_dtype(scenario_data[column])
            ]

            if numeric_columns:

                st.markdown("### Scenario Data")

                st.line_chart(
                    scenario_data.set_index(
                        "time_hours"
                    )[numeric_columns]
                    if "time_hours" in scenario_data.columns
                    else scenario_data[numeric_columns]
                )

    else:

        st.warning("Resource simulation data is unavailable.")


# ------------------------------------------------------------
# 12. Risk Analysis page
# ------------------------------------------------------------

elif selected_page == "Risk Analysis":

    st.markdown("## Risk Analysis")

    if risk_data is None or risk_data.empty:

        st.warning("Hybrid risk results are unavailable.")

    else:

        st.dataframe(
            risk_data,
            width="stretch"
        )

        st.caption(
            "Risk outputs are prototype indicators. "
            "They are not calibrated event probabilities."
        )

        numeric_columns = [
            column for column in risk_data.columns
            if pd.api.types.is_numeric_dtype(risk_data[column])
        ]

        if numeric_columns:

            st.markdown("### Available Numeric Risk Indicators")

            st.bar_chart(
                risk_data[numeric_columns].tail(20)
            )


# ------------------------------------------------------------
# 13. Experiments page
# ------------------------------------------------------------

elif selected_page == "Experiments":

    st.markdown("## Experiments")

    experiment_files = [
        "day34_physics_validation_2.csv",
        "day35_dbm_testing_summary_2.csv",
        "day33_cme_summary_2.csv"
    ]

    for filename in experiment_files:

        file_path = OUTPUT_DIR / filename
        experiment_data = load_csv(str(file_path))

        with st.expander(filename):

            if experiment_data is None:

                st.warning("Dataset unavailable.")

            else:

                st.dataframe(
                    experiment_data,
                    width="stretch"
                )


# ------------------------------------------------------------
# 14. Reports page
# ------------------------------------------------------------

elif selected_page == "Reports":

    st.markdown("## Reports")

    report_files = sorted(
        OUTPUT_DIR.glob("*report_2.txt")
    )

    if not report_files:

        st.info("No report files were found.")

    else:

        for report_file in report_files:

            with st.expander(report_file.name):

                try:

                    content = report_file.read_text(
                        encoding="utf-8"
                    )

                    st.text(content)

                except Exception:

                    st.error("Unable to read this report.")


# ------------------------------------------------------------
# 15. Settings page
# ------------------------------------------------------------

elif selected_page == "Settings":

    st.markdown("## Settings")

    st.markdown("### Application Information")

    st.write("Project: SolarGuard")
    st.write("Version: 1.0")
    st.write("Interface: Streamlit")
    st.write("Visualization: Plotly")
    st.write("Operating mode: Read-only")

    st.markdown("### Data Sources")

    st.write(f"NOAA dataset: {noaa_status}")
    st.write(f"Risk dataset: {risk_status}")
    st.write(f"Data contract: {contract_status}")

    st.markdown("### Data Contract")

    if contract is not None:

        st.json({
            "version": contract.get("version"),
            "dataset_count": len(
                contract.get("datasets", [])
            ),
            "section_count": len(
                contract.get("dashboard_sections", [])
            )
        })

    else:

        st.warning("Dashboard data contract is unavailable.")


# ------------------------------------------------------------
# 16. Footer
# ------------------------------------------------------------

st.markdown("---")

st.markdown(
    """
    <div style="text-align:center;color:#64839f;font-size:11px;">
        SOLARGUARD | SPACE WEATHER RESEARCH PROTOTYPE<br>
        Read-only interface | Human oversight required
    </div>
    """,
    unsafe_allow_html=True
)