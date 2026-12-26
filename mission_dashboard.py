import csv
import io
import math
import streamlit as st
import streamlit.components.v1 as components
from pathlib import Path

st.set_page_config(
    page_title="SolarGuard 2.0 | Aerospace Mission Control",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM CSS: ORBIT-TRACK AEROSPACE DARK UI ---
st.markdown("""
<style>
    .stApp { background-color: #060b14; }
    .top-bar {
        background-color: #0b121e;
        border: 1px solid #1e2d42;
        border-radius: 8px;
        padding: 12px 20px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 16px;
    }
    .badge-online {
        background-color: #064e3b;
        color: #34d399;
        border: 1px solid #10b981;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.8px;
    }
    .badge-warn {
        background-color: #78350f;
        color: #fbbf24;
        border: 1px solid #f59e0b;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 11px;
        font-weight: 700;
    }
    .panel-box {
        background-color: #0b121e;
        border: 1px solid #1e2d42;
        border-radius: 8px;
        padding: 14px 16px;
        margin-bottom: 12px;
    }
    .panel-header {
        color: #94a3b8;
        font-size: 12px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1px;
        border-bottom: 1px solid #1e2d42;
        padding-bottom: 6px;
        margin-bottom: 10px;
    }
    .kv-row {
        display: flex;
        justify-content: space-between;
        padding: 5px 0;
        border-bottom: 1px solid #131d2e;
        font-size: 13px;
    }
    .kv-label { color: #64748b; }
    .kv-val { color: #e2e8f0; font-family: monospace; font-weight: 600; }
    div[data-testid="stMetric"] {
        background-color: #0b121e;
        border: 1px solid #1e2d42;
        border-radius: 8px;
        padding: 10px 14px;
    }
</style>
""", unsafe_allow_html=True)

def compute_decision(risk: float, qual: int, unc: float, eng: float):
    if eng < 15.0:
        return "PROTECTIVE", "BLOCKED", "Hard Safety Constraint: Battery below 15% critical threshold.", "error"
    if qual < 60 or unc > 0.35:
        return "LIMITED", "HUMAN_REVIEW", "Confidence Gate Triggered: Degraded telemetry or sensor noise.", "info"
    if risk >= 0.70 or eng < 30.0:
        return "PROTECTIVE", "HUMAN_REVIEW", "Severe solar radiation risk or low energy reserve.", "warning"
    if risk >= 0.40:
        return "LIMITED", "HUMAN_REVIEW", "Moderate solar activity — conservative profile advised.", "info"
    return "NORMAL", "AUTO_PASS", "All orbital, telemetry, and energy parameters nominal.", "success"

# --- SIDEBAR: LIVE SIMULATOR (ΟΠΩΣ ΤΟ ΑΡΙΣΤΕΡΟ ΜΕΝΟΥ ΤΗΣ ΕΙΚΟΝΑΣ) ---
with st.sidebar:
    st.markdown("### 🛰️ SolarGuard 2.0")
    st.caption("SPACE WEATHER MISSION CONTROL")
    st.divider()
    st.markdown("**🎛️ LIVE TELEMETRY SIMULATOR**")
    sim_risk = st.slider("Solar Storm Risk Index", 0.0, 1.0, 0.25, 0.05)
    sim_qual = st.slider("Telemetry Quality (%)", 0, 100, 95, 2)
    sim_unc = st.slider("Forecast Uncertainty", 0.0, 0.60, 0.08, 0.02)
    sim_eng = st.slider("Battery Reserves (%)", 0, 100, 86, 2)

    act, stat, rsn, lvl = compute_decision(sim_risk, sim_qual, sim_unc, sim_eng)
    st.divider()
    st.markdown("**🟢 NETWORK & GROUND STATION**")
    st.caption("● Ground Station: Thessaloniki / ESA Link\n● Telemetry Stream: ACTIVE (12.6 Mbps)")
    if st.button("🔄 Sync Mission Logs", use_container_width=True):
        st.rerun()

# --- TOP NAVIGATION BAR ---
st.markdown(f"""
<div class="top-bar">
    <div>
        <span style="color:#00e5ff; font-weight:800; font-size:18px;">🛰️ SOLARGUARD-02</span>
        <span style="color:#64748b; font-size:13px; margin-left:12px;">Sun-Synchronous Orbit • 98.7° Inclination • Alt 542.6 km</span>
    </div>
    <div>
        <span class="badge-online">● MISSION CONTROL ONLINE</span>
        <span class="badge-warn" style="margin-left:8px;">MODE: {act}</span>
    </div>
</div>
""", unsafe_allow_html=True)
# --- ΚΕΝΤΡΙΚΗ ΔΙΑΤΑΞΗ 3 ΣΤΗΛΩΝ (ΑΚΡΙΒΩΣ ΟΠΩΣ ΤΟ SCREENSHOT) ---
col_left, col_center, col_right = st.columns([1.05, 1.5, 1.15])

# 1. ΑΡΙΣΤΕΡΗ ΣΤΗΛΗ: ORBIT & PROTECTION STATUS
with col_left:
    st.markdown(f"""
    <div class="panel-box">
        <div class="panel-header">🛰️ Spacecraft & Orbit Status</div>
        <div class="kv-row"><span class="kv-label">Spacecraft ID</span><span class="kv-val">SOLARGUARD-02</span></div>
        <div class="kv-row"><span class="kv-label">Operational Mode</span><span class="kv-val" style="color:#00e5ff;">{act}</span></div>
        <div class="kv-row"><span class="kv-label">Gate Status</span><span class="kv-val">{stat}</span></div>
        <div class="kv-row"><span class="kv-label">Altitude (Mean)</span><span class="kv-val">542.6 km</span></div>
        <div class="kv-row"><span class="kv-label">Orbital Velocity</span><span class="kv-val">7.61 km/s</span></div>
        <div class="kv-row"><span class="kv-label">Inclination</span><span class="kv-val">98.7° SSO</span></div>
        <div class="kv-row"><span class="kv-label">Next Solar Window</span><span class="kv-val">00:12:43 UTC</span></div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="panel-box">
        <div class="panel-header">🛡️ Safety Contract & Subsystems</div>
        <div class="kv-row"><span class="kv-label">Data Quality Gate</span><span class="kv-val" style="color:#34d399;">{'PASS' if sim_qual>=60 else 'WARN'} ({sim_qual}%)</span></div>
        <div class="kv-row"><span class="kv-label">Uncertainty Bound</span><span class="kv-val" style="color:#34d399;">{'PASS' if sim_unc<=0.35 else 'HIGH'} ({sim_unc:.2f})</span></div>
        <div class="kv-row"><span class="kv-label">Hard Battery Limit</span><span class="kv-val" style="color:{'#34d399' if sim_eng>=15 else '#f87171'};">{'LOCKED OK' if sim_eng>=15 else 'BLOCKED'}</span></div>
        <div class="kv-row"><span class="kv-label">Solar Shielding</span><span class="kv-val">{'ENGAGED' if act=='PROTECTIVE' else 'STANDBY'}</span></div>
    </div>
    """, unsafe_allow_html=True)

# 2. ΚΕΝΤΡΙΚΗ ΣΤΗΛΗ: ΔΙΑΔΡΑΣΤΙΚΗ 3D ΓΗ & ΤΡΟΧΙΑ ΔΟΡΥΦΟΡΟΥ (CANVAS ANIMATION)
with col_center:
    orbit_color = "#ff4b4b" if act == "PROTECTIVE" else ("#fbbf24" if act == "LIMITED" else "#00e5ff")
    components.html(f"""
    <div style="background:#060b14; border:1px solid #1e2d42; border-radius:8px; padding:10px; text-align:center; position:relative;">
        <div style="position:absolute; top:14px; left:16px; color:#94a3b8; font-family:monospace; font-size:11px; text-align:left;">
            LIVE ORBITAL TELEMETRY<br>
            <span style="color:{orbit_color}; font-weight:bold;">● ACTIVE TRACKING ({act})</span>
        </div>
        <canvas id="globeCanvas" width="440" height="330"></canvas>
        <div style="color:#64748b; font-family:monospace; font-size:11px; margin-top:4px;">
            ● Current Position &nbsp;&nbsp; <span style="color:{orbit_color};">━━</span> Orbital Ground Track &nbsp;&nbsp; ◯ Solar Shield Horizon
        </div>
    </div>
    <script>
        const canvas = document.getElementById('globeCanvas');
        const ctx = canvas.getContext('2d');
        let angle = 0;
        function draw() {{
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            const cx = 220, cy = 165, r = 105;

            // Starfield
            ctx.fillStyle = '#ffffff44';
            for(let i=0; i<45; i++) {{
                ctx.fillRect((i*97)%440, (i*53)%330, 1.5, 1.5);
            }}

            // Atmosphere Glow
            const grad = ctx.createRadialGradient(cx, cy, r*0.8, cx, cy, r*1.25);
            grad.addColorStop(0, '#0284c755');
            grad.addColorStop(1, 'transparent');
            ctx.fillStyle = grad;
            ctx.beginPath(); ctx.arc(cx, cy, r*1.25, 0, Math.PI*2); ctx.fill();

            // Earth Sphere
            const earthGrad = ctx.createRadialGradient(cx-30, cy-30, 15, cx, cy, r);
            earthGrad.addColorStop(0, '#1d4ed8');
            earthGrad.addColorStop(0.6, '#0f172a');
            earthGrad.addColorStop(1, '#020617');
            ctx.fillStyle = earthGrad;
            ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI*2); ctx.fill();
            ctx.strokeStyle = '#38bdf866'; ctx.lineWidth = 1.5; ctx.stroke();

            // Longitude/Latitude Grid
            ctx.strokeStyle = '#38bdf822'; ctx.lineWidth = 1;
            for(let i=-2; i<=2; i++) {{
                ctx.beginPath();
                ctx.ellipse(cx, cy, r, r * Math.abs(Math.cos(i*0.5)), 0, 0, Math.PI*2);
                ctx.stroke();
            }}
            ctx.beginPath();
            ctx.ellipse(cx, cy, r * Math.abs(Math.sin(angle*0.4)), r, 0, 0, Math.PI*2);
            ctx.stroke();

            // Orbit Ring
            ctx.save();
            ctx.translate(cx, cy);
            ctx.rotate(-0.38);
            ctx.strokeStyle = '{orbit_color}';
            ctx.lineWidth = 2;
            ctx.setLineDash([5, 4]);
            ctx.beginPath();
            ctx.ellipse(0, 0, 175, 58, 0, 0, Math.PI*2);
            ctx.stroke();
            ctx.setLineDash([]);

            // Satellite Position
            const sx = 175 * Math.cos(angle);
            const sy = 58 * Math.sin(angle);
            ctx.fillStyle = '#ffffff';
            ctx.beginPath(); ctx.arc(sx, sy, 5, 0, Math.PI*2); ctx.fill();
            ctx.strokeStyle = '{orbit_color}'; ctx.lineWidth = 2;
            ctx.beginPath(); ctx.arc(sx, sy, 11, 0, Math.PI*2); ctx.stroke();

            // Satellite Label
            ctx.fillStyle = '#e2e8f0';
            ctx.font = 'bold 11px monospace';
            ctx.fillText('SG-02', sx + 14, sy - 6);
            ctx.restore();

            angle += 0.015;
            requestAnimationFrame(draw);
        }}
        draw();
    </script>
    """, height=380)

    if lvl == "success":
        st.success(f"**DECISION ENGINE:** {rsn}")
    elif lvl == "info":
        st.info(f"**DECISION ENGINE:** {rsn}")
    elif lvl == "warning":
        st.warning(f"**DECISION ENGINE:** {rsn}")
    else:
        st.error(f"**DECISION ENGINE:** {rsn}")

# 3. ΔΕΞΙΑ ΣΤΗΛΗ: TELEMETRY, POWER & COMMUNICATION
with col_right:
    st.markdown(f"""
    <div class="panel-box">
        <div class="panel-header">📡 Space Weather & Telemetry</div>
        <div class="kv-row"><span class="kv-label">Solar Risk Index</span><span class="kv-val" style="color:{orbit_color};">{sim_risk:.2f} / 1.00</span></div>
        <div class="kv-row"><span class="kv-label">Data Quality Score</span><span class="kv-val">{sim_qual} / 100</span></div>
        <div class="kv-row"><span class="kv-label">Uncertainty Margin</span><span class="kv-val">±{sim_unc:.2f}</span></div>
        <div class="kv-row"><span class="kv-label">X-Ray Flux Class</span><span class="kv-val">{'X2.4 STORM' if sim_risk>=0.7 else ('M1.2 MOD' if sim_risk>=0.4 else 'B4.1 NOMINAL')}</span></div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="panel-box">
        <div class="panel-header">🔋 Power & Communication System</div>
        <div class="kv-row"><span class="kv-label">Battery Charge</span><span class="kv-val" style="color:#34d399;">{sim_eng}%</span></div>
        <div class="kv-row"><span class="kv-label">Solar Array Output</span><span class="kv-val">{'0% (SHIELDED)' if act=='PROTECTIVE' else '98% NOMINAL'}</span></div>
        <div class="kv-row"><span class="kv-label">Bus Voltage</span><span class="kv-val">28.4 V</span></div>
        <div class="kv-row"><span class="kv-label">S-Band Downlink</span><span class="kv-val" style="color:#34d399;">LOCKED (8.25 GHz)</span></div>
    </div>
    """, unsafe_allow_html=True)

# --- ΚΑΤΩ ΜΕΡΟΣ: ΚΑΡΤΕΛΕΣ ΠΕΙΡΑΜΑΤΩΝ, DIGITAL TWIN & AUDIT TRAIL ---
st.divider()
t1, t2, t3 = st.tabs(["📊 10-Step Closed-Loop Digital Twin", "🏆 Benchmark Results (330 Runs)", "📋 Decision Audit Trail"])

with t1:
    seq = [(0.15, 98, 0.05), (0.25, 95, 0.08), (0.55, 50, 0.42), (0.82, 92, 0.12), (0.90, 90, 0.15),
           (0.85, 89, 0.14), (0.50, 55, 0.38), (0.30, 94, 0.08), (0.20, 96, 0.05), (0.15, 98, 0.04)]
    sg_b, base_b = float(sim_eng), float(sim_eng)
    hist = []
    rates = {"NORMAL": (4.0, 1.5), "LIMITED": (2.0, 1.5), "PROTECTIVE": (6.5, 0.0)}
    for idx, (rk, ql, un) in enumerate(seq, 1):
        a_s, st_s, _, _ = compute_decision(rk, ql, un, sg_b)
        app = "LIMITED" if st_s == "BLOCKED" else a_s
        sg_b = max(0.0, min(100.0, sg_b - rates[app][0] + rates[app][1]))
        app_b = "PROTECTIVE" if rk > 0.45 else "NORMAL"
        base_b = max(0.0, min(100.0, base_b - rates[app_b][0] + rates[app_b][1]))
        hist.append({"Step": idx, "SolarGuard Battery (%)": round(sg_b, 1), "Naive Baseline (%)": round(base_b, 1)})
    st.line_chart({"SolarGuard 2.0 (%)": [x["SolarGuard Battery (%)"] for x in hist], "Naive Baseline (%)": [x["Naive Baseline (%)"] for x in hist]}, color=["#00e5ff", "#ff4b4b"])

with t2:
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Benchmark Cost (24 Scn)", "56.25", "-41.3% vs Baseline")
    m2.metric("Robustness Mean (330 Runs)", "39.77", "-45.6% under noise")
    m3.metric("Safety Violations", "0", "100% Compliance")
    m4.metric("Digital Twin Validation", "9 / 10", "Passed")

with t3:
    AUDIT_FILE = Path("solarguard_audit.csv")
    if not AUDIT_FILE.exists():
        AUDIT_FILE = Path("data/solarguard_audit.csv")
    if AUDIT_FILE.exists():
        with open(AUDIT_FILE, mode="r", encoding="utf-8") as f:
            st.dataframe(list(reversed(list(csv.DictReader(f)))), use_container_width=True)
    else:
        st.info("Audit trail ready. Run `final_demo.py` to append live records.")
