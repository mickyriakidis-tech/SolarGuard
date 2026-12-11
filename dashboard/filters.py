import pandas as pd
import streamlit as st

def date_filter(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or "timestamp" not in df.columns:
        st.caption("Date Filter: No timestamp column in current dataset.")
        return df

    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["timestamp"])
    if df.empty:
        return df

    min_date = df["timestamp"].min().date()
    max_date = df["timestamp"].max().date()

    selected_range = st.date_input("Select date range", value=(min_date, max_date))
    if isinstance(selected_range, tuple) and len(selected_range) == 2:
        start, end = selected_range
        return df[(df["timestamp"].dt.date >= start) & (df["timestamp"].dt.date <= end)]
    return df

def scenario_filter(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or "scenario" not in df.columns:
        return df
    options = sorted(df["scenario"].dropna().unique().tolist())
    selected = st.multiselect("Filter by Scenario", options, default=options)
    return df[df["scenario"].isin(selected)] if selected else df

def profile_filter(df: pd.DataFrame) -> pd.DataFrame:
    col_name = "profile" if "profile" in df.columns else ("spacecraft" if "spacecraft" in df.columns else None)
    if df.empty or not col_name:
        return df
    options = sorted(df[col_name].dropna().unique().tolist())
    selected = st.multiselect("Filter by Spacecraft Profile", options, default=options)
    return df[df[col_name].isin(selected)] if selected else df

def strategy_filter(df: pd.DataFrame) -> pd.DataFrame:
    col_name = "method" if "method" in df.columns else ("strategy" if "strategy" in df.columns else None)
    if df.empty or not col_name:
        return df
    options = sorted(df[col_name].dropna().unique().tolist())
    selected = st.multiselect("Filter by Strategy / Method", options, default=options)
    return df[df[col_name].isin(selected)] if selected else df
