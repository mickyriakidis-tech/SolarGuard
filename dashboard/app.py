import csv
import sys
from pathlib import Path
import streamlit as st

# Προσθήκη του φακέλου dashboard και του root στο path
CURR_DIR = Path(__file__).resolve().parent
ROOT_DIR = CURR_DIR.parent
sys.path.insert(0, str(CURR_DIR))
sys.path.insert(0, str(ROOT_DIR))

from theme import COLORS, PAGE_TITLE, LAYOUT
from components import section_title, metric_card, status_banner
from tests.test_integration import run_integrated_pipeline

st.set_page_config(page_title=PAGE_TITLE, page_icon="🛰️", layout=LAYOUT)

st.markdown(f"""
<style>
.stApp {{
    background-color: {COLORS['background']};
    color: {COLORS['text']};
}}
div[data-testid="stMetric"] {{
    background-color: {COLORS['surface']};
    border: 1px solid #1E293B;
    border-radius: 8px;
    padding: 12px 16px;
}}
</style>
""", unsafe_allow_html=True)

def load_csv_safe(rel_path: str) -> list[dict]:
    p = ROOT_DIR / rel_path
    if not p.exists():
        return []
    with open(p, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))

# --- HEADER & READ-ONLY NOTICE ---
st.title("SOLARGUARD 2.0 — Space Weather Intelligence")
st.caption("Research Decision-Support & Analytics Dashboard (Read-Only Monitoring — Does not control live spacecraft)")

# --- SIDEBAR: SCENARIO SELECTOR (SIMULATED INPUTS) ---
with st.sidebar:
    st.header("🛰️ Scenario Inspector")
    st.caption("Select input conditions to inspect pipeline behavior [SIMULATED]:")
    sw_input = st.slider("Solar Wind Speed (km/s) [SIMULATED]", 300.0, 900.0, 520.0, 10.0)
    bz_input = st.slider("IMF Bz Component (nT) [SIMULATED]", -25.0, 10.0, -7.0, 1.0)
    unc_input = st.slider("Forecast Uncertainty [SIMULATED]", 0.0, 0.60, 0.10, 0.02)
    eng_input = st.slider("Spacecraft Energy (%) [SIMULATED]", 5.0, 100.0, 80.0, 5.0)
    missing_bz = st.checkbox("Simulate Missing IMF Bz Measurement")

    res = run_integrated_pipeline(
        {"solar_wind": sw_input, "imf_bz": None if missing_bz else bz_input, "uncertainty": unc_input},
        energy=eng_input
    )

# === A. SYSTEM OVERVIEW ===
section_title("A. System Overview", "Current operational assessment and Confidence Gate status [SIMULATED INPUT]")
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    metric_card("Risk Score", f"{res['risk_score']:.1f} / 100", "Operational index (0-100)", "Risk Engine")
with c2:
    metric_card("Data Quality", f"{res['data_quality']*100:.0f}%", "Input completeness & validity", "Data Pipeline")
with c3:
    metric_card("Uncertainty", f"{unc_input:.2f}", "Measurement uncertainty level", "Uncertainty Eval")
with c4:
    metric_card("Confidence Level", res["confidence"], "Evidence sufficiency state", "Confidence Gate")
with c5:
    metric_card("Decision Status", res["decision"], "Recommended spacecraft mode", "Decision Engine")

status_banner(res["decision"], res["confidence"], res["requires_human_review"], res["explanation"])
st.divider()

# === B. SPACE WEATHER MONITORING & C. RISK ANALYSIS ===
col_b, col_c = st.columns(2)

with col_b:
    section_title("B. Space Weather Monitoring", "Solar Wind & Risk progression across stability experiments")
    stab_data = load_csv_safe("outputs/decision_stability.csv")
    if stab_data:
        st.line_chart(
            {f"{r['solar_wind_kms']} km/s": float(r["risk_score"]) for r in stab_data},
            color=COLORS["primary"]
        )
        st.caption("Source: `outputs/decision_stability.csv` [SIMULATED]")
    else:
        st.warning("Missing data: Run `advanced_robustness.py` to generate `outputs/decision_stability.csv`.")

with col_c:
    section_title("C. Risk & Noise Sensitivity Analysis", "Risk Score variation under synthetic noise perturbations")
    noise_data = load_csv_safe("outputs/noise_experiments.csv")
    if noise_data:
        st.bar_chart(
            {r["noise_level"]: float(r["noisy_risk"]) for r in noise_data},
            color=COLORS["uncertainty"]
        )
        st.caption("Source: `outputs/noise_experiments.csv` [SIMULATED]")
    else:
        st.warning("Missing data: Run `advanced_robustness.py` to generate `outputs/noise_experiments.csv`.")

st.divider()

# === D. DIGITAL TWIN & E. RESEARCH ANALYTICS ===
col_d, col_e = st.columns(2)

with col_d:
    section_title("D. Digital Twin Resource Evolution [SIMULATED]", "Hypothetical energy & memory evolution across profiles")
    dt_data = load_csv_safe("outputs/digital_twin_robustness.csv")
    if dt_data:
        st.dataframe(dt_data, use_container_width=True)
        st.caption("Source: `outputs/digital_twin_robustness.csv` — Hypothetical simulation parameters [SIMULATED]")
    else:
        st.warning("Missing data: `outputs/digital_twin_robustness.csv` not found.")

with col_e:
    section_title("E. Research Analytics (Baseline vs. SolarGuard)", "Comparative robustness & benchmark performance")
    rob_data = load_csv_safe("outputs/robustness_results.csv")
    if rob_data:
        st.dataframe(rob_data, use_container_width=True)
        st.caption("Source: `outputs/robustness_results.csv` (Verified Experimental Output)")
    else:
        st.warning("Missing data: `outputs/robustness_results.csv` not found.")

st.divider()

# === F. DECISION HISTORY (AUDIT TRAIL) ===
section_title("F. Decision History & Audit Trail", "Chronological log of decisions, confidence levels, and human review events")
audit_data = load_csv_safe("solarguard_audit.csv") or load_csv_safe("data/solarguard_audit.csv")
if audit_data:
    st.dataframe(list(reversed(audit_data)), use_container_width=True)
    st.caption("Source: `solarguard_audit.csv`")
else:
    st.info("No historical audit records found. Run `final_demo.py` to populate audit logs.")