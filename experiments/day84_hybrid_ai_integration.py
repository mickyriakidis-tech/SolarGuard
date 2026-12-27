import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

# ============================================================
# DAY 84 - HYBRID PHYSICS-CNN-LLM INTEGRATION
# PART 1 OF 2
# File: day84_hybrid_ai_integration.py
# ============================================================

from pathlib import Path
from datetime import datetime, timezone
import json
import numpy as np
import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILES = {
    "integration_status": (
        OUTPUT_DIR / "day84_hybrid_integration_status_2.csv"
    ),
    "hybrid_summary": (
        OUTPUT_DIR / "day84_hybrid_ai_summary_2.csv"
    ),
    "integration_report": (
        OUTPUT_DIR / "day84_hybrid_integration_report_2.txt"
    )
}

SOURCE_FILES = {
    "physics": (
        OUTPUT_DIR / "day36_integrated_dbm_results_2.csv"
    ),
    "digital_twin": (
        OUTPUT_DIR / "day38_resource_simulation_2.csv"
    ),
    "risk": (
        OUTPUT_DIR / "day39_hybrid_risk_results_2.csv"
    ),
    "confidence": (
        OUTPUT_DIR / "day49_decision_gate_results_2.csv"
    ),
    "cnn_model": (
        OUTPUT_DIR / "day79_cnn_model_2.keras"
    ),
    "cnn_metadata": (
        OUTPUT_DIR / "day79_cnn_metadata_2.json"
    ),
    "cnn_metrics": (
        OUTPUT_DIR / "day80_cnn_evaluation_metrics_2.csv"
    ),
    "llm_context": (
        OUTPUT_DIR / "day81_llm_context_2.json"
    ),
    "chat_history": (
        OUTPUT_DIR / "day82_chat_history_2.json"
    ),
    "explanations": (
        OUTPUT_DIR / "day83_explanations_2.csv"
    )
}


# ============================================================
# 2. GENERAL FILE LOADING
# ============================================================

def load_csv(path):
    if not path.exists():
        return None

    try:
        return pd.read_csv(path)
    except Exception as error:
        print(
            f"CSV loading failed for {path.name}: {error}"
        )
        return None


def load_json(path):
    if not path.exists():
        return None

    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception as error:
        print(
            f"JSON loading failed for {path.name}: {error}"
        )
        return None


def inspect_source_files():
    records = []

    for source_name, path in SOURCE_FILES.items():

        exists = path.exists()
        readable = False
        row_count = None
        details = ""

        if exists:

            if path.suffix.lower() == ".csv":
                dataframe = load_csv(path)

                if dataframe is not None:
                    readable = True
                    row_count = len(dataframe)
                    details = ", ".join(
                        str(column)
                        for column in dataframe.columns
                    )

            elif path.suffix.lower() == ".json":
                content = load_json(path)

                if isinstance(content, (dict, list)):
                    readable = True
                    details = type(content).__name__

            else:
                readable = path.is_file()
                details = "File exists"

        records.append({
            "source": source_name,
            "file_name": path.name,
            "exists": exists,
            "readable": readable,
            "row_count": row_count,
            "details": details
        })

    return pd.DataFrame(records)


# ============================================================
# 3. COLUMN DETECTION
# ============================================================

def find_column(dataframe, candidates):

    if dataframe is None:
        return None

    for candidate in candidates:
        if candidate in dataframe.columns:
            return candidate

    return None


def get_numeric_values(dataframe, candidates):

    column = find_column(dataframe, candidates)

    if column is None:
        return None

    values = pd.to_numeric(
        dataframe[column],
        errors="coerce"
    ).replace([np.inf, -np.inf], np.nan).dropna()

    if values.empty:
        return None

    return values


def get_latest_numeric(dataframe, candidates):

    values = get_numeric_values(dataframe, candidates)

    if values is None:
        return None

    return float(values.iloc[-1])


