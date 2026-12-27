
# ============================================================
# SOLARGUARD - DAY 49
# DECISION CONFIDENCE GATE AND DECISION HISTORY
# CORRECTED VERSION
# PART 1 OF 2
# File: day49_decision_confidence_gate.py
# ============================================================

from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import streamlit as st
import plotly.express as px


# ------------------------------------------------------------
# 1. CONFIGURATION
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

RISK_FILE = OUTPUT_DIR / "day39_hybrid_risk_results_2.csv"
RISK_COMPARISON_FILE = OUTPUT_DIR / "day39_risk_comparison_2.csv"
VALIDATION_FILE = OUTPUT_DIR / "day30_validation_results_2.csv"

GATE_OUTPUT_FILE = OUTPUT_DIR / "day49_decision_gate_results_2.csv"
HISTORY_OUTPUT_FILE = OUTPUT_DIR / "day49_decision_history_2.csv"
REPORT_OUTPUT_FILE = OUTPUT_DIR / "day49_decision_gate_report_2.txt"

ALLOWED_CONFIDENCE = {
    "HIGH",
    "MEDIUM",
    "LOW",
    "INVALID"
}

ALLOWED_ACTIONS = {
    "NORMAL",
    "PROTECTIVE",
    "LIMITED"
}

MINIMUM_DATA_COMPLETENESS = 0.80
MINIMUM_DATA_FRESHNESS = 0.80

st.set_page_config(
    page_title="SolarGuard | Decision Confidence Gate",
    page_icon="🛰️",
    layout="wide"
)


# ------------------------------------------------------------
# 2. VISUAL STYLE
# ------------------------------------------------------------

