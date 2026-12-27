import pandas as pd
import plotly.express as px
import streamlit as st

def strategy_comparison(df: pd.DataFrame):
    if df.empty:
        st.info("Δεν υπάρχουν διαθέσιμα πειραματικά αποτελέσματα για Strategy Comparison.")
        return None
    fig = px.bar(
        df,
        x="strategy",
        y="failure_rate",
        color="strategy",
        title="Strategy Failure Rate Comparison (Same Scenarios & Conditions)",
        color_discrete_map={"Rule-Based Baseline": "#EF4444", "Risk-Based Model": "#F59E0B", "Full SolarGuard": "#22C55E"}
    )
    fig.update_layout(template="plotly_dark", paper_bgcolor="#08111F", plot_bgcolor="#111E31", yaxis_title="Failure / Violation Rate (%)")
    return fig

def benchmark_performance(df: pd.DataFrame):
    if df.empty or "method" not in df.columns or "total_cost" not in df.columns:
        st.info("Δεν υπάρχουν διαθέσιμα δεδομένα για Benchmark Performance.")
        return None
    grouped = df.groupby("method", as_index=False)["total_cost"].mean()
    fig = px.bar(
        grouped,
        x="method",
        y="total_cost",
        color="method",
        title="Benchmark Performance: Mean Operational Cost"
    )
    fig.update_layout(template="plotly_dark", paper_bgcolor="#08111F", plot_bgcolor="#111E31", yaxis_title="Mean Cost (Units)")
    return fig

def robustness_analysis(df: pd.DataFrame):
    if df.empty or "scenario" not in df.columns:
        st.info("Δεν υπάρχουν διαθέσιμα δεδομένα για Robustness Analysis.")
        return None
    fig = px.scatter(
        df,
        x="scenario",
        y="solarguard_decision",
        color="solarguard_confidence",
        symbol="human_review_triggered",
        title="Robustness Analysis Across Perturbation Scenarios"
    )
    fig.update_layout(template="plotly_dark", paper_bgcolor="#08111F", plot_bgcolor="#111E31")
    return fig

def ablation_study(df: pd.DataFrame):
    if df.empty or "version" not in df.columns or "cost" not in df.columns:
        st.info("Δεν υπάρχουν διαθέσιμα δεδομένα για Ablation Study.")
        return None
    grouped = df.groupby("version", as_index=False)["cost"].mean()
    fig = px.bar(
        grouped,
        x="version",
        y="cost",
        color="version",
        title="Ablation Study: Component Contribution to Cost Reduction"
    )
    fig.update_layout(template="plotly_dark", paper_bgcolor="#08111F", plot_bgcolor="#111E31", yaxis_title="Mean Cost")
    return fig

def sensitivity_analysis(df: pd.DataFrame):
    if df.empty or "noise_level" not in df.columns or "noisy_risk" not in df.columns:
        st.info("Δεν υπάρχουν διαθέσιμα δεδομένα για Sensitivity Analysis.")
        return None
    fig = px.line(
        df,
        x="noise_level",
        y="noisy_risk",
        markers=True,
        title="Sensitivity Analysis: Risk Score Under Noise Perturbations"
    )
    fig.update_traces(line_color="#A78BFA")
    fig.update_layout(template="plotly_dark", paper_bgcolor="#08111F", plot_bgcolor="#111E31", yaxis_title="Risk Score (0-100)")
    return fig