def get_mean_numeric(dataframe, candidates):

    values = get_numeric_values(dataframe, candidates)

    if values is None:
        return None

    return float(values.mean())


def get_max_numeric(dataframe, candidates):

    values = get_numeric_values(dataframe, candidates)

    if values is None:
        return None

    return float(values.max())


def get_min_numeric(dataframe, candidates):

    values = get_numeric_values(dataframe, candidates)

    if values is None:
        return None

    return float(values.min())


# ============================================================
# 4. LOAD ALL AVAILABLE SOURCES
# ============================================================

def load_all_sources():

    sources = {}

    for name, path in SOURCE_FILES.items():

        if path.suffix.lower() == ".csv":
            sources[name] = load_csv(path)

        elif path.suffix.lower() == ".json":
            sources[name] = load_json(path)

        else:
            sources[name] = path.exists()

    return sources


# ============================================================
# 5. PHYSICS MODEL SUMMARY
# ============================================================

def summarize_physics(dataframe):

    if dataframe is None or dataframe.empty:
        return {
            "status": "UNAVAILABLE",
            "mean_velocity_km_s": None,
            "maximum_velocity_km_s": None,
            "latest_velocity_km_s": None,
            "latest_distance_km": None
        }

    velocity_candidates = [
        "velocity_km_s",
        "cme_speed_km_s",
        "speed_km_s",
        "velocity",
        "speed"
    ]

    distance_candidates = [
        "distance_km",
        "cme_distance_km",
        "position_km",
        "distance"
    ]

    velocity_mean = get_mean_numeric(
        dataframe,
        velocity_candidates
    )

    velocity_max = get_max_numeric(
        dataframe,
        velocity_candidates
    )

    velocity_latest = get_latest_numeric(
        dataframe,
        velocity_candidates
    )

    distance_latest = get_latest_numeric(
        dataframe,
        distance_candidates
    )

    if velocity_mean is None:
        status = "SCHEMA_INCOMPLETE"
    else:
        status = "AVAILABLE"

    return {
        "status": status,
        "mean_velocity_km_s": velocity_mean,
        "maximum_velocity_km_s": velocity_max,
        "latest_velocity_km_s": velocity_latest,
        "latest_distance_km": distance_latest
    }


# ============================================================
# 6. DIGITAL TWIN SUMMARY
# ============================================================

def summarize_digital_twin(dataframe):

    if dataframe is None or dataframe.empty:
        return {
            "status": "UNAVAILABLE",
            "latest_battery_energy_wh": None,
            "minimum_battery_energy_wh": None,
            "latest_memory_used_mb": None,
            "maximum_memory_used_mb": None,
            "latest_radiation_index": None,
            "maximum_radiation_index": None
        }

    battery_candidates = [
        "battery_energy_wh",
        "remaining_energy_wh",
        "energy_wh",
        "battery_wh"
    ]

    memory_candidates = [
        "memory_used_mb",
        "memory_usage_mb",
        "used_memory_mb",
        "memory_mb"
    ]

    radiation_candidates = [
        "radiation_index",
        "radiation_exposure_index",
        "exposure_index"
    ]

    battery_latest = get_latest_numeric(
        dataframe,
        battery_candidates
    )

    battery_minimum = get_min_numeric(
        dataframe,
        battery_candidates
    )

    memory_latest = get_latest_numeric(
        dataframe,
        memory_candidates
    )

    memory_maximum = get_max_numeric(
        dataframe,
        memory_candidates
    )

    radiation_latest = get_latest_numeric(
        dataframe,
        radiation_candidates
    )

    radiation_maximum = get_max_numeric(
        dataframe,
        radiation_candidates
    )

    available_metrics = [
        battery_latest,
        memory_latest,
        radiation_latest
    ]

    if all(value is None for value in available_metrics):
        status = "SCHEMA_INCOMPLETE"
    else:
        status = "AVAILABLE"

    return {
        "status": status,
        "latest_battery_energy_wh": battery_latest,
        "minimum_battery_energy_wh": battery_minimum,
        "latest_memory_used_mb": memory_latest,
        "maximum_memory_used_mb": memory_maximum,
        "latest_radiation_index": radiation_latest,
        "maximum_radiation_index": radiation_maximum
    }


