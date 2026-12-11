import streamlit as st
import plotly.graph_objects as go

PROFILES = {
    "Satellite A (High Resources)": {"energy": 90, "memory": 30},
    "Satellite B (Moderate Resources)": {"energy": 45, "memory": 75},
    "Satellite C (Critical Resources)": {"energy": 15, "memory": 95},
}

def show_spacecraft_status(profile_name: str, energy: float, memory: float, operational_mode: str):
    st.markdown(f"#### 🛰️ Spacecraft Digital Twin State — `{profile_name}` `[SIMULATED]`")
    available_resources = max(0.0, round((energy + (100.0 - memory)) / 2.0, 1))

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Energy Level", f"{energy:.0f}%")
    c2.metric("Memory Usage", f"{memory:.0f}%")
    c3.metric("Available Resources", f"{available_resources:.0f}%")
    c4.metric("Operational Mode", operational_mode)

    st.caption("⚠️ Σημείωση: Οι τιμές είναι συνθετικές παράμετροι προσομοίωσης και δεν αντιστοιχούν σε πραγματικούς δορυφόρους.")

def plot_profile_comparison(environmental_risk: float = 78.0):
    names = list(PROFILES.keys())
    energies = [PROFILES[p]["energy"] for p in names]
    memories = [PROFILES[p]["memory"] for p in names]

    fig = go.Figure(data=[
        go.Bar(name="Initial Energy (%)", x=names, y=energies, marker_color="#22C55E"),
        go.Bar(name="Memory Usage (%)", x=names, y=memories, marker_color="#F59E0B")
    ])
    fig.update_layout(
        barmode="group",
        title=f"Hypothetical Spacecraft Profiles Comparison (Env. Risk: {environmental_risk:.0f}/100) [SIMULATED]",
        template="plotly_dark",
        paper_bgcolor="#08111F",
        plot_bgcolor="#111E31",
        yaxis=dict(range=[0, 105], title="Percentage (%)")
    )
    return fig