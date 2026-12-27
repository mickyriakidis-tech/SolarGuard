# ============================================================
# SOLARGUARD - DAY 52
# EXPLAINABLE DECISION SYSTEM
# PART 1 OF 2
# Paste Part 2 directly after this section.
# ============================================================

from pathlib import Path
from datetime import datetime, timezone
import json

import pandas as pd
import streamlit as st
import plotly.express as px


# ============================================================
# 1. CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="SolarGuard | Explainable Decisions",
    page_icon="🌍",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

RISK_FILE = OUTPUT_DIR / "day39_hybrid_risk_results_2.csv"
GATE_FILE = OUTPUT_DIR / "day49_decision_gate_results_2.csv"
VALIDATION_FILE = OUTPUT_DIR / "day30_validation_results_2.csv"
RESOURCE_FILE = OUTPUT_DIR / "day38_resource_simulation_2.csv"

OUTPUT_EXPLANATIONS = (
    OUTPUT_DIR / "day52_decision_explanations_2.csv"
)

OUTPUT_SUMMARY = (
    OUTPUT_DIR / "day52_explanation_summary_2.csv"
)

OUTPUT_REPORT = (
    OUTPUT_DIR / "day52_explainability_report_2.txt"
)


# ============================================================
# 2. DATA LOADING
# ============================================================

def load_csv(path):

    if not path.exists():
        return None, "FILE_NOT_FOUND"

    try:
        dataframe = pd.read_csv(path)

        if dataframe.empty:
            return dataframe, "EMPTY_FILE"

        return dataframe, "LOADED"

    except Exception as error:
        return None, f"READ_ERROR: {error}"


risk_data, risk_status = load_csv(RISK_FILE)
gate_data, gate_status = load_csv(GATE_FILE)
validation_data, validation_status = load_csv(VALIDATION_FILE)
resource_data, resource_status = load_csv(RESOURCE_FILE)


# ============================================================
# 3. COLUMN DETECTION
# ============================================================

def find_column(dataframe, candidates):

    if dataframe is None:
        return None

    lookup = {
        str(column).strip().lower(): column
        for column in dataframe.columns
    }

    for candidate in candidates:

        key = candidate.strip().lower()

        if key in lookup:
            return lookup[key]

    return None


def numeric_value(row, column):

    if column is None:
        return None

    value = pd.to_numeric(
        pd.Series([row[column]]),
        errors="coerce"
    ).iloc[0]

    if pd.isna(value):
        return None

    return float(value)


# ============================================================
# 4. RISK FIELD DETECTION
# ============================================================

risk_score_column = find_column(
    risk_data,
    [
        "risk_score",
        "hybrid_risk_score",
        "overall_risk_score",
        "weighted_risk_score"
    ]
)

risk_category_column = find_column(
    risk_data,
    [
        "risk_category",
        "risk_level",
        "risk_status"
    ]
)

confidence_column = find_column(
    risk_data,
    [
        "confidence_status",
        "confidence",
        "confidence_level"
    ]
)

decision_column = find_column(
    risk_data,
    [
        "decision_status",
        "recommended_action",
        "action",
        "decision"
    ]
)


# ============================================================
# 5. RESOURCE FIELD DETECTION
# ============================================================

energy_column = find_column(
    resource_data,
    [
        "battery_energy_wh",
        "remaining_energy_wh",
        "energy_wh"
    ]
)

memory_column = find_column(
    resource_data,
    [
        "memory_used_mb",
        "memory_usage_mb",
        "used_memory_mb"
    ]
)

radiation_column = find_column(
    resource_data,
    [
        "radiation_index",
        "radiation_exposure_index",
        "exposure_index"
    ]
)

scenario_column = find_column(
    resource_data,
    ["scenario", "scenario_name"]
)


# ============================================================
# 6. DATA QUALITY ASSESSMENT
# ============================================================

def calculate_data_quality(dataframe):

    if dataframe is None or dataframe.empty:
        return {
            "status": "UNAVAILABLE",
            "valid_percentage": None,
            "record_count": 0
        }

    valid_column = find_column(
        dataframe,
        ["valid_record", "is_valid", "valid"]
    )

    if valid_column is None:

        return {
            "status": "UNKNOWN",
            "valid_percentage": None,
            "record_count": len(dataframe)
        }

    values = dataframe[valid_column].astype(str).str.lower()

    valid_mask = values.isin(
        ["true", "1", "yes"]
    )

    percentage = (
        float(valid_mask.mean() * 100)
    )

    return {
        "status": "ASSESSED",
        "valid_percentage": percentage,
        "record_count": len(dataframe)
    }


quality = calculate_data_quality(validation_data)


# ============================================================
# 7. RESOURCE FACTOR EXTRACTION
# ============================================================