# ============================================================
# 7. RISK ASSESSMENT SUMMARY
# ============================================================

def summarize_risk(dataframe):

    if dataframe is None or dataframe.empty:
        return {
            "status": "UNAVAILABLE",
            "latest_risk_score": None,
            "mean_risk_score": None,
            "risk_category": "UNKNOWN"
        }

    risk_candidates = [
        "risk_score",
        "hybrid_risk_score",
        "total_risk_score",
        "combined_risk"
    ]

    risk_latest = get_latest_numeric(
        dataframe,
        risk_candidates
    )

    risk_mean = get_mean_numeric(
        dataframe,
        risk_candidates
    )

    category_column = find_column(
        dataframe,
        [
            "risk_category",
            "risk_level",
            "category"
        ]
    )

    if category_column is not None:
        category = str(
            dataframe[category_column].iloc[-1]
        )
    else:
        category = "NOT_AVAILABLE"

    if risk_latest is None:
        status = "SCHEMA_INCOMPLETE"
    else:
        status = "AVAILABLE"

    return {
        "status": status,
        "latest_risk_score": risk_latest,
        "mean_risk_score": risk_mean,
        "risk_category": category
    }


# ============================================================
# 8. DECISION CONFIDENCE GATE SUMMARY
# ============================================================

def summarize_confidence(dataframe):

    if dataframe is None or dataframe.empty:
        return {
            "status": "UNAVAILABLE",
            "confidence_level": "UNKNOWN",
            "recommended_action": "UNKNOWN",
            "decision_status": "UNKNOWN"
        }

    confidence_column = find_column(
        dataframe,
        [
            "confidence_status",
            "confidence_level",
            "confidence"
        ]
    )

    action_column = find_column(
        dataframe,
        [
            "recommended_action",
            "action",
            "decision"
        ]
    )

    decision_column = find_column(
        dataframe,
        [
            "decision_status",
            "status",
            "gate_status"
        ]
    )

    confidence = (
        str(dataframe[confidence_column].iloc[-1]).upper()
        if confidence_column is not None
        else "UNKNOWN"
    )

    action = (
        str(dataframe[action_column].iloc[-1]).upper()
        if action_column is not None
        else "UNKNOWN"
    )

    decision_status = (
        str(dataframe[decision_column].iloc[-1]).upper()
        if decision_column is not None
        else "UNKNOWN"
    )

    if confidence_column is None or action_column is None:
        status = "SCHEMA_INCOMPLETE"
    else:
        status = "AVAILABLE"

    return {
        "status": status,
        "confidence_level": confidence,
        "recommended_action": action,
        "decision_status": decision_status
    }


# ============================================================
# 9. CNN MODEL AND EVALUATION SUMMARY
# ============================================================

def summarize_cnn(metadata, metrics, model_exists):

    if not model_exists:
        model_status = "MODEL_FILE_MISSING"
    else:
        model_status = "MODEL_FILE_AVAILABLE"

    if not isinstance(metadata, dict):
        metadata_status = "METADATA_UNAVAILABLE"
        label_method = "UNKNOWN"
    else:
        metadata_status = "AVAILABLE"
        label_method = metadata.get(
            "label_method",
            metadata.get(
                "label_description",
                "Not specified"
            )
        )

    metric_summary = {}

    if metrics is not None and not metrics.empty:

        for metric_name in [
            "accuracy",
            "macro_f1",
            "macro_precision",
            "macro_recall"
        ]:

            matching_column = find_column(
                metrics,
                [metric_name, metric_name.upper()]
            )

            if matching_column is not None:

                values = pd.to_numeric(
                    metrics[matching_column],
                    errors="coerce"
                ).dropna()

                if not values.empty:
                    metric_summary[metric_name] = float(
                        values.iloc[-1]
                    )

    if metrics is None:
        evaluation_status = "METRICS_UNAVAILABLE"
    elif metric_summary:
        evaluation_status = "AVAILABLE"
    else:
        evaluation_status = "METRIC_SCHEMA_INCOMPLETE"

    return {
        "model_status": model_status,
        "metadata_status": metadata_status,
        "evaluation_status": evaluation_status,
        "label_method": str(label_method),
        "metrics": metric_summary
    }


