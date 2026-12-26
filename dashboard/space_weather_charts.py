import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

def plot_solar_wind(df):
    fig = px.line(
        df,
        x="timestamp",
        y="speed",
        title="Solar Wind Speed Timeline"
    )
    fig.update_traces(line_color="#22D3EE")
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#08111F",
        plot_bgcolor="#111E31",
        xaxis_title="Time",
        yaxis_title="Speed (km/s)"
    )
    return fig

def plot_imf_bz(df):
    fig = px.line(
        df,
        x="timestamp",
        y="bz",
        title="IMF Bz Magnetic Field Timeline"
    )
    fig.add_hline(y=0, line_dash="dash", line_color="#94A3B8")
    fig.update_traces(line_color="#A78BFA")
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#08111F",
        plot_bgcolor="#111E31",
        xaxis_title="Time",
        yaxis_title="IMF Bz (nT)"
    )
    return fig

def plot_geomagnetic_activity(df):
    if "kp" not in df.columns or df["kp"].isnull().all():
        st.info("Geomagnetic Activity (Kp Index): Δεν υπάρχουν διαθέσιμες πραγματικές μετρήσεις Kp στο τρέχον σύνολο δεδομένων (αποφυγή επινοημένων τιμών).")
        return None
    fig = px.bar(
        df,
        x="timestamp",
        y="kp",
        title="Geomagnetic Activity (Kp Index)"
    )
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#08111F",
        plot_bgcolor="#111E31",
        xaxis_title="Time",
        yaxis_title="Kp Index (0-9)"
    )
    return fig

def plot_space_weather_history(df):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["timestamp"], y=df["speed"], name="Solar Wind (km/s)", line=dict(color="#22D3EE")))
    fig.add_trace(go.Scatter(x=df["timestamp"], y=df["bz"], name="IMF Bz (nT)", yaxis="y2", line=dict(color="#F59E0B")))
    fig.update_layout(
        title="Space Weather History (Multi-Variable Overview)",
        template="plotly_dark",
        paper_bgcolor="#08111F",
        plot_bgcolor="#111E31",
        xaxis=dict(title="Time"),
        yaxis=dict(title="Speed (km/s)"),
        yaxis2=dict(title="IMF Bz (nT)", overlaying="y", side="right")
    )
    return fig