def extract_resource_factors(dataframe):

    factors = {
        "energy": None,
        "memory": None,
        "radiation": None
    }

    if dataframe is None or dataframe.empty:
        return factors

    if scenario_column is not None:

        scenario_values = dataframe[scenario_column].astype(str)

        severe_mask = scenario_values.str.contains(
            "SEVERE",
            case=False,
            na=False
        )

        selected = dataframe[severe_mask]

        if selected.empty:
            selected = dataframe

    else:
        selected = dataframe

    if energy_column is not None:

        values = pd.to_numeric(
            selected[energy_column],
            errors="coerce"
        ).dropna()

        if not values.empty:
            factors["energy"] = float(values.min())

    if memory_column is not None:

        values = pd.to_numeric(
            selected[memory_column],
            errors="coerce"
        ).dropna()

        if not values.empty:
            factors["memory"] = float(values.max())

    if radiation_column is not None:

        values = pd.to_numeric(
            selected[radiation_column],
            errors="coerce"
        ).dropna()

        if not values.empty:
            factors["radiation"] = float(values.max())

    return factors


resource_factors = extract_resource_factors(
    resource_data
)


# ============================================================
# 8. EXPLANATION GENERATION
# ============================================================

def explain_risk_record(row, row_number):

    explanations = []
    evidence = []
    missing = []

    score = numeric_value(
        row,
        risk_score_column
    )

    if score is not None:

        explanations.append(
            f"Recorded risk score: {score:.2f}."
        )

        evidence.append(
            "Risk score available in source record."
        )

    else:

        missing.append(
            "Risk score unavailable or unrecognized."
        )

    if risk_category_column is not None:

        category = str(
            row[risk_category_column]
        ).upper()

        explanations.append(
            f"Recorded risk category: {category}."
        )

        evidence.append(
            "Risk category read from the source record."
        )

    else:

        missing.append(
            "Risk category field unavailable."
        )

    if confidence_column is not None:

        confidence = str(
            row[confidence_column]
        ).upper()

        explanations.append(
            f"Recorded confidence status: {confidence}."
        )

        evidence.append(
            "Confidence status read from the source record."
        )

    else:

        confidence = "INVALID"

        missing.append(
            "Confidence status unavailable."
        )

    if decision_column is not None:

        decision = str(
            row[decision_column]
        ).upper()

        explanations.append(
            f"Recorded decision status: {decision}."
        )

        evidence.append(
            "Decision status read from the source record."
        )

    else:

        decision = "HUMAN_REVIEW_REQUIRED"

        missing.append(
            "Decision status unavailable."
        )

    if quality["status"] == "ASSESSED":

        explanations.append(
            "Data quality assessment is available."
        )

        evidence.append(
            f"Validation completeness indicator: "
            f"{quality['valid_percentage']:.1f}%."
        )

    else:

        missing.append(
            "Data quality could not be assessed."
        )

    if resource_factors["energy"] is not None:

        explanations.append(
            "Battery energy measurements are available "
            "from the resource simulation."
        )

        evidence.append(
            f"Minimum selected battery energy: "
            f"{resource_factors['energy']:.2f} Wh."
        )

    else:

        missing.append(
            "Battery energy information unavailable."
        )

    if resource_factors["memory"] is not None:

        explanations.append(
            "Memory usage measurements are available."
        )

        evidence.append(
            f"Maximum selected memory usage: "
            f"{resource_factors['memory']:.2f} MB."
        )

    else:

        missing.append(
            "Memory usage information unavailable."
        )

    if resource_factors["radiation"] is not None:

        explanations.append(
            "Radiation exposure simulation is available."
        )

        evidence.append(
            f"Maximum selected radiation index: "
            f"{resource_factors['radiation']:.4f}."
        )

    else:

        missing.append(
            "Radiation exposure information unavailable."
        )

    if confidence in ["LOW", "INVALID"]:
        explanations.append(
            "The available evidence does not support "
            "an automatic decision."
        )

    if missing:
        explanations.append(
            "Some evidence is missing. Human review may be required."
        )

    return {
        "record_number": row_number,
        "risk_score": score,
        "confidence_status": confidence,
        "decision_status": decision,
        "explanation": " ".join(explanations),
        "evidence": " | ".join(evidence),
        "missing_information": " | ".join(missing),
        "human_review_flag": (
            confidence in ["LOW", "INVALID"]
            or bool(missing)
            or decision == "HUMAN_REVIEW_REQUIRED"
        )
    }


# END OF PART 1
# Paste Part 2 directly below this line.

# ============================================================
# SOLARGUARD - DAY 52
# EXPLAINABLE DECISION SYSTEM
# PART 2 OF 2
# Continues directly after Part 1.
# ============================================================


# ============================================================
# 9. GENERATE EXPLANATIONS
# ============================================================

explanation_rows = []

