import streamlit as st

def show_metrics(data: dict):
    col1, col2, col3 = st.columns(3)

    with col1:
        risk_val = data.get("risk_score", "N/A")
        st.metric(
            "Risk Score",
            f"{risk_val} / 100" if isinstance(risk_val, (int, float)) else "N/A"
        )

    with col2:
        qual_val = data.get("data_quality", "N/A")
        st.metric(
            "Data Quality",
            f"{qual_val * 100:.0f}%" if isinstance(qual_val, (int, float)) else "N/A"
        )

    with col3:
        st.metric(
            "Confidence",
            data.get("confidence", "N/A")
        )