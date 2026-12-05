import streamlit as st
from theme import COLORS

def section_title(title: str, description: str = None):
    st.markdown(f"<h3 style='color:{COLORS['primary']}; margin-bottom:2px;'>{title}</h3>", unsafe_allow_html=True)
    if description:
        st.caption(description)

def show_decision(decision: str, explanation: list, requires_human_review: bool = False):
    st.markdown("### Decision Status")

    if requires_human_review:
        st.warning("⚠️ **HUMAN REVIEW REQUIRED:** Το Confidence Gate ζητά ανθρώπινη επαλήθευση πριν την εκτέλεση.")

    if decision == "NORMAL":
        st.success(f"Recommended action: **{decision}**")
    elif decision == "LIMITED":
        st.info(f"Recommended action: **{decision}**")
    elif decision == "PROTECTIVE":
        st.error(f"Recommended action: **{decision}**")
    else:
        st.warning(f"Recommended action: **{decision or 'N/A'}**")

    st.write("**Explanation:**")
    if explanation:
        for item in explanation:
            st.write(f"- {item}")
    else:
        st.write("- N/A (Δεν υπάρχουν διαθέσιμες αιτιολογήσεις)")