if risk_data is not None and not risk_data.empty:

    for index, row in risk_data.iterrows():

        explanation = explain_risk_record(
            row,
            index + 1
        )

        explanation_rows.append(explanation)

explanation_df = pd.DataFrame(
    explanation_rows
)

if explanation_df.empty:

    explanation_df = pd.DataFrame(
        columns=[
            "record_number",
            "risk_score",
            "confidence_status",
            "decision_status",
            "explanation",
            "evidence",
            "missing_information",
            "human_review_flag"
        ]
    )


# ============================================================
# 10. EXPLANATION SUMMARY
# ============================================================

if not explanation_df.empty:

    total_records = len(explanation_df)

    review_records = int(
        explanation_df["human_review_flag"].sum()
    )

    explained_records = int(
        explanation_df["explanation"].notna().sum()
    )

    confidence_distribution = (
        explanation_df["confidence_status"]
        .value_counts()
        .to_dict()
    )

else:

    total_records = 0
    review_records = 0
    explained_records = 0
    confidence_distribution = {}


summary_data = {
    "metric": [
        "Total Records",
        "Records with Explanations",
        "Records Requiring Human Review",
        "Human Review Percentage"
    ],
    "value": [
        total_records,
        explained_records,
        review_records,
        (
            review_records / total_records * 100
            if total_records else 0
        )
    ]
}

summary_df = pd.DataFrame(summary_data)


# ============================================================
# 11. SAVE RESULTS
# ============================================================

explanation_df.to_csv(
    OUTPUT_EXPLANATIONS,
    index=False
)

summary_df.to_csv(
    OUTPUT_SUMMARY,
    index=False
)


# ============================================================
# 12. GENERATE SCIENTIFIC REPORT
# ============================================================

report_lines = [
    "SOLARGUARD - DAY 52 EXPLAINABILITY REPORT",
    "=" * 58,
    f"Generated UTC: {datetime.now(timezone.utc).isoformat()}",
    "",
    "SUMMARY",
    "-" * 58,
    f"Total records: {total_records}",
    f"Records with explanations: {explained_records}",
    f"Records requiring human review: {review_records}",
    "",
    "CONFIDENCE DISTRIBUTION",
    "-" * 58
]

for label, count in confidence_distribution.items():

    report_lines.append(
        f"{label}: {count}"
    )

report_lines.extend([
    "",
    "DATA QUALITY",
    "-" * 58,
    f"Validation status: {quality['status']}",
    f"Valid percentage: {quality['valid_percentage']}",
    f"Validation records: {quality['record_count']}",
    "",
    "METHODOLOGICAL LIMITATIONS",
    "-" * 58,
    "1. Explanations summarize existing model outputs.",
    "2. They do not prove causal relationships.",
    "3. Resource factors are derived from simulation data.",
    "4. Missing evidence is explicitly reported.",
    "5. Confidence labels are not calibrated event probabilities.",
    "6. The system does not autonomously control spacecraft.",
    "7. Human review remains necessary when evidence is insufficient.",
    "",
    "END OF REPORT"
])

report_text = "\n".join(report_lines)

OUTPUT_REPORT.write_text(
    report_text,
    encoding="utf-8"
)


# ============================================================
# 13. DASHBOARD STYLE
# ============================================================

