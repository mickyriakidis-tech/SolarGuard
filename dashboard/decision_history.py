import pandas as pd
import streamlit as st

def show_decision_history(df: pd.DataFrame):
    st.subheader("Decision History (Audit Trail)")
    if df is None or df.empty:
        st.info("No decision history available.")
        return
    st.dataframe(df, use_container_width=True)
