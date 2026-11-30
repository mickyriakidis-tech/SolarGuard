import streamlit as st
from theme import COLORS

def section_title(title: str, description: str = None):
    st.markdown(f"<h3 style='color:{COLORS['primary']}; margin-bottom:2px;'>{title}</h3>", unsafe_allow_html=True)
    if description:
        st.caption(description)

def metric_card(title: str, value: str, description: str = "", source: str = ""):
    st.metric(label=title, value=value, help=description)
    if source:
        st.caption(f"Source: `{source}`")

def status_banner(decision: str, confidence: str, requires_review: bool, explanations: list[str]):
    reason_text = " | ".join(explanations) if explanations else "No explanation available."
    if confidence in ["INVALID", "LOW"] or requires_review:
        st.warning(f"**HUMAN REVIEW REQUIRED (`{decision}` | Confidence: `{confidence}`):** {reason_text}")
    elif decision == "NORMAL":
        st.success(f"**NORMAL OPERATION (Confidence: `{confidence}`):** {reason_text}")
    else:
        st.info(f"**{decision} MODE (Confidence: `{confidence}`):** {reason_text}")