# ============================================================
# 10. LLM AND EXPLAINABILITY SUMMARY
# ============================================================

def summarize_llm(context, chat_history, explanations):

    context_available = isinstance(context, dict)

    history_available = isinstance(
        chat_history,
        (dict, list)
    )

    explanations_available = (
        explanations is not None
        and not explanations.empty
    )

    return {
        "context_status": (
            "AVAILABLE"
            if context_available
            else "UNAVAILABLE"
        ),
        "chat_history_status": (
            "AVAILABLE"
            if history_available
            else "UNAVAILABLE"
        ),
        "explainability_status": (
            "AVAILABLE"
            if explanations_available
            else "UNAVAILABLE"
        ),
        "live_llm_api_connected": False,
        "assistant_type": "LOCAL_RULE_BASED_PROTOTYPE"
    }

# ============================================================
# DAY 84 - HYBRID PHYSICS-CNN-LLM INTEGRATION
# PART 2 OF 2
# Continue directly after Part 1
# ============================================================

# ============================================================
# 11. BUILD UNIFIED HYBRID SUMMARY
# ============================================================

def build_hybrid_summary(
    physics,
    digital_twin,
    risk,
    confidence,
    cnn,
    llm
):

    records = []

    def add_record(
        subsystem,
        metric,
        value,
        unit,
        status,
        interpretation
    ):

        records.append({
            "subsystem": subsystem,
            "metric": metric,
            "value": value,
            "unit": unit,
            "status": status,
            "interpretation": interpretation
        })

    add_record(
        "Physics",
        "Mean CME velocity",
        physics["mean_velocity_km_s"],
        "km/s",
        physics["status"],
        "Mean velocity in the available DBM simulation."
    )

    add_record(
        "Physics",
        "Latest CME velocity",
        physics["latest_velocity_km_s"],
        "km/s",
        physics["status"],
        "Latest available simulated velocity."
    )

    add_record(
        "Physics",
        "Latest CME distance",
        physics["latest_distance_km"],
        "km",
        physics["status"],
        "Latest available simulated distance."
    )

    add_record(
        "Digital Twin",
        "Latest battery energy",
        digital_twin["latest_battery_energy_wh"],
        "Wh",
        digital_twin["status"],
        "Latest available simulated battery energy."
    )

    add_record(
        "Digital Twin",
        "Latest memory usage",
        digital_twin["latest_memory_used_mb"],
        "MB",
        digital_twin["status"],
        "Latest available simulated memory usage."
    )

    add_record(
        "Digital Twin",
        "Latest radiation index",
        digital_twin["latest_radiation_index"],
        "normalized index",
        digital_twin["status"],
        "Latest available simulated radiation exposure index."
    )

    add_record(
        "Risk Assessment",
        "Latest risk score",
        risk["latest_risk_score"],
        "score units",
        risk["status"],
        "Risk score produced by the prototype risk model."
    )

    add_record(
        "Risk Assessment",
        "Risk category",
        risk["risk_category"],
        "category",
        risk["status"],
        "Category reported by the available risk dataset."
    )

    add_record(
        "Confidence Gate",
        "Confidence level",
        confidence["confidence_level"],
        "evidence status",
        confidence["status"],
        "Evidence sufficiency label, not event probability."
    )

    add_record(
        "Confidence Gate",
        "Recommended action",
        confidence["recommended_action"],
        "action label",
        confidence["status"],
        "Prototype recommendation; human review remains necessary."
    )

    add_record(
        "CNN",
        "Model file",
        cnn["model_status"],
        "status",
        cnn["model_status"],
        "Checks whether the trained CNN model file exists."
    )

    add_record(
        "CNN",
        "Evaluation status",
        cnn["evaluation_status"],
        "status",
        cnn["evaluation_status"],
        "Checks whether CNN evaluation metrics are available."
    )

    for metric_name, metric_value in cnn["metrics"].items():

        add_record(
            "CNN",
            metric_name,
            metric_value,
            "metric value",
            "AVAILABLE",
            "Metric from the saved CNN evaluation results."
        )

    add_record(
        "LLM",
        "Context package",
        llm["context_status"],
        "status",
        llm["context_status"],
        "Availability of the structured scientific context."
    )

    add_record(
        "LLM",
        "Chat history",
        llm["chat_history_status"],
        "status",
        llm["chat_history_status"],
        "Availability of the local assistant chat history."
    )

    add_record(
        "Explainability",
        "Explanation dataset",
        llm["explainability_status"],
        "status",
        llm["explainability_status"],
        "Availability of the Day83 explanation dataset."
    )

    add_record(
        "LLM",
        "Live external API",
        "NOT_CONNECTED",
        "integration status",
        "NOT_CONNECTED",
        "No external LLM inference API is connected."
    )

    return pd.DataFrame(records)