st.markdown("""
<style>
    .stApp {
        background-color: #07111f;
        color: #e6edf7;
    }

    [data-testid="stSidebar"] {
        background-color: #0b1728;
    }

    .main-title {
        color: #eaf4ff;
        font-size: 29px;
        font-weight: 700;
    }

    .subtitle {
        color: #91a9c3;
        font-size: 13px;
        margin-bottom: 18px;
    }

    .panel {
        background-color: #101f33;
        border: 1px solid #203752;
        border-radius: 10px;
        padding: 16px;
        margin-bottom: 12px;
    }

    .panel-title {
        color: #70d7f5;
        font-size: 15px;
        font-weight: 650;
    }

    .status-high {
        color: #55d6a5;
        font-size: 25px;
        font-weight: 700;
    }

    .status-medium {
        color: #f0c36d;
        font-size: 25px;
        font-weight: 700;
    }

    .status-low {
        color: #f39b65;
        font-size: 25px;
        font-weight: 700;
    }

    .status-invalid {
        color: #ff7777;
        font-size: 25px;
        font-weight: 700;
    }

    .small-note {
        color: #91a6bd;
        font-size: 12px;
    }

    div[data-testid="stMetric"] {
        background-color: #101f33;
        border: 1px solid #203752;
        border-radius: 9px;
        padding: 12px;
    }
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------
# 3. FILE LOADING
# ------------------------------------------------------------

def load_csv(path):

    if not path.exists():
        return None, f"File not found: {path.name}"

    try:
        dataframe = pd.read_csv(path)

        if dataframe.empty:
            return None, f"File is empty: {path.name}"

        return dataframe, "Loaded"

    except Exception as error:
        return None, f"Read error: {error}"


risk_data, risk_status = load_csv(RISK_FILE)

risk_comparison, comparison_status = load_csv(
    RISK_COMPARISON_FILE
)

validation_data, validation_status = load_csv(
    VALIDATION_FILE
)


# ------------------------------------------------------------
# 4. GENERAL HELPERS
# ------------------------------------------------------------

def find_column(dataframe, candidates):

    if dataframe is None:
        return None

    lookup = {
        str(column).strip().lower(): column
        for column in dataframe.columns
    }

    for candidate in candidates:

        result = lookup.get(
            candidate.strip().lower()
        )

        if result is not None:
            return result

    return None


def safe_number(value):

    try:
        number = float(value)

        if pd.notna(number):
            return number

    except (TypeError, ValueError):
        pass

    return None


def safe_text(value, default="NOT AVAILABLE"):

    if value is None:
        return default

    try:
        if pd.isna(value):
            return default
    except (TypeError, ValueError):
        pass

    text_value = str(value).strip()

    if not text_value or text_value.lower() in {
        "nan",
        "none",
        "null"
    }:
        return default

    return text_value


def normalize_fraction(value):

    number = safe_number(value)

    if number is None:
        return None

    if number > 1:
        number = number / 100.0

    return max(0.0, min(1.0, number))


# ------------------------------------------------------------
# 5. SOURCE FIELD MAPPING
# ------------------------------------------------------------

def detect_source_fields(dataframe):

    return {
        "confidence": find_column(
            dataframe,
            [
                "confidence_status",
                "confidence_level",
                "decision_confidence",
                "gate_status"
            ]
        ),

        "action": find_column(
            dataframe,
            [
                "recommended_action",
                "action",
                "decision",
                "action_label"
            ]
        ),

        "decision_status": find_column(
            dataframe,
            [
                "decision_status",
                "gate_decision",
                "status"
            ]
        ),

        "risk_score": find_column(
            dataframe,
            [
                "risk_score",
                "hybrid_risk_score",
                "total_risk_score",
                "risk"
            ]
        ),

        "risk_category": find_column(
            dataframe,
            [
                "risk_category",
                "risk_level",
                "category"
            ]
        ),

        "timestamp": find_column(
            dataframe,
            [
                "time_tag",
                "timestamp",
                "datetime",
                "time",
                "date"
            ]
        ),

        "reason": find_column(
            dataframe,
            [
                "quality_review_reason",
                "decision_reason",
                "reason",
                "explanation",
                "confidence_reason",
                "review_reason"
            ]
        ),

        "completeness": find_column(
            dataframe,
            [
                "data_completeness",
                "completeness",
                "valid_fraction"
            ]
        ),

        "freshness": find_column(
            dataframe,
            [
                "data_freshness",
                "freshness",
                "recent_record_fraction"
            ]
        ),

        "quality_status": find_column(
            dataframe,
            [
                "data_quality_status",
                "quality_status"
            ]
        ),

        "total_records": find_column(
            dataframe,
            [
                "total_records"
            ]
        ),

        "valid_records": find_column(
            dataframe,
            [
                "valid_records"
            ]
        ),

        "recent_records": find_column(
            dataframe,
            [
                "recent_records"
            ]
        ),

        "older_records": find_column(
            dataframe,
            [
                "older_records"
            ]
        )
    }


# ------------------------------------------------------------
# 6. CONFIDENCE AND ACTION NORMALIZATION
# ------------------------------------------------------------

def normalize_confidence(value):

    if value is None:
        return "INVALID"

    normalized = str(value).strip().upper()

    aliases = {
        "VALID_HIGH": "HIGH",
        "HIGH_CONFIDENCE": "HIGH",
        "VALID_MEDIUM": "MEDIUM",
        "MEDIUM_CONFIDENCE": "MEDIUM",
        "LOW_CONFIDENCE": "LOW",
        "NOT_VALID": "INVALID",
        "UNAVAILABLE": "INVALID",
        "UNKNOWN": "INVALID",
        "N/A": "INVALID"
    }

    normalized = aliases.get(
        normalized,
        normalized
    )

    if normalized not in ALLOWED_CONFIDENCE:
        return "INVALID"

    return normalized


def normalize_action(value):

    if value is None:
        return "NO_ACTION_AVAILABLE"

    normalized = str(value).strip().upper()

    if normalized in ALLOWED_ACTIONS:
        return normalized

    if normalized in {
        "NO_ACTION_AVAILABLE",
        "NONE",
        "NOT_AVAILABLE",
        "N/A",
        "UNKNOWN"
    }:
        return "NO_ACTION_AVAILABLE"

    if normalized == "BLOCKED":
        return "NO_ACTION_AVAILABLE"

    return "NO_ACTION_AVAILABLE"


# ------------------------------------------------------------
# 7. APPLY DATA QUALITY GUARDS
# ------------------------------------------------------------

def apply_quality_guard(
    source_confidence,
    completeness,
    freshness,
    quality_status
):

    confidence = normalize_confidence(
        source_confidence
    )

    reasons = []

    if confidence == "INVALID":

        reasons.append(
            "Source confidence is missing or invalid."
        )

        return "INVALID", reasons

    if quality_status in {
        "NOT_AVAILABLE",
        "UNRECOGNIZED_SCHEMA",
        "INVALID_VALUE",
        "INVALID_RECORD_COUNTS",
        "EMPTY_FILE"
    }:

        reasons.append(
            "Data quality metadata is unavailable or invalid."
        )

        return "INVALID", reasons

    if completeness is None:

        reasons.append(
            "Data completeness could not be established."
        )

        return "INVALID", reasons

    if completeness < MINIMUM_DATA_COMPLETENESS:

        reasons.append(
            "Data completeness is below the experimental threshold."
        )

        return "LOW", reasons

    if freshness is None:

        reasons.append(
            "Data freshness could not be established."
        )

        return "LOW", reasons

    if freshness < MINIMUM_DATA_FRESHNESS:

        reasons.append(
            "The fraction of recent records is below the experimental threshold."
        )

        return "LOW", reasons

    if confidence == "LOW":

        reasons.append(
            "The source assessment already classifies confidence as LOW."
        )

        return "LOW", reasons

    if confidence == "MEDIUM":

        reasons.append(
            "Source confidence is MEDIUM and quality thresholds are satisfied."
        )

        return "MEDIUM", reasons

    reasons.append(
        "Source confidence is HIGH and quality thresholds are satisfied."
    )

    return "HIGH", reasons


# ------------------------------------------------------------
# 8. DETERMINE DECISION STATUS
# ------------------------------------------------------------

def determine_gate_status(confidence, action):

    if confidence in {
        "LOW",
        "INVALID"
    }:
        return "HUMAN_REVIEW_REQUIRED"

    if action == "NO_ACTION_AVAILABLE":
        return "HUMAN_REVIEW_REQUIRED"

    return "ELIGIBLE_FOR_HUMAN_REVIEW"


# ------------------------------------------------------------
# 9. BUILD DECISION GATE RECORDS
# ------------------------------------------------------------

def build_gate_records(dataframe):

    if dataframe is None:
        return (
            pd.DataFrame(),
            "Risk assessment data unavailable"
        )

    fields = detect_source_fields(dataframe)

    if fields["confidence"] is None:

        return (
            pd.DataFrame(),
            "No recognized confidence field in Day 39 risk results"
        )

    records = []

    for row_number, (_, row) in enumerate(
        dataframe.iterrows(),
        start=1
    ):

        raw_confidence = row[
            fields["confidence"]
        ]

        completeness = (
            normalize_fraction(
                row[fields["completeness"]]
            )
            if fields["completeness"] is not None
            else None
        )

        freshness = (
            normalize_fraction(
                row[fields["freshness"]]
            )
            if fields["freshness"] is not None
            else None
        )

        quality_status = (
            safe_text(
                row[fields["quality_status"]]
            )
            if fields["quality_status"] is not None
            else "NOT_AVAILABLE"
        )

        confidence, quality_reasons = apply_quality_guard(
            raw_confidence,
            completeness,
            freshness,
            quality_status
        )

        raw_action = (
            row[fields["action"]]
            if fields["action"] is not None
            else None
        )

        action = normalize_action(
            raw_action
        )

        decision_status = determine_gate_status(
            confidence,
            action
        )

        risk_score = (
            safe_number(row[fields["risk_score"]])
            if fields["risk_score"] is not None
            else None
        )

        risk_category = (
            safe_text(row[fields["risk_category"]])
            if fields["risk_category"] is not None
            else "NOT AVAILABLE"
        )

        timestamp = (
            safe_text(row[fields["timestamp"]])
            if fields["timestamp"] is not None
            else f"Source row {row_number}"
        )

        source_reason = (
            safe_text(row[fields["reason"]])
            if fields["reason"] is not None
            else "No source explanation available"
        )

        total_records = (
            safe_number(row[fields["total_records"]])
            if fields["total_records"] is not None
            else None
        )

        valid_records = (
            safe_number(row[fields["valid_records"]])
            if fields["valid_records"] is not None
            else None
        )

        recent_records = (
            safe_number(row[fields["recent_records"]])
            if fields["recent_records"] is not None
            else None
        )

        older_records = (
            safe_number(row[fields["older_records"]])
            if fields["older_records"] is not None
            else None
        )

        if confidence == "INVALID":

            explanation = (
                "The source evidence or quality metadata is invalid "
                "or unavailable. Human review is required."
            )

        elif confidence == "LOW":

            explanation = (
                "The evidence is insufficient for an automated "
                "recommendation. Data quality or freshness requires "
                "human review."
            )

        elif confidence == "MEDIUM":

            explanation = (
                "The source evidence has medium confidence. "
                "The result is available for human assessment only."
            )

        else:

            explanation = (
                "The source evidence is labeled high confidence and "
                "passes the configured quality checks. Human review "
                "remains necessary."
            )

        records.append({

            "source_row": row_number,

            "timestamp": timestamp,

            "confidence_status": confidence,

            "recommended_action": action,

            "decision_status": decision_status,

            "risk_score": risk_score,

            "risk_category": risk_category,

            "data_completeness": completeness,

            "data_freshness": freshness,

            "data_quality_status": quality_status,

            "total_records": total_records,

            "valid_records": valid_records,

            "recent_records": recent_records,

            "older_records": older_records,

            "source_reason": source_reason,

            "quality_guard_reason": " ".join(
                quality_reasons
            ),

            "gate_explanation": explanation

        })

    result = pd.DataFrame(records)

    return result, "Gate records created"


# ------------------------------------------------------------
# 10. DECISION HISTORY
# ------------------------------------------------------------

def build_decision_history(gate_records):

    if gate_records is None or gate_records.empty:
        return pd.DataFrame()

    history = gate_records.copy()

    history["history_type"] = (
        "RECONSTRUCTED_FROM_DAY39_SOURCE"
    )

    history["review_required"] = history[
        "decision_status"
    ].isin([
        "HUMAN_REVIEW_REQUIRED",
        "BLOCKED"
    ])

    history["operator_review_verified"] = False

    return history


# ------------------------------------------------------------
# 11. VALIDATION CONTEXT
# ------------------------------------------------------------

def calculate_validation_context(dataframe):

    if dataframe is None:

        return {
            "status": "NOT_AVAILABLE",
            "valid_percentage": None,
            "records": 0
        }

    valid_column = find_column(
        dataframe,
        [
            "valid_record",
            "is_valid",
            "valid"
        ]
    )

    if valid_column is None:

        return {
            "status": "SCHEMA_NOT_RECOGNIZED",
            "valid_percentage": None,
            "records": len(dataframe)
        }

    values = dataframe[valid_column]

    normalized = (
        values.astype(str)
        .str.strip()
        .str.lower()
    )

    valid_mask = normalized.isin([
        "true",
        "1",
        "yes"
    ])

    valid_percentage = (
        float(valid_mask.mean() * 100.0)
        if len(values) > 0
        else None
    )

    return {
        "status": "AVAILABLE",
        "valid_percentage": valid_percentage,
        "records": len(dataframe)
    }


# ------------------------------------------------------------
# 12. REPORT GENERATION
# ------------------------------------------------------------

def generate_report(
    gate_records,
    validation_context,
    source_message
):

    lines = [

        "SOLARGUARD DAY 49 - DECISION CONFIDENCE GATE",

        "=" * 65,

        "",

        f"Generated UTC: {datetime.now(timezone.utc).isoformat()}",

        f"Source status: {source_message}",

        "",

        "IMPORTANT INTERPRETATION",

        "-" * 65,

        "Confidence labels describe evidence sufficiency.",

        "They are not calibrated event probabilities.",

        "The prototype does not autonomously control spacecraft.",

        "Human review remains part of the decision process.",

        "",

        "CONFIGURED QUALITY THRESHOLDS",

        "-" * 65,

        f"Minimum data completeness: {MINIMUM_DATA_COMPLETENESS:.2f}",

        f"Minimum data freshness: {MINIMUM_DATA_FRESHNESS:.2f}",

        "These thresholds are experimental prototype settings.",

        "",

        "DAY 30 VALIDATION CONTEXT",

        "-" * 65,

        f"Status: {validation_context['status']}",

        f"Records: {validation_context['records']}",

        f"Valid percentage: {validation_context['valid_percentage']}",

        ""

    ]

    if gate_records.empty:

        lines.append(
            "No decision gate records could be generated."
        )

    else:

        lines.extend([

            "DAY 39 DATA QUALITY CONTEXT",

            "-" * 65

        ])

        for column in [
            "data_completeness",
            "data_freshness",
            "data_quality_status",
            "total_records",
            "valid_records",
            "recent_records",
            "older_records"
        ]:

            if column in gate_records.columns:

                values = gate_records[column].dropna()

                if not values.empty:

                    lines.append(
                        f"{column}: {values.iloc[0]}"
                    )

        lines.extend([

            "",

            "DECISION GATE SUMMARY",

            "-" * 65,

            f"Total records: {len(gate_records)}",

            ""

        ])

        for status, count in gate_records[
            "confidence_status"
        ].value_counts().items():

            lines.append(
                f"Confidence {status}: {count}"
            )

        lines.append("")

        for status, count in gate_records[
            "decision_status"
        ].value_counts().items():

            lines.append(
                f"Decision {status}: {count}"
            )

        lines.append("")

        lines.append("INDIVIDUAL RECORDS")

        lines.append("-" * 65)

        for _, row in gate_records.iterrows():

            lines.extend([

                f"Source row: {row['source_row']}",

                f"Confidence: {row['confidence_status']}",

                f"Action: {row['recommended_action']}",

                f"Decision status: {row['decision_status']}",

                f"Risk score: {row['risk_score']}",

                f"Risk category: {row['risk_category']}",

                f"Data completeness: {row['data_completeness']}",

                f"Data freshness: {row['data_freshness']}",

                f"Quality reason: {row['quality_guard_reason']}",

                ""

            ])

        lines.extend([

            "LIMITATIONS",

            "-" * 65,

            "1. Confidence is not a calibrated event probability.",

            "2. Quality thresholds are experimental assumptions.",

            "3. Data completeness and freshness are separate measures.",

            "4. NO_ACTION_AVAILABLE is a deferred state, not an action.",

            "5. Decision history is reconstructed from Day 39 rows.",

            "6. Operator review is not independently verified.",

            "7. No autonomous spacecraft control is implemented."

        ])

    REPORT_OUTPUT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

# ============================================================
# SOLARGUARD - DAY 49
# DECISION CONFIDENCE GATE AND DECISION HISTORY
# PART 2 OF 2
# ============================================================


# ------------------------------------------------------------
# 13. BUILD OUTPUT DATA
# ------------------------------------------------------------

gate_records, gate_message = build_gate_records(
    risk_data
)

decision_history = build_decision_history(
    gate_records
)

validation_context = calculate_validation_context(
    validation_data
)

if not gate_records.empty:

    gate_records.to_csv(
        GATE_OUTPUT_FILE,
        index=False
    )

    decision_history.to_csv(
        HISTORY_OUTPUT_FILE,
        index=False
    )

    generate_report(
        gate_records,
        validation_context,
        gate_message
    )


# ------------------------------------------------------------
# 14. SIDEBAR
# ------------------------------------------------------------

with st.sidebar:

    st.markdown("## SOLARGUARD")

    st.caption("SPACE WEATHER INTELLIGENCE")

    st.divider()

    st.markdown("### DECISION SUPPORT")

    st.markdown("Decision Confidence Gate")
    st.markdown("Decision Explanation")
    st.markdown("Decision History")
    st.markdown("Data Quality")

    st.divider()

    st.markdown("### SOURCE STATUS")

    st.write(
        "Day 39 Risk Data:",
        "AVAILABLE" if risk_data is not None else "UNAVAILABLE"
    )

    st.write(
        "Day 30 Validation:",
        validation_context["status"]
    )

    st.caption(
        "Simulation-based research prototype"
    )


# ------------------------------------------------------------
# 15. PAGE HEADER
# ------------------------------------------------------------

st.markdown(
    '<div class="main-title">DECISION CONFIDENCE GATE</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Trust-aware decision support and explainable assessment'
    '</div>',
    unsafe_allow_html=True
)

st.caption(
    datetime.now(timezone.utc).strftime(
        "Dashboard refresh: %Y-%m-%d %H:%M:%S UTC"
    )
)

st.info(
    "The Confidence Gate evaluates evidence sufficiency. "
    "It does not represent the probability of a space-weather event "
    "and does not control real spacecraft."
)


# ------------------------------------------------------------
# 16. SOURCE AVAILABILITY
# ------------------------------------------------------------

st.markdown("## Source Data")

source_col_1, source_col_2, source_col_3 = st.columns(3)

with source_col_1:

    st.metric(
        "Day 39 Risk Data",
        "AVAILABLE" if risk_data is not None else "MISSING"
    )

with source_col_2:

    st.metric(
        "Day 30 Validation Data",
        "AVAILABLE" if validation_data is not None else "MISSING"
    )

with source_col_3:

    st.metric(
        "Gate Records",
        len(gate_records)
    )

if risk_data is None:

    st.error(risk_status)

if risk_data is not None and gate_records.empty:

    st.warning(gate_message)

    st.write("Available Day 39 columns:")

    st.code(
        ", ".join(map(str, risk_data.columns))
    )


# ------------------------------------------------------------
# 17. CONFIDENCE GATE OVERVIEW
# ------------------------------------------------------------

st.divider()

st.markdown("## Confidence Gate Overview")

if gate_records.empty:

    st.warning(
        "The Confidence Gate cannot display a decision because "
        "the source confidence field was not recognized."
    )

else:

    latest_record = gate_records.iloc[-1]

    latest_confidence = latest_record[
        "confidence_status"
    ]

    latest_action = latest_record[
        "recommended_action"
    ]

    latest_status = latest_record[
        "decision_status"
    ]

    confidence_class = {
        "HIGH": "status-high",
        "MEDIUM": "status-medium",
        "LOW": "status-low",
        "INVALID": "status-invalid"
    }.get(
        latest_confidence,
        "status-invalid"
    )

    overview_col_1, overview_col_2 = st.columns(2)

    with overview_col_1:

        st.markdown(
            '<div class="panel">'
            '<div class="panel-title">LATEST CONFIDENCE STATUS</div>'
            f'<div class="{confidence_class}">'
            f'{latest_confidence}'
            '</div>'
            '<p class="small-note">'
            'Evidence sufficiency label'
            '</p>'
            '</div>',
            unsafe_allow_html=True
        )

    with overview_col_2:

        st.markdown(
            '<div class="panel">'
            '<div class="panel-title">GATE STATUS</div>'
            f'<h3>{latest_status}</h3>'
            '<p class="small-note">'
            'Human review remains necessary.'
            '</p>'
            '</div>',
            unsafe_allow_html=True
        )

    metric_col_1, metric_col_2, metric_col_3 = st.columns(3)

    with metric_col_1:

        score = latest_record["risk_score"]

        st.metric(
            "Source Risk Score",
            f"{score:.2f}" if pd.notna(score) else "N/A"
        )

    with metric_col_2:

        st.metric(
            "Risk Category",
            latest_record["risk_category"]
        )

    with metric_col_3:

        st.metric(
            "Source Action",
            latest_action
        )


# ------------------------------------------------------------
# 18. DATA COMPLETENESS AND FRESHNESS
# ------------------------------------------------------------

st.divider()

st.markdown("## Data Quality Assessment")

if gate_records.empty:

    st.info(
        "Data quality assessment is unavailable."
    )

else:

    latest_record = gate_records.iloc[-1]

    quality_col_1, quality_col_2, quality_col_3 = st.columns(3)

    completeness = latest_record[
        "data_completeness"
    ]

    freshness = latest_record[
        "data_freshness"
    ]

    with quality_col_1:

        st.metric(
            "Data Completeness",
            (
                f"{completeness * 100:.2f}%"
                if pd.notna(completeness)
                else "N/A"
            )
        )

    with quality_col_2:

        st.metric(
            "Data Freshness",
            (
                f"{freshness * 100:.2f}%"
                if pd.notna(freshness)
                else "N/A"
            )
        )

    with quality_col_3:

        st.metric(
            "Quality Status",
            latest_record["data_quality_status"]
        )

    st.caption(
        "Completeness measures the fraction of valid records. "
        "Freshness measures the fraction classified as recent by Day 30. "
        "These are separate measures, not event probabilities."
    )

    if pd.notna(freshness):

        if freshness < MINIMUM_DATA_FRESHNESS:

            st.warning(
                "Data freshness is below the configured experimental "
                "threshold. The Gate requires human review."
            )

        else:

            st.success(
                "Data freshness satisfies the configured experimental "
                "threshold. Human review remains necessary."
            )

    if pd.notna(completeness):

        if completeness < MINIMUM_DATA_COMPLETENESS:

            st.warning(
                "Data completeness is below the configured threshold."
            )


# ------------------------------------------------------------
# 19. DECISION EXPLANATION
# ------------------------------------------------------------

st.divider()

st.markdown("## Decision Explanation")

if not gate_records.empty:

    selected_row_number = st.selectbox(
        "Select source record",
        gate_records["source_row"].tolist(),
        index=len(gate_records) - 1
    )

    selected_record = gate_records[
        gate_records["source_row"] == selected_row_number
    ].iloc[0]

    explanation_col_1, explanation_col_2 = st.columns(2)

    with explanation_col_1:

        st.markdown(
            '<div class="panel">'
            '<div class="panel-title">CONFIDENCE ASSESSMENT</div>',
            unsafe_allow_html=True
        )

        st.write(
            f"**Confidence:** {selected_record['confidence_status']}"
        )

        st.write(
            f"**Gate status:** {selected_record['decision_status']}"
        )

        st.write(
            f"**Recommended action:** "
            f"{selected_record['recommended_action']}"
        )

        st.write(
            f"**Risk score:** {selected_record['risk_score']}"
        )

        st.markdown(
            "</div>",
            unsafe_allow_html=True
        )

    with explanation_col_2:

        st.markdown(
            '<div class="panel">'
            '<div class="panel-title">EXPLANATION</div>',
            unsafe_allow_html=True
        )

        st.write(
            selected_record["gate_explanation"]
        )

        st.write("**Source explanation:**")

        st.write(
            selected_record["source_reason"]
        )

        st.write("**Quality guard:**")

        st.write(
            selected_record["quality_guard_reason"]
        )

        st.markdown(
            "</div>",
            unsafe_allow_html=True
        )

    if selected_record["decision_status"] == "HUMAN_REVIEW_REQUIRED":

        st.warning(
            "Human review is required. NO_ACTION_AVAILABLE is a "
            "deferred state, not an executable spacecraft action."
        )

else:

    st.info(
        "No decision explanation is available."
    )


# ------------------------------------------------------------
# 20. CONFIDENCE DISTRIBUTION
# ------------------------------------------------------------

st.divider()

st.markdown("## Confidence Distribution")

if not gate_records.empty:

    confidence_counts = (
        gate_records["confidence_status"]
        .value_counts()
        .reindex(
            ["HIGH", "MEDIUM", "LOW", "INVALID"],
            fill_value=0
        )
        .reset_index()
    )

    confidence_counts.columns = [
        "Confidence",
        "Records"
    ]

    confidence_figure = px.bar(
        confidence_counts,
        x="Confidence",
        y="Records",
        title="Evidence Confidence Classification",
        text="Records"
    )

    confidence_figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="#101f33",
        plot_bgcolor="#101f33",
        font=dict(color="#dce8f5"),
        height=330,
        margin=dict(
            l=30,
            r=20,
            t=55,
            b=35
        )
    )

    st.plotly_chart(
        confidence_figure,
        width="stretch"
    )

    st.caption(
        "Counts are based on the confidence labels in the Day 39 "
        "source dataset after the quality guard is applied."
    )


# ------------------------------------------------------------
# 21. DECISION HISTORY
# ------------------------------------------------------------

st.divider()

st.markdown("## Decision History")

if decision_history.empty:

    st.info(
        "No decision history is available."
    )

else:

    st.caption(
        "This history is reconstructed from Day 39 source records. "
        "It is not an independent operator activity log."
    )

    history_columns = [
        "source_row",
        "timestamp",
        "confidence_status",
        "recommended_action",
        "decision_status",
        "risk_score",
        "risk_category",
        "data_completeness",
        "data_freshness",
        "review_required",
        "operator_review_verified"
    ]

    available_history_columns = [
        column
        for column in history_columns
        if column in decision_history.columns
    ]

    st.dataframe(
        decision_history[
            available_history_columns
        ].iloc[::-1],
        width="stretch",
        hide_index=True
    )

    review_count = int(
        decision_history["review_required"].sum()
    )

    history_col_1, history_col_2 = st.columns(2)

    with history_col_1:

        st.metric(
            "Total Source Records",
            len(decision_history)
        )

    with history_col_2:

        st.metric(
            "Records Requiring Review",
            review_count
        )

    st.caption(
        "Operator review is not verified by this dataset. "
        "All operator_review_verified values remain False."
    )


# ------------------------------------------------------------
# 22. VALIDATION CONTEXT
# ------------------------------------------------------------

st.divider()

st.markdown("## Day 30 Validation Context")

validation_col_1, validation_col_2 = st.columns(2)

with validation_col_1:

    st.metric(
        "Validation Dataset Status",
        validation_context["status"]
    )

with validation_col_2:

    percentage = validation_context["valid_percentage"]

    st.metric(
        "Valid Record Percentage",
        (
            f"{percentage:.1f}%"
            if percentage is not None
            else "N/A"
        )
    )

st.caption(
    "This validation percentage is displayed as a separate context "
    "indicator. It does not replace the Day 39 freshness assessment."
)


# ------------------------------------------------------------
# 23. OUTPUT FILES
# ------------------------------------------------------------

st.divider()

st.markdown("## Generated Research Outputs")

if not gate_records.empty:

    st.success(
        "Decision Gate output files have been generated."
    )

    st.write(
        f"Gate results: `{GATE_OUTPUT_FILE.name}`"
    )

    st.write(
        f"Decision history: `{HISTORY_OUTPUT_FILE.name}`"
    )

    st.write(
        f"Research report: `{REPORT_OUTPUT_FILE.name}`"
    )

    with st.expander("View generated report"):

        if REPORT_OUTPUT_FILE.exists():

            st.text(
                REPORT_OUTPUT_FILE.read_text(
                    encoding="utf-8"
                )
            )

else:

    st.warning(
        "Output files were not generated because the source "
        "confidence field could not be recognized."
    )


# ------------------------------------------------------------
# 24. FOOTER
# ------------------------------------------------------------

st.divider()

st.caption(
    "SolarGuard Research Prototype | Day 49 | "
    "Decision Confidence Gate | "
    "Human review required | Simulation only"
)