st.markdown(
    """
    <style>
    .stApp {
        background-color: #07111f;
        color: #e6edf7;
    }

    [data-testid="stSidebar"] {
        background-color: #0b1728;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# 14. DASHBOARD HEADER
# ============================================================

st.title("SOLARGUARD")
st.subheader("Day 52 | Explainable Decision System")

st.caption(
    "Transparent evidence summaries and decision explanations"
)


# ============================================================
# 15. TOP METRICS
# ============================================================

metric_columns = st.columns(4)

metric_columns[0].metric(
    "Total Records",
    total_records
)

metric_columns[1].metric(
    "Explained Records",
    explained_records
)

metric_columns[2].metric(
    "Human Review Required",
    review_records
)

metric_columns[3].metric(
    "Review Percentage",
    (
        f"{review_records / total_records * 100:.1f}%"
        if total_records else "N/A"
    )
)


# ============================================================
# 16. NAVIGATION
# ============================================================

selected_page = st.sidebar.radio(
    "Navigation",
    [
        "Explanation Overview",
        "Decision Explanations",
        "Evidence Analysis",
        "Human Review",
        "Reports"
    ]
)


# ============================================================
# 17. EXPLANATION OVERVIEW
# ============================================================

if selected_page == "Explanation Overview":

    st.header("Explainability Overview")

    st.dataframe(
        summary_df,
        use_container_width=True,
        hide_index=True
    )

    if not explanation_df.empty:

        confidence_chart = px.histogram(
            explanation_df,
            x="confidence_status",
            color="confidence_status",
            title="Confidence Status Distribution"
        )

        st.plotly_chart(
            confidence_chart,
            use_container_width=True
        )

        review_chart = px.pie(
            names=["Human Review Required", "No Review Flag"],
            values=[
                review_records,
                total_records - review_records
            ],
            title="Human Review Flag Distribution"
        )

        st.plotly_chart(
            review_chart,
            use_container_width=True
        )

    else:

        st.warning(
            "No risk records are available for explanation."
        )


# ============================================================
# 18. DECISION EXPLANATIONS
# ============================================================

elif selected_page == "Decision Explanations":

    st.header("Decision Explanation Records")

    if explanation_df.empty:

        st.warning(
            "No explanation records are available."
        )

    else:

        selected_record = st.selectbox(
            "Select Record",
            explanation_df["record_number"].tolist()
        )

        record = explanation_df[
            explanation_df["record_number"] == selected_record
        ].iloc[0]

        st.subheader(
            f"Record {selected_record}"
        )

        st.markdown("**Recorded Risk Score**")

        st.write(
            record["risk_score"]
            if pd.notna(record["risk_score"])
            else "Unavailable"
        )

        st.markdown("**Confidence Status**")
        st.write(record["confidence_status"])

        st.markdown("**Decision Status**")
        st.write(record["decision_status"])

        st.markdown("**Explanation**")
        st.info(record["explanation"])

        st.markdown("**Supporting Evidence**")
        st.write(record["evidence"] or "No supporting evidence available.")

        st.markdown("**Missing Information**")
        st.write(
            record["missing_information"]
            or "No missing fields identified by this check."
        )

        if record["human_review_flag"]:
            st.warning(
                "Human review is indicated by the available evidence checks."
            )
        else:
            st.success(
                "No human-review flag was raised by these checks. "
                "This does not authorize autonomous operation."
            )

        st.divider()

        st.dataframe(
            explanation_df,
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# 19. EVIDENCE ANALYSIS
# ============================================================

elif selected_page == "Evidence Analysis":

    st.header("Evidence Availability")

    evidence_metrics = pd.DataFrame([
        {
            "factor": "Risk Assessment",
            "available": risk_data is not None
        },
        {
            "factor": "Validation Data",
            "available": validation_data is not None
        },
        {
            "factor": "Resource Simulation",
            "available": resource_data is not None
        },
        {
            "factor": "Confidence Gate",
            "available": gate_data is not None
        }
    ])

    evidence_metrics["status"] = evidence_metrics[
        "available"
    ].map({
        True: "AVAILABLE",
        False: "UNAVAILABLE"
    })

    st.dataframe(
        evidence_metrics,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Resource Evidence")

    resource_display = []

    for factor_name, value in resource_factors.items():

        resource_display.append({
            "factor": factor_name,
            "value": value,
            "status": (
                "AVAILABLE" if value is not None
                else "UNAVAILABLE"
            )
        })

    st.dataframe(
        pd.DataFrame(resource_display),
        use_container_width=True,
        hide_index=True
    )

    st.info(
        "The evidence table reports data availability. "
        "It does not establish that one factor caused a particular decision."
    )


# ============================================================
# 20. HUMAN REVIEW
# ============================================================

elif selected_page == "Human Review":

    st.header("Human Review Queue")

    if explanation_df.empty:

        st.warning(
            "No explanation records are available."
        )

    else:

        review_queue = explanation_df[
            explanation_df["human_review_flag"]
        ].copy()

        if review_queue.empty:

            st.success(
                "No records were flagged by the current review rules."
            )

        else:

            st.warning(
                f"{len(review_queue)} records are flagged for human review."
            )

            st.dataframe(
                review_queue,
                use_container_width=True,
                hide_index=True
            )

    st.caption(
        "This page identifies records for review. "
        "It does not make operational decisions."
    )


# ============================================================
# 21. REPORTS
# ============================================================

elif selected_page == "Reports":

    st.header("Explainability Reports")

    st.download_button(
        label="Download Explanation Records",
        data=explanation_df.to_csv(index=False),
        file_name="day52_decision_explanations_2.csv",
        mime="text/csv"
    )

    st.download_button(
        label="Download Explanation Summary",
        data=summary_df.to_csv(index=False),
        file_name="day52_explanation_summary_2.csv",
        mime="text/csv"
    )

    st.download_button(
        label="Download Scientific Report",
        data=report_text,
        file_name="day52_explainability_report_2.txt",
        mime="text/plain"
    )

    st.text(report_text)


# ============================================================
# 22. FOOTER
# ============================================================

st.divider()

st.caption(
    "SolarGuard Research Prototype | Day 52 | "
    "Explainable Decision Support | Read Only"
)

st.caption(
    f"Generated UTC: "
    f"{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}"
)