# ============================================================
# 12. SUBSYSTEM INTEGRATION STATUS
# ============================================================

def build_integration_status(source_status, summaries):

    status_lookup = {}

    if source_status is not None:

        for _, row in source_status.iterrows():

            status_lookup[row["source"]] = {
                "exists": bool(row["exists"]),
                "readable": bool(row["readable"]),
                "file_name": row["file_name"]
            }

    subsystem_sources = {
        "Physics": ["physics"],
        "Digital Twin": ["digital_twin"],
        "Risk Assessment": ["risk"],
        "Confidence Gate": ["confidence"],
        "CNN": [
            "cnn_model",
            "cnn_metadata",
            "cnn_metrics"
        ],
        "LLM Context": ["llm_context"],
        "Chat History": ["chat_history"],
        "Explainability": ["explanations"]
    }

    records = []

    for subsystem, source_names in subsystem_sources.items():

        available_count = 0

        for source_name in source_names:

            source_info = status_lookup.get(
                source_name,
                {}
            )

            if (
                source_info.get("exists", False)
                and source_info.get("readable", False)
            ):
                available_count += 1

        total_count = len(source_names)

        if available_count == total_count:
            status = "COMPLETE"
        elif available_count > 0:
            status = "PARTIAL"
        else:
            status = "MISSING"

        records.append({
            "subsystem": subsystem,
            "available_sources": available_count,
            "expected_sources": total_count,
            "integration_status": status
        })

    records.append({
        "subsystem": "External LLM API",
        "available_sources": 0,
        "expected_sources": 1,
        "integration_status": "NOT_CONNECTED"
    })

    return pd.DataFrame(records)


# ============================================================
# 13. ARCHITECTURE DESCRIPTION
# ============================================================

def build_architecture_description():

    return [
        "1. Space Weather Data Layer",
        " Historical and current measurements are processed.",
        "",
        "2. Physics Layer",
        " The Drag-Based Model provides simulated CME propagation.",
        "",
        "3. Digital Twin Layer",
        " Hypothetical spacecraft resources are simulated.",
        "",
        "4. CNN Layer",
        " A 1D-CNN classifies patterns using the prepared dataset.",
        "",
        "5. Risk Assessment Layer",
        " Physics and resource indicators contribute to a risk score.",
        "",
        "6. Decision Confidence Gate",
        " Evidence sufficiency is assessed before a recommendation.",
        "",
        "7. Explainability Layer",
        " Available model outputs are converted into explanations.",
        "",
        "8. AI Assistant Layer",
        " A local rule-based assistant uses structured scientific context.",
        "",
        "9. Human Review",
        " The prototype does not autonomously control spacecraft."
    ]


