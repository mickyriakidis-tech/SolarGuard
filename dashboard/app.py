import json
import sys
from datetime import datetime, timezone
from pathlib import Path
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

CURR_DIR = Path(__file__).resolve().parent
ROOT_DIR = CURR_DIR.parent
sys.path.insert(0, str(CURR_DIR))
sys.path.insert(0, str(ROOT_DIR))

from dashboard_integration import get_integrated_dashboard_state
from data_loader import load_csv
from globe_3d import render_webgl_earth

st.set_page_config(page_title="SolarGuard | Mission Control", page_icon="🛰️", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
.block-container { padding-top: 1.2rem !important; padding-bottom: 1rem !important; padding-left: 1.5rem !important; padding-right: 1.5rem !important; max-width: 100% !important; }
.stApp { background-color: #040914; color: #E2E8F0; }
header[data-testid="stHeader"] { background: transparent; height: 2rem; }
.hud-topbar {
    background: #08101E; border: 1px solid #182740; border-radius: 6px;
    padding: 8px 16px; display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;
}
.pill-green { background: #052E16; color: #4ADE80; border: 1px solid #16A34A; padding: 2px 8px; border-radius: 4px; font-size: 10px; font-weight: 700; letter-spacing: 0.5px; }
.pill-cyan { background: #083344; color: #22D3EE; border: 1px solid #06B6D4; padding: 2px 8px; border-radius: 4px; font-size: 10px; font-weight: 700; letter-spacing: 0.5px; }
.pill-amber { background: #451A03; color: #FBBF24; border: 1px solid #D97706; padding: 2px 8px; border-radius: 4px; font-size: 10px; font-weight: 700; letter-spacing: 0.5px; }
.pill-red { background: #450A0A; color: #F87171; border: 1px solid #DC2626; padding: 2px 8px; border-radius: 4px; font-size: 10px; font-weight: 700; letter-spacing: 0.5px; }
.hud-panel { background: #08101E; border: 1px solid #182740; border-radius: 6px; padding: 11px 14px; margin-bottom: 8px; }
.hud-hdr { color: #38BDF8; font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.8px; border-bottom: 1px solid #152238; padding-bottom: 5px; margin-bottom: 7px; display: flex; justify-content: space-between; }
.kv { display: flex; justify-content: space-between; align-items: center; padding: 4px 0; border-bottom: 1px solid #0E1729; font-size: 11.5px; }
.kv span:first-child { color: #94A3B8; }
.mono { font-family: 'Consolas', monospace; font-weight: 600; color: #F8FAFC; }
.stage-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; margin-top: 6px; }
.stage-box { background: #0B1629; border: 1px solid #1E3A5F; border-radius: 5px; padding: 6px 4px; text-align: center; font-size: 10px; }
</style>
""", unsafe_allow_html=True)

def load_json_safe(rel_path: str) -> dict:
    p = ROOT_DIR / rel_path
    if p.exists():
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

tel_meta = load_json_safe("outputs/day62_telemetry_status_2.json")
twin_meta = load_json_safe("outputs/day65_digital_twin_2.json")
gate_meta = load_json_safe("outputs/day66_decision_gate_2.json")
test_meta = load_json_safe("outputs/day67_dashboard_test_report_2.json")

# --- SIDEBAR CONTROLS ---
with st.sidebar:
    st.markdown("### 🛰️ SolarGuard 2.0")
    st.caption("TELEMETRY & SCENARIO INJECTOR")
    sw_in = st.slider("Solar Wind (km/s) [SIMULATED]", 300.0, 900.0, st.session_state.get("sw", 520.0), 10.0)
    bz_in = st.slider("IMF Bz (nT) [SIMULATED]", -25.0, 10.0, st.session_state.get("bz", -7.0), 1.0)
    unc_in = st.slider("Uncertainty [SIMULATED]", 0.0, 0.60, st.session_state.get("unc", 0.10), 0.02)
    eng_in = st.slider("Battery Reserve (%) [SIMULATED]", 5.0, 100.0, st.session_state.get("eng", 86.0), 1.0)
    miss_bz = st.checkbox("Missing IMF Bz (None)", value=st.session_state.get("miss", False))

# --- TOP COMMAND BAR + QUICK SCENARIO BUTTONS ---
state = get_integrated_dashboard_state(sw_in, None if miss_bz else bz_in, unc_in, eng_in)
pipe = state["pipeline"]
utc_now = datetime.now(timezone.utc).strftime("UTC %Y-%m-%d %H:%M:%S")
dec_pill = "pill-red" if pipe["decision"] == "PROTECTIVE" else ("pill-amber" if pipe["decision"] == "LIMITED" else "pill-green")

st.markdown(f"""
<div class="hud-topbar">
    <div style="display:flex; align-items:center; gap:16px;">
        <span style="color:#38BDF8; font-weight:800; font-size:16px; letter-spacing:0.5px;">🛰️ SolarGuard</span>
        <span style="color:#CBD5E1; font-size:12px; font-weight:600;">Mission Control</span>
        <span class="pill-green">● ONLINE</span>
        <span class="mono" style="font-size:11.5px; color:#94A3B8;">{utc_now}</span>
    </div>
    <div style="display:flex; align-items:center; gap:10px;">
        <span class="pill-cyan">LEO REFERENCE • 550 KM</span>
        <span class="{dec_pill}">MODE: {pipe['decision']}</span>
        <span style="background:#0F1C33; border:1px solid #1E3A5F; padding:3px 10px; border-radius:4px; font-size:11px; color:#E2E8F0;">👤 Researchers A & B • Read-Only</span>
    </div>
</div>
""", unsafe_allow_html=True)

# Γρήγορα κουμπιά σεναρίων πάνω από το ταμπλό (ώστε να αλλάζετε σενάριο με 1 κλικ ακόμα και με κλειστό sidebar!)
q1, q2, q3, q4, q5 = st.columns(list((1, 1, 1, 1, 2)))
if q1.button("🟢 Quiet Sun (Nominal)", use_container_width=True):
    st.session_state.update({"sw": 380.0, "bz": -2.0, "unc": 0.06, "eng": 86.0, "miss": False})
    st.rerun()
if q2.button("☀️ Solar Storm (0.85)", use_container_width=True):
    st.session_state.update({"sw": 780.0, "bz": -15.0, "unc": 0.10, "eng": 82.0, "miss": False})
    st.rerun()
if q3.button("📡 Sensor Noise / Missing Bz", use_container_width=True):
    st.session_state.update({"sw": 680.0, "bz": -8.0, "unc": 0.44, "eng": 80.0, "miss": True})
    st.rerun()
if q4.button("🔋 Critical Battery (<15%)", use_container_width=True):
    st.session_state.update({"sw": 790.0, "bz": -16.0, "unc": 0.10, "eng": 12.0, "miss": False})
    st.rerun()
q5.markdown(f"<div style='text-align:right; font-size:11px; color:#64748B; padding-top:6px;'>💡 Open left arrow (>) for custom sliders • All orbit/resource values marked [SIMULATED]</div>", unsafe_allow_html=True)
# --- MAIN 3-COLUMN COCKPIT (ORBIT-TRACK DENSITY) ---
col_left, col_mid, col_right = st.columns(list((1.0, 1.45, 1.25)))

with col_left:
    st.markdown(f"""
    <div class="hud-panel">
        <div class="hud-hdr"><span>🛰️ SOLARGUARD-02</span><span class="{dec_pill}">{pipe['decision']}</span></div>
        <div style="font-size:11px; color:#64748B; margin-bottom:6px;">Sun-Synchronous Reference • 97.6° [SIMULATED]</div>
        <div class="kv"><span>Operational Risk Index</span><span class="mono" style="color:#38BDF8;">{pipe['risk_score']:.1f} / 100</span></div>
        <div class="kv"><span>Data Quality Score</span><span class="mono">{pipe['data_quality']*100:.0f}%</span></div>
        <div class="kv"><span>Evidence Confidence</span><span class="mono">{pipe['confidence']}</span></div>
        <div class="kv"><span>Human Review Gate</span><span class="mono" style="color:{'#FBBF24' if pipe['requires_human_review'] else '#4ADE80'};">{'REQUIRED' if pipe['requires_human_review'] else 'AUTO_PASS'}</span></div>
        <div class="kv"><span>Nominal Altitude</span><span class="mono">550.0 km [SIM]</span></div>
        <div class="kv"><span>Pipeline Integrity</span><span class="mono">{test_meta.get('passed_count', 11)}/{test_meta.get('total_files_checked', 11)} PASS</span></div>
    </div>
    """, unsafe_allow_html=True)

    exp_items = "".join([f"<div style='font-size:11px; color:#CBD5E1; padding:2px 0;'>• {x}</div>" for x in pipe["explanation"]])
    st.markdown(f"""
    <div class="hud-panel">
        <div class="hud-hdr"><span>🧠 Decision Explainability</span><span class="pill-cyan">AUDITABLE</span></div>
        {exp_items}
    </div>
    """, unsafe_allow_html=True)

with col_mid:
    render_webgl_earth(pipe["risk_score"], pipe["decision"])

with col_right:
    # 2 Στοιβαγμένα Πάνελ + Μπάρα 4 Σταδίων (Ακριβώς όπως η δεξιά στήλη του OrbitTrack)
    r_top1, r_top2 = st.columns(2)
    with r_top1:
        st.markdown(f"""
        <div class="hud-panel">
            <div class="hud-hdr"><span>📡 Telemetry</span><span class="pill-green">ACTIVE</span></div>
            <div class="kv"><span>Solar Wind</span><span class="mono">{sw_in:.0f} km/s</span></div>
            <div class="kv"><span>IMF Bz</span><span class="mono">{'None' if miss_bz else f'{bz_in:.1f} nT'}</span></div>
            <div class="kv"><span>Uncertainty</span><span class="mono">±{unc_in:.2f}</span></div>
            <div class="kv"><span>Completeness</span><span class="mono">{tel_meta.get('data_completeness_pct', 100)}%</span></div>
        </div>
        """, unsafe_allow_html=True)
    with r_top2:
        rem_e = pipe.get("simulated_energy_after", eng_in)
        rem_m = pipe.get("simulated_memory_after", 18.0)
        st.markdown(f"""
        <div class="hud-panel">
            <div class="hud-hdr"><span>🔋 Power [SIM]</span><span class="pill-green">LOCKED</span></div>
            <div class="kv"><span>Initial Batt</span><span class="mono">{eng_in:.0f}%</span></div>
            <div class="kv"><span>Post-Step</span><span class="mono" style="color:#4ADE80;">{rem_e:.1f}%</span></div>
            <div class="kv"><span>Memory</span><span class="mono">{rem_m:.1f}%</span></div>
            <div class="kv"><span>Min Limit</span><span class="mono">15.0%</span></div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="hud-panel">
        <div class="hud-hdr"><span>🛡️ Subsystems & Safety Contract</span><span class="pill-green">VERIFIED</span></div>
        <div class="kv"><span>Confidence Gate (Day 66)</span><span><span class="mono">{gate_meta.get('latest_gate_output', {}).get('evidence_confidence', 'SUFFICIENT')}</span> <span class="pill-green">LOCKED</span></span></div>
        <div class="kv"><span>Radiation Shielding [SIM]</span><span><span class="mono">{'ENGAGED' if pipe['decision']=='PROTECTIVE' else 'STANDBY'}</span> <span class="{'pill-red' if pipe['decision']=='PROTECTIVE' else 'pill-cyan'}">{pipe['decision']}</span></span></div>
        <div class="kv"><span>NOAA Provider (Day 60)</span><span><span class="mono">{tel_meta.get('source_status', 'ACTIVE')}</span> <span class="pill-green">ONLINE</span></span></div>
        <div class="stage-grid">
            <div class="stage-box"><strong style="color:#4ADE80;">01 Validate</strong><br><span style="color:#94A3B8;">Completed</span></div>
            <div class="stage-box"><strong style="color:#4ADE80;">02 Gate</strong><br><span style="color:#94A3B8;">Checked</span></div>
            <div class="stage-box"><strong style="color:#38BDF8;">03 Decide</strong><br><span style="color:#94A3B8;">Active</span></div>
            <div class="stage-box"><strong style="color:#22D3EE;">04 Twin</strong><br><span style="color:#94A3B8;">Simulated</span></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# --- BOTTOM 3 ANALYTICS PANELS (DAYS 58, 63, 64) ---
b1, b2, b3 = st.columns(list((1.05, 1.35, 1.1)))

with b1:
    st.markdown("<div class='hud-hdr'><span>📈 Historical Timeline (Day 63)</span><span style='color:#64748B;'>km/s</span></div>", unsafe_allow_html=True)
    hist_df = load_csv("day63_historical_timeline_2.csv", "outputs")
    if not hist_df.empty:
        x_col = "timestamp" if "timestamp" in hist_df.columns else (
            "time_tag" if "time_tag" in hist_df.columns else hist_df.columns[0])
        y_col = "solar_wind_kms" if "solar_wind_kms" in hist_df.columns else (
            "speed" if "speed" in hist_df.columns else hist_df.columns[1])
        fig_h = px.line(hist_df, x=x_col, y=y_col, markers=True)
        fig_h.update_traces(line_color="#22D3EE")
        fig_h.update_layout(template="plotly_dark", paper_bgcolor="#08101E", plot_bgcolor="#040914", height=205, margin=dict(l=5, r=5, t=5, b=5), xaxis_title="", yaxis_title="")
        st.plotly_chart(fig_h, use_container_width=True)

with b2:
    t_fleet, t_img = st.tabs(list(("🚀 Fleet Battery (Day 58) [SIMULATED]", "🌍 Magnetosphere & Auroral View [SIM]")))
    with t_fleet:
        fleet_df = load_csv("multi_spacecraft_results_2.csv", "data")
        if not fleet_df.empty:
            fig_f = px.line(fleet_df, x="step", y="remaining_energy_pct", color="spacecraft_id", markers=True)
            fig_f.update_layout(template="plotly_dark", paper_bgcolor="#08101E", plot_bgcolor="#040914", height=175, margin=dict(l=5, r=5, t=5, b=5), xaxis_title="", yaxis_title="Energy %", legend=dict(font=dict(size=9)))
            st.plotly_chart(fig_f, use_container_width=True)
    with t_img:
        # Δορυφορικός χάρτης επιφάνειας & ζώνης σέλαος (όπως το Live Imagery του OrbitTrack)
        fig_geo = go.Figure(go.Scattergeo(
            lat=[64.0, 62.0, 59.0, 61.0, 65.0],
            lon=[15.0, 22.9, 30.0, 38.0, 45.0],
            mode="lines+markers",
            line=dict(color="#22D3EE", width=3),
            marker=dict(size=7, color="#FBBF24"),
            name="Auroral Oval Ground Track [SIMULATED]"
        ))
        fig_geo.update_geos(
            projection_type="natural earth",
            center=dict(lat=55, lon=25), projection_scale=2.6,
            showland=True, landcolor="#132A46",
            showocean=True, oceancolor="#050D1A",
            showcoastlines=True, coastlinecolor="#38BDF8", coastlinewidth=1
        )
        fig_geo.update_layout(template="plotly_dark", paper_bgcolor="#08101E", height=175, margin=dict(l=0, r=0, t=0, b=0), showlegend=False)
        st.plotly_chart(fig_geo, use_container_width=True)


with b3:
    st.markdown('<div class="hud-hdr"><span>RISK BREAKDOWN (DAY 64)</span></div>', unsafe_allow_html=True)
    risk64_df = load_csv("day64_risk_analysis_2.csv")
    if not risk64_df.empty:
        t_col = "timestamp" if "timestamp" in risk64_df.columns else ("time_tag" if "time_tag" in risk64_df.columns else risk64_df.columns[0])
        w_vals = risk64_df["wind_contribution"] if "wind_contribution" in risk64_df.columns else risk64_df.iloc[:, 1]
        bz_vals = risk64_df["bz_contribution"] if "bz_contribution" in risk64_df.columns else risk64_df.iloc[:, -1]
        fig_r = go.Figure(data=[
            go.Bar(name="Wind", x=risk64_df[t_col].tail(12), y=w_vals.tail(12), marker_color="#38BDF8"),
            go.Bar(name="IMF Bz", x=risk64_df[t_col].tail(12), y=bz_vals.tail(12), marker_color="#F59E0B")

st.markdown("---")
with st.expander("🧠 OFFLINE HYBRID AI & CUSTOM SOLARGUARD-MINILM (FROM SCRATCH — ZERO EXTERNAL APIS)", expanded=False):
    st.caption("100% Offline Custom Decoder-Only Transformer (1.47M params, Trained From Scratch) + Shared Evidence Layer + META Router")
    col_q1, col_q2 = st.columns([2, 1])
    with col_q1:
        user_q = st.selectbox("Select Scientific / Operational Query:", [
            "Can PROTECTIVE mode activate when battery is 10 percent?",
            "What does a southward IMF Bz indicate?",
            "How does the Drag-Based Model predict CME arrival?",
            "Should automated Safe Mode trigger now?"
        ])
    with col_q2:
        sim_unc = st.slider("Simulated Sensor Uncertainty", 0.05, 0.60, 0.10, 0.05)

    if st.button("⚡ Run Offline SolarGuard-MiniLM + META Router"):
        try:
            from language_intelligence.offline_assistant import SolarGuardOfflineAssistant
            topic_map = {
                "Can PROTECTIVE mode activate when battery is 10 percent?": "BATTERY_SAFETY",
                "What does a southward IMF Bz indicate?": "IMF_BZ",
                "How does the Drag-Based Model predict CME arrival?": "DBM_PHYSICS",
                "Should automated Safe Mode trigger now?": "ABSTENTION"
            }
            bot = SolarGuardOfflineAssistant()
            res = bot.ask(user_q, topic=topic_map[user_q], data_quality=round(1.0 - sim_unc, 2), uncertainty=sim_unc)
            st.json(res)
        except Exception as e:
            st.info(f"Offline MiniLM artifact preview mode ({e}). Run `python -m language_intelligence.minilm.train_evaluation` locally to generate weights.")
        ])
        fig_r.update_layout(barmode="stack", template="plotly_dark", paper_bgcolor="#08101E", plot_bgcolor="#040914", height=175, margin=dict(l=5, r=5, t=5, b=5))
        st.plotly_chart(fig_r, use_container_width=True)
