import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

# ============================================================
# DAY 82 — CONTEXT-AWARE SCIENTIFIC CHAT
# PART 1 OF 2
# Continue with Part 2 in the same Python file.
# ============================================================

from pathlib import Path
from datetime import datetime, timezone
import json

import streamlit as st


# ------------------------------------------------------------
# 1. Configuration
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"

CONTEXT_FILE = OUTPUT_DIR / "day81_llm_context_2.json"
CHAT_LOG_FILE = OUTPUT_DIR / "day82_chat_history_2.json"

st.set_page_config(
    page_title="SolarGuard AI Assistant",
    page_icon="🌌",
    layout="wide"
)


# ------------------------------------------------------------
# 2. Load scientific context
# ------------------------------------------------------------

@st.cache_data
def load_context():
    if not CONTEXT_FILE.exists():
        return None

    with open(
        CONTEXT_FILE,
        "r",
        encoding="utf-8"
    ) as file:
        return json.load(file)


# ------------------------------------------------------------
# 3. Context availability
# ------------------------------------------------------------

def get_source(context, name):
    if context is None:
        return None

    source = context.get(
        "sources",
        {}
    ).get(name)

    if not source:
        return None

    if not source.get("readable", False):
        return None

    return source


# ------------------------------------------------------------
# 4. Scientific response helpers
# ------------------------------------------------------------

def format_numeric_summary(source, fields):
    if source is None:
        return "The requested dataset is unavailable."

    summary = source.get(
        "numeric_summary",
        {}
    )

    lines = []

    for field in fields:
        if field not in summary:
            continue

        values = summary[field]

        lines.append(
            f"{field}: latest={values['latest']:.3f}, "
            f"mean={values['mean']:.3f}, "
            f"minimum={values['minimum']:.3f}, "
            f"maximum={values['maximum']:.3f}"
        )

    if not lines:
        return "No compatible numerical measurements were found."

    return "\n".join(lines)


def answer_space_weather(context):
    source = get_source(
        context,
        "space_weather"
    )

    return (
        "SPACE WEATHER DATA\n\n"
        + format_numeric_summary(
            source,
            ["speed", "bz_gsm"]
        )
        + "\n\nThese are summaries of the available dataset, "
        "not a forecast."
    )


def answer_cme(context):
    source = get_source(
        context,
        "cme"
    )

    return (
        "CME SIMULATION DATA\n\n"
        + format_numeric_summary(
            source,
            [
                "velocity_km_s",
                "distance_km",
                "distance_solar_radii"
            ]
        )
        + "\n\nThe DBM results are simulation outputs "
        "under simplified assumptions."
    )


def answer_digital_twin(context):
    source = get_source(
        context,
        "digital_twin"
    )

    return (
        "DIGITAL TWIN RESOURCE DATA\n\n"
        + format_numeric_summary(
            source,
            [
                "battery_energy_wh",
                "memory_used_mb",
                "radiation_index"
            ]
        )
        + "\n\nThe spacecraft profile is hypothetical. "
        "These values are simulated, not live spacecraft telemetry."
    )


# ------------------------------------------------------------
# 5. Confidence Gate explanation
# ------------------------------------------------------------

def answer_confidence(context):
    source = get_source(
        context,
        "confidence"
    )

    if source is None:
        return (
            "Confidence Gate data is unavailable. "
            "I cannot explain a specific gate result without its source data."
        )

    records = source.get("recent_records", [])

    if not records:
        return "The Confidence Gate dataset contains no records."

    latest = records[-1]

    return (
        "CONFIDENCE GATE\n\n"
        f"Latest available record: {latest}\n\n"
        "Confidence labels describe evidence sufficiency, "
        "not the probability of a solar event. "
        "The human operator retains final authority."
    )


# ============================================================
# END OF PART 1
# Paste Part 2 directly below this line.
# ============================================================

# ============================================================
# DAY 82 — CONTEXT-AWARE SCIENTIFIC CHAT
# PART 2 OF 2
# Continues directly after Part 1.
# ============================================================

# ------------------------------------------------------------
# 6. Question routing
# ------------------------------------------------------------

def generate_local_answer(question, context):
    normalized = question.lower()

    if any(
        term in normalized
        for term in [
            "solar wind",
            "space weather",
            "imf",
            "bz"
        ]
    ):
        return answer_space_weather(context)

    if any(
        term in normalized
        for term in [
            "cme",
            "drag-based",
            "propagation"
        ]
    ):
        return answer_cme(context)

    if any(
        term in normalized
        for term in [
            "digital twin",
            "spacecraft",
            "battery",
            "memory",
            "radiation"
        ]
    ):
        return answer_digital_twin(context)

    if any(
        term in normalized
        for term in [
            "confidence",
            "decision",
            "recommendation",
            "human review"
        ]
    ):
        return answer_confidence(context)

    return (
        "I can currently explain the available SolarGuard datasets "
        "for Space Weather, CME simulations, Digital Twin resources, "
        "and the Confidence Gate. Please ask a question related "
        "to one of these areas."
    )


# ------------------------------------------------------------
# 7. Chat history persistence
# ------------------------------------------------------------

def save_chat_history(messages):
    CHAT_LOG_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    safe_messages = []

    for message in messages:
        safe_messages.append({
            "role": message["role"],
            "content": message["content"],
            "timestamp_utc": message.get(
                "timestamp_utc"
            )
        })

    with open(
        CHAT_LOG_FILE,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            safe_messages,
            file,
            indent=4,
            ensure_ascii=False
        )


# ------------------------------------------------------------
# 8. Streamlit interface
# ------------------------------------------------------------

def main():
    st.title("SolarGuard AI Assistant")

    st.caption(
        "Scientific context assistant — research prototype"
    )

    context = load_context()

    if context is None:
        st.error(
            "Scientific context not found. "
            "Run day81_llm_architecture.py first."
        )
        st.stop()

    st.info(
        "This version uses local structured data explanations. "
        "It is not yet connected to an external LLM."
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    with st.sidebar:
        st.subheader("Assistant Status")
        st.success("Local context loaded")
        st.write(
            f"Context created: {context.get('created_utc', 'Unknown')}"
        )

        st.divider()

        if st.button("Clear conversation"):
            st.session_state.messages = []
            st.rerun()

        st.caption(
            "No spacecraft control commands are available."
        )

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input(
        "Ask SolarGuard about its scientific results..."
    )

    if question:
        user_message = {
            "role": "user",
            "content": question,
            "timestamp_utc": datetime.now(
                timezone.utc
            ).isoformat()
        }

        st.session_state.messages.append(
            user_message
        )

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Retrieving SolarGuard context..."):
                response = generate_local_answer(
                    question,
                    context
                )

            st.markdown(response)

        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
            "timestamp_utc": datetime.now(
                timezone.utc
            ).isoformat()
        })

        save_chat_history(
            st.session_state.messages
        )


if __name__ == "__main__":
    main()


# ============================================================
# END OF DAY 82
# ============================================================