# ============================================================
# 14. INTEGRATION REPORT
# ============================================================

def generate_report(
    source_status,
    integration_status,
    physics,
    digital_twin,
    risk,
    confidence,
    cnn,
    llm,
    summary
):

    lines = []

    lines.append("SOLARGUARD HYBRID AI INTEGRATION REPORT")
    lines.append("=" * 60)
    lines.append(
        f"Generated UTC: "
        f"{datetime.now(timezone.utc).isoformat()}"
    )
    lines.append("")

    lines.append("1. SOURCE AVAILABILITY")
    lines.append("-" * 60)

    for _, row in source_status.iterrows():

        lines.append(
            f"{row['source']}: "
            f"exists={row['exists']}, "
            f"readable={row['readable']}"
        )

    lines.append("")
    lines.append("2. SUBSYSTEM INTEGRATION STATUS")
    lines.append("-" * 60)

    for _, row in integration_status.iterrows():

        lines.append(
            f"{row['subsystem']}: "
            f"{row['integration_status']} "
            f"({row['available_sources']}/"
            f"{row['expected_sources']})"
        )

    lines.append("")
    lines.append("3. PHYSICS SUMMARY")
    lines.append("-" * 60)

    lines.append(f"Status: {physics['status']}")
    lines.append(
        f"Mean velocity: {physics['mean_velocity_km_s']}"
    )
    lines.append(
        f"Latest velocity: {physics['latest_velocity_km_s']}"
    )
    lines.append(
        f"Latest distance: {physics['latest_distance_km']}"
    )

    lines.append("")
    lines.append("4. DIGITAL TWIN SUMMARY")
    lines.append("-" * 60)

    lines.append(f"Status: {digital_twin['status']}")
    lines.append(
        f"Latest battery energy: "
        f"{digital_twin['latest_battery_energy_wh']}"
    )
    lines.append(
        f"Latest memory usage: "
        f"{digital_twin['latest_memory_used_mb']}"
    )
    lines.append(
        f"Latest radiation index: "
        f"{digital_twin['latest_radiation_index']}"
    )

    lines.append("")
    lines.append("5. RISK AND CONFIDENCE")
    lines.append("-" * 60)

    lines.append(f"Risk status: {risk['status']}")
    lines.append(
        f"Latest risk score: {risk['latest_risk_score']}"
    )
    lines.append(
        f"Risk category: {risk['risk_category']}"
    )
    lines.append(
        f"Confidence status: {confidence['status']}"
    )
    lines.append(
        f"Confidence level: {confidence['confidence_level']}"
    )
    lines.append(
        f"Recommended action: {confidence['recommended_action']}"
    )
    lines.append(
        f"Decision status: {confidence['decision_status']}"
    )

    lines.append("")
    lines.append("6. CNN STATUS")
    lines.append("-" * 60)

    lines.append(f"Model: {cnn['model_status']}")
    lines.append(f"Metadata: {cnn['metadata_status']}")
    lines.append(f"Evaluation: {cnn['evaluation_status']}")
    lines.append(f"Label method: {cnn['label_method']}")

    for metric_name, metric_value in cnn["metrics"].items():

        lines.append(
            f"{metric_name}: {metric_value}"
        )

    lines.append("")
    lines.append("7. AI ASSISTANT AND EXPLAINABILITY")
    lines.append("-" * 60)

    lines.append(
        f"Context: {llm['context_status']}"
    )
    lines.append(
        f"Chat history: {llm['chat_history_status']}"
    )
    lines.append(
        f"Explainability: {llm['explainability_status']}"
    )
    lines.append(
        f"Assistant type: {llm['assistant_type']}"
    )
    lines.append(
        f"Live external LLM API: "
        f"{llm['live_llm_api_connected']}"
    )

    lines.append("")
    lines.append("8. UNIFIED SUMMARY")
    lines.append("-" * 60)

    lines.append(
        f"Total summary records: {len(summary)}"
    )

    lines.append("")
    lines.append("9. ARCHITECTURE")
    lines.append("-" * 60)

    lines.extend(build_architecture_description())

    lines.append("")
    lines.append("10. SCIENTIFIC LIMITATIONS")
    lines.append("-" * 60)

    limitations = [
        "The spacecraft profile is hypothetical.",
        "The Digital Twin is a simulation prototype.",
        "The DBM parameters are not calibrated here.",
        "CNN labels are heuristic unless independently verified.",
        "CNN classification is not automatically a forecast.",
        "Confidence labels represent evidence sufficiency.",
        "Risk scores are prototype outputs, not calibrated probabilities.",
        "The local assistant is rule-based, not a live external LLM.",
        "The assistant does not override the Confidence Gate.",
        "No real spacecraft is controlled by this system.",
        "Human review remains necessary."
    ]

    lines.extend(
        f"- {item}" for item in limitations
    )

    lines.append("")
    lines.append("END OF REPORT")

    with open(
        OUTPUT_FILES["integration_report"],
        "w",
        encoding="utf-8"
    ) as file:

        file.write("\n".join(lines))


# ============================================================
# 15. MAIN EXECUTION
# ============================================================

def main():

    print("=" * 65)
    print("SOLARGUARD - DAY 84 HYBRID AI INTEGRATION")
    print("=" * 65)

    print("\nLoading source files...")

    source_status = inspect_source_files()
    sources = load_all_sources()

    print("Preparing subsystem summaries...")

    physics = summarize_physics(
        sources.get("physics")
    )

    digital_twin = summarize_digital_twin(
        sources.get("digital_twin")
    )

    risk = summarize_risk(
        sources.get("risk")
    )

    confidence = summarize_confidence(
        sources.get("confidence")
    )

    cnn = summarize_cnn(
        sources.get("cnn_metadata"),
        sources.get("cnn_metrics"),
        bool(sources.get("cnn_model"))
    )

    llm = summarize_llm(
        sources.get("llm_context"),
        sources.get("chat_history"),
        sources.get("explanations")
    )

    print("Building unified hybrid summary...")

    summary = build_hybrid_summary(
        physics,
        digital_twin,
        risk,
        confidence,
        cnn,
        llm
    )

    integration_status = build_integration_status(
        source_status,
        {
            "physics": physics,
            "digital_twin": digital_twin,
            "risk": risk,
            "confidence": confidence,
            "cnn": cnn,
            "llm": llm
        }
    )

    print("Saving integration outputs...")

    source_status.to_csv(
        OUTPUT_FILES["integration_status"],
        index=False
    )

    summary.to_csv(
        OUTPUT_FILES["hybrid_summary"],
        index=False
    )

    generate_report(
        source_status,
        integration_status,
        physics,
        digital_twin,
        risk,
        confidence,
        cnn,
        llm,
        summary
    )

    print("\nINTEGRATION STATUS")
    print("-" * 65)

    print(
        integration_status.to_string(index=False)
    )

    print("\nHYBRID SUMMARY")
    print("-" * 65)

    print(
        summary.to_string(index=False)
    )

    print("\nOUTPUT FILES")
    print("-" * 65)

    for output_name, output_path in OUTPUT_FILES.items():
        print(f"{output_name}: {output_path}")

    print("\nDay 84 integration completed.")
    print("Review the report before interpreting the results.")


if __name__ == "__main__":
    main()