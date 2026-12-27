from pathlib import Path
from datetime import datetime, timezone
import json
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore", category=FutureWarning)

# ------------------------------------------------------------
# 1. PATHS AND CONFIGURATION
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FILES = {
    "physics": OUTPUT_DIR / "day36_integrated_dbm_results_2.csv",
    "resources": OUTPUT_DIR / "day38_resource_simulation_2.csv",
    "risk": OUTPUT_DIR / "day39_hybrid_risk_results_2.csv",
    "gate": OUTPUT_DIR / "day49_decision_gate_results_2.csv",
    "cnn": OUTPUT_DIR / "day62_cnn_predictions_normalized_2.csv",
    "cnn_status": OUTPUT_DIR / "day62_ml_integration_status_2.csv",
}

OUTPUTS = {
    "results": OUTPUT_DIR / "day64_hybrid_decision_results_2.csv",
    "components": OUTPUT_DIR / "day64_engine_component_status_2.csv",
    "audit": OUTPUT_DIR / "day64_decision_audit_2.csv",
    "summary": OUTPUT_DIR / "day64_hybrid_decision_summary_2.csv",
    "plot": OUTPUT_DIR / "day64_hybrid_decision_2.png",
    "metadata": OUTPUT_DIR / "day64_hybrid_decision_metadata_2.json",
    "report": OUTPUT_DIR / "day64_hybrid_decision_report_2.txt",
}


# ------------------------------------------------------------
# 2. INPUT LOADING
# ------------------------------------------------------------

def load_csv(path, module_name):
    if not path.exists():
        print(f"{module_name}: input file not found.")
        return pd.DataFrame()

    try:
        data = pd.read_csv(path)
        print(f"{module_name}: loaded {len(data)} rows.")
        return data
    except Exception as exc:
        print(f"{module_name}: could not read file: {exc}")
        return pd.DataFrame()


def load_all_inputs():
    return {
        name: load_csv(path, name.upper())
        for name, path in FILES.items()
    }


# ------------------------------------------------------------
# 3. RECORD SELECTION
# ------------------------------------------------------------

def latest_record(data):
    if data.empty:
        return {}

    timestamp_columns = [
        "timestamp",
        "time_tag",
        "datetime",
        "cnn_timestamp",
    ]

    for column in timestamp_columns:
        if column in data.columns:
            parsed = pd.to_datetime(
                data[column],
                errors="coerce",
                utc=True
            )

            if parsed.notna().any():
                latest_index = parsed.idxmax()
                return data.loc[latest_index].to_dict()

    return data.iloc[-1].to_dict()


# ------------------------------------------------------------
# 4. VALUE EXTRACTION HELPERS
# ------------------------------------------------------------

def find_numeric(record, candidates):
    for column in candidates:
        if column in record:
            value = pd.to_numeric(
                pd.Series([record[column]]),
                errors="coerce"
            ).iloc[0]

            if pd.notna(value) and np.isfinite(float(value)):
                return float(value), column

    return None, None


def find_text(record, candidates, default="UNKNOWN"):
    for column in candidates:
        if column in record and pd.notna(record[column]):
            value = str(record[column]).strip()

            if value and value.lower() not in {
                "nan", "none", "null", "unknown"
            }:
                return value, column

    return default, None


# ------------------------------------------------------------
# 5. COMPONENT SCHEMA INSPECTION
# ------------------------------------------------------------

def inspect_component(data, name, required_columns=None):
    required_columns = required_columns or []

    if data.empty:
        return {
            "component": name,
            "available": False,
            "row_count": 0,
            "schema_status": "MISSING_OR_EMPTY",
            "missing_columns": ";".join(required_columns),
        }

    missing = [
        column for column in required_columns
        if column not in data.columns
    ]

    return {
        "component": name,
        "available": True,
        "row_count": int(len(data)),
        "schema_status": (
            "SCHEMA_OK" if not missing else "SCHEMA_PARTIAL"
        ),
        "missing_columns": ";".join(missing),
    }


# ------------------------------------------------------------
# 6. PHYSICS EXTRACTION
# ------------------------------------------------------------

def extract_physics(data):
    record = latest_record(data)

    velocity, velocity_column = find_numeric(
        record,
        [
            "velocity_km_s",
            "speed_km_s",
            "velocity",
            "speed",
        ]
    )

    distance, distance_column = find_numeric(
        record,
        [
            "distance_solar_radii",
            "distance_km",
            "distance",
        ]
    )

    return {
        "physics_available": bool(record),
        "physics_velocity_km_s": velocity,
        "physics_velocity_source_column": velocity_column,
        "physics_distance_value": distance,
        "physics_distance_source_column": distance_column,
        "physics_record_count": int(len(data)),
    }


# ------------------------------------------------------------
# 7. SPACECRAFT RESOURCE EXTRACTION
# ------------------------------------------------------------

def extract_resources(data):
    record = latest_record(data)

    energy, energy_column = find_numeric(
        record,
        [
            "battery_energy_wh",
            "energy_wh",
            "remaining_energy_wh",
            "battery_wh",
        ]
    )

    memory, memory_column = find_numeric(
        record,
        [
            "memory_used_mb",
            "memory_usage_mb",
            "memory_mb",
            "memory_used",
        ]
    )

    # Day 38 uses radiation_exposure_index.
    # The additional aliases support older output schemas.
    radiation, radiation_column = find_numeric(
        record,
        [
            "radiation_exposure_index",
            "radiation_index",
            "radiation_level",
            "radiation_risk",
        ]
    )

    return {
        "resources_available": bool(record),
        "resource_energy_value": energy,
        "resource_energy_source_column": energy_column,
        "resource_memory_value": memory,
        "resource_memory_source_column": memory_column,
        "resource_radiation_value": radiation,
        "resource_radiation_source_column": radiation_column,
        "resource_record_count": int(len(data)),
    }


# ------------------------------------------------------------
# 8. HYBRID RISK EXTRACTION
# ------------------------------------------------------------

def extract_risk(data):
    record = latest_record(data)

    # Day 39 uses hybrid_risk_score.
    risk_score, risk_column = find_numeric(
        record,
        [
            "hybrid_risk_score",
            "risk_score",
            "overall_risk",
        ]
    )

    risk_category, category_column = find_text(
        record,
        [
            "risk_category",
            "risk_level",
            "category",
        ]
    )

    return {
        "risk_available": bool(record),
        "risk_score": risk_score,
        "risk_score_source_column": risk_column,
        "risk_category": risk_category,
        "risk_category_source_column": category_column,
        "risk_record_count": int(len(data)),
    }


# ------------------------------------------------------------
# 9. DECISION CONFIDENCE GATE EXTRACTION
# ------------------------------------------------------------

def extract_gate(data):
    record = latest_record(data)

    confidence, confidence_column = find_text(
        record,
        ["confidence_status"]
    )

    action, action_column = find_text(
        record,
        ["recommended_action", "action"]
    )

    decision_status, status_column = find_text(
        record,
        ["decision_status", "gate_status"]
    )

    explanation, explanation_column = find_text(
        record,
        [
            "gate_explanation",
            "quality_guard_reason",
            "source_reason",
            "explanation",
        ],
        default="No explanation available."
    )

    return {
        "gate_available": bool(record),
        "gate_confidence": confidence.upper(),
        "gate_confidence_source_column": confidence_column,
        "gate_recommended_action": action.upper(),
        "gate_action_source_column": action_column,
        "gate_decision_status": decision_status.upper(),
        "gate_status_source_column": status_column,
        "gate_explanation": explanation,
        "gate_explanation_source_column": explanation_column,
        "gate_record_count": int(len(data)),
    }


# ------------------------------------------------------------
# 10. CNN EXTRACTION
# ------------------------------------------------------------

def extract_cnn(data, status_data):
    record = latest_record(data)
    status_record = latest_record(status_data)

    prediction, prediction_column = find_text(
        record,
        [
            "cnn_prediction",
            "predicted_class",
            "prediction",
            "predicted_label",
            "class_name",
        ]
    )

    confidence, confidence_column = find_numeric(
        record,
        [
            "cnn_confidence",
            "prediction_confidence",
            "confidence_score",
            "probability",
        ]
    )

    status_text, status_column = find_text(
        status_record,
        [
            "cnn_status",
            "component_status",
            "status",
        ],
        default="UNKNOWN"
    )

    available = bool(record) and prediction_column is not None

    return {
        "cnn_available": available,
        "cnn_prediction": (
            prediction if available else "NOT_AVAILABLE"
        ),
        "cnn_prediction_source_column": prediction_column,
        "cnn_confidence": confidence if available else None,
        "cnn_confidence_source_column": confidence_column,
        "cnn_integration_status": status_text.upper(),
        "cnn_status_source_column": status_column,
        "cnn_record_count": int(len(data)),
    }


# ------------------------------------------------------------
# 11. COMPONENT STATUS TABLE
# ------------------------------------------------------------

def build_component_status(inputs, extracted):
    checks = [
        inspect_component(
            inputs["physics"],
            "PHYSICS",
            ["velocity_km_s"]
        ),
        inspect_component(
            inputs["resources"],
            "RESOURCES"
        ),
        inspect_component(
            inputs["risk"],
            "HYBRID_RISK",
            ["hybrid_risk_score"]
        ),
        inspect_component(
            inputs["gate"],
            "CONFIDENCE_GATE",
            ["confidence_status", "recommended_action"]
        ),
        inspect_component(
            inputs["cnn"],
            "CNN"
        ),
    ]

    component_status = pd.DataFrame(checks)

    availability = {
        "PHYSICS": extracted["physics_available"],
        "RESOURCES": extracted["resources_available"],
        "HYBRID_RISK": extracted["risk_available"],
        "CONFIDENCE_GATE": extracted["gate_available"],
        "CNN": extracted["cnn_available"],
    }

    component_status["usable_for_engine"] = (
        component_status["component"]
        .map(availability)
        .fillna(False)
    )

    return component_status

# ------------------------------------------------------------
# 12. ENGINE STATUS
# ------------------------------------------------------------

def determine_engine_status(extracted):
    required = [
        extracted["physics_available"],
        extracted["resources_available"],
        extracted["risk_available"],
        extracted["gate_available"],
    ]

    if not all(required):
        return "INSUFFICIENT_CORE_INPUTS"

    if not extracted["cnn_available"]:
        return "PARTIAL_INPUTS_CNN_UNAVAILABLE"

    return "ALL_COMPONENTS_AVAILABLE"


# ------------------------------------------------------------
# 13. RECOMMENDATION STATUS
# ------------------------------------------------------------

def determine_recommendation_status(extracted, engine_status):
    if engine_status == "INSUFFICIENT_CORE_INPUTS":
        return "DEFERRED_MISSING_CORE_INPUTS"

    confidence = extracted["gate_confidence"]
    action = extracted["gate_recommended_action"]
    gate_status = extracted["gate_decision_status"]

    if confidence in ["LOW", "INVALID", "UNKNOWN"]:
        return "DEFERRED_HUMAN_REVIEW_REQUIRED"

    if gate_status == "HUMAN_REVIEW_REQUIRED":
        return "DEFERRED_HUMAN_REVIEW_REQUIRED"

    if action in [
        "UNKNOWN",
        "NONE",
        "NAN",
        "NO_ACTION_AVAILABLE",
        "BLOCKED_STATUS",
    ]:
        return "DEFERRED_NO_VALID_GATE_ACTION"

    if not extracted["cnn_available"]:
        return "PROVISIONAL_REVIEW_CNN_UNAVAILABLE"

    if confidence == "MEDIUM":
        return "PROVISIONAL_HUMAN_REVIEW"

    if confidence == "HIGH":
        return "PROVISIONAL_GATE_OUTPUT"

    return "DEFERRED_UNCLASSIFIED_GATE_STATE"


# ------------------------------------------------------------
# 14. BUILD HYBRID ENGINE RESULT
# ------------------------------------------------------------

def build_engine_result(extracted):
    engine_status = determine_engine_status(extracted)

    recommendation_status = determine_recommendation_status(
        extracted,
        engine_status
    )

    result = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        **extracted,
        "engine_status": engine_status,
        "recommendation_status": recommendation_status,
        "decision_engine_type": "RESEARCH_DECISION_SUPPORT_PROTOTYPE",
        "autonomous_control_enabled": False,
        "human_operator_authority": True,
        "independent_timestamp_alignment_verified": False,
    }

    # Preserve the existing Gate output.
    # Do not generate or execute spacecraft commands.
    result["engine_action"] = (
        extracted["gate_recommended_action"]
        if extracted["gate_available"]
        else "NONE"
    )

    result["engine_explanation"] = (
        "The engine summarizes available module outputs. "
        "It does not independently validate model accuracy, "
        "synchronize timestamps, or authorize spacecraft actions. "
        "Human operator authority is retained."
    )

    return result


# ------------------------------------------------------------
# 15. DECISION AUDIT
# ------------------------------------------------------------

def build_audit(result):
    checks = []

    checks.append({
        "audit_check": "PHYSICS_INPUT",
        "status": (
            "PASS" if result["physics_available"] else "FAIL"
        ),
        "details": (
            f"Records: {result['physics_record_count']}; "
            f"Velocity: {result['physics_velocity_km_s']}"
        ),
    })

    checks.append({
        "audit_check": "RESOURCE_INPUT",
        "status": (
            "PASS" if result["resources_available"] else "FAIL"
        ),
        "details": (
            f"Records: {result['resource_record_count']}; "
            f"Radiation: {result['resource_radiation_value']}; "
            f"Source: {result['resource_radiation_source_column']}"
        ),
    })

    checks.append({
        "audit_check": "RISK_INPUT",
        "status": (
            "PASS"
            if result["risk_available"]
            and result["risk_score"] is not None
            else "FAIL"
        ),
        "details": (
            f"Risk score: {result['risk_score']}; "
            f"Source: {result['risk_score_source_column']}"
        ),
    })

    checks.append({
        "audit_check": "CONFIDENCE_GATE_INPUT",
        "status": (
            "PASS" if result["gate_available"] else "FAIL"
        ),
        "details": (
            f"Confidence: {result['gate_confidence']}; "
            f"Action: {result['gate_recommended_action']}; "
            f"Decision: {result['gate_decision_status']}"
        ),
    })

    checks.append({
        "audit_check": "CNN_INPUT",
        "status": (
            "PASS" if result["cnn_available"] else "UNAVAILABLE"
        ),
        "details": (
            f"Prediction: {result['cnn_prediction']}; "
            f"Records: {result['cnn_record_count']}"
        ),
    })

    checks.append({
        "audit_check": "RADIATION_FIELD_MAPPING",
        "status": (
            "PASS"
            if result["resource_radiation_value"] is not None
            else "REVIEW_REQUIRED"
        ),
        "details": (
            f"Value: {result['resource_radiation_value']}; "
            f"Source column: "
            f"{result['resource_radiation_source_column']}"
        ),
    })

    checks.append({
        "audit_check": "TIMESTAMP_ALIGNMENT",
        "status": "NOT_VERIFIED",
        "details": (
            "Latest records from separate files are not guaranteed "
            "to represent the same observation time."
        ),
    })

    checks.append({
        "audit_check": "AUTONOMOUS_CONTROL",
        "status": "DISABLED",
        "details": (
            "The prototype does not issue spacecraft commands."
        ),
    })

    return pd.DataFrame(checks)


# ------------------------------------------------------------
# 16. HYBRID DECISION SUMMARY
# ------------------------------------------------------------

def build_summary(result):
    rows = [
        {
            "metric": "engine_status",
            "value": result["engine_status"],
        },
        {
            "metric": "recommendation_status",
            "value": result["recommendation_status"],
        },
        {
            "metric": "physics_available",
            "value": result["physics_available"],
        },
        {
            "metric": "resources_available",
            "value": result["resources_available"],
        },
        {
            "metric": "risk_available",
            "value": result["risk_available"],
        },
        {
            "metric": "gate_available",
            "value": result["gate_available"],
        },
        {
            "metric": "cnn_available",
            "value": result["cnn_available"],
        },
        {
            "metric": "gate_confidence",
            "value": result["gate_confidence"],
        },
        {
            "metric": "gate_recommended_action",
            "value": result["gate_recommended_action"],
        },
        {
            "metric": "risk_score",
            "value": result["risk_score"],
        },
        {
            "metric": "radiation_value",
            "value": result["resource_radiation_value"],
        },
        {
            "metric": "radiation_source_column",
            "value": result["resource_radiation_source_column"],
        },
        {
            "metric": "autonomous_control_enabled",
            "value": False,
        },
        {
            "metric": "timestamp_alignment_verified",
            "value": False,
        },
    ]

    return pd.DataFrame(rows)


# ------------------------------------------------------------
# 17. COMPONENT AVAILABILITY PLOT
# ------------------------------------------------------------

def create_plot(result):
    labels = [
        "Physics",
        "Resources",
        "Hybrid Risk",
        "Confidence Gate",
        "CNN",
    ]

    values = [
        int(result["physics_available"]),
        int(result["resources_available"]),
        int(result["risk_available"]),
        int(result["gate_available"]),
        int(result["cnn_available"]),
    ]

    fig, ax = plt.subplots(figsize=(10, 5))

    bars = ax.bar(
        labels,
        values,
        edgecolor="black"
    )

    ax.set_ylim(0, 1.25)
    ax.set_yticks([0, 1])
    ax.set_yticklabels([
        "Unavailable",
        "Available"
    ])

    ax.set_title(
        "SolarGuard Day 64 - Component Availability"
    )

    ax.set_ylabel("Input availability")
    ax.grid(axis="y", alpha=0.25)

    for bar, value in zip(bars, values):
        label = "Available" if value else "Unavailable"

        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.04,
            label,
            ha="center",
            fontsize=9
        )

    plt.xticks(rotation=15)
    plt.tight_layout()

    plt.savefig(
        OUTPUTS["plot"],
        dpi=160
    )

    plt.close()


# ------------------------------------------------------------
# 18. REPORT GENERATION
# ------------------------------------------------------------

def write_report(result, audit, summary):
    lines = [
        "SOLARGUARD DAY 64 - HYBRID DECISION ENGINE",
        "=" * 60,
        "",
        f"Generated UTC: {result['generated_utc']}",
        f"Engine status: {result['engine_status']}",
        f"Recommendation status: {result['recommendation_status']}",
        "",
        "COMPONENT AVAILABILITY",
        "-" * 35,
        f"Physics available: {result['physics_available']}",
        f"Resources available: {result['resources_available']}",
        f"Hybrid risk available: {result['risk_available']}",
        f"Confidence Gate available: {result['gate_available']}",
        f"CNN available: {result['cnn_available']}",
        "",
        "EXTRACTED VALUES",
        "-" * 35,
        f"Physics velocity (km/s): {result['physics_velocity_km_s']}",
        f"Physics distance: {result['physics_distance_value']}",
        f"Physics distance source: {result['physics_distance_source_column']}",
        f"Resource energy: {result['resource_energy_value']}",
        f"Resource memory: {result['resource_memory_value']}",
        f"Radiation index: {result['resource_radiation_value']}",
        f"Radiation source column: {result['resource_radiation_source_column']}",
        f"Risk score: {result['risk_score']}",
        f"Risk score source: {result['risk_score_source_column']}",
        f"Risk category: {result['risk_category']}",
        f"Gate confidence: {result['gate_confidence']}",
        f"Gate action: {result['gate_recommended_action']}",
        f"Gate status: {result['gate_decision_status']}",
        f"CNN prediction: {result['cnn_prediction']}",
        "",
        "ENGINE INTERPRETATION",
        "-" * 35,
        result["engine_explanation"],
        "",
        "AUDIT RESULTS",
        "-" * 35,
    ]

    for _, row in audit.iterrows():
        lines.append(
            f"{row['audit_check']}: "
            f"{row['status']} - {row['details']}"
        )

    lines.extend([
        "",
        "SCIENTIFIC LIMITATIONS",
        "-" * 35,
        "1. Latest records from separate files may not be time-aligned.",
        "2. Component availability does not establish model accuracy.",
        "3. CNN outputs are not treated as validated forecasts.",
        "4. Risk scores are not calibrated event probabilities.",
        "5. Gate confidence describes evidence sufficiency.",
        "6. Resource profiles are simulation inputs.",
        "7. The engine does not control real spacecraft.",
        "8. Human operator authority remains in place.",
        "",
        "END OF REPORT",
    ])

    OUTPUTS["report"].write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


# ------------------------------------------------------------
# 19. METADATA GENERATION
# ------------------------------------------------------------

def write_metadata(result, component_status, audit):
    metadata = {
        "project": "SolarGuard",
        "day": 64,
        "module": "Hybrid Decision Engine",
        "generated_utc": result["generated_utc"],
        "engine_status": result["engine_status"],
        "recommendation_status": result["recommendation_status"],
        "input_files": {
            name: str(path)
            for name, path in FILES.items()
        },
        "output_files": {
            name: str(path)
            for name, path in OUTPUTS.items()
        },
        "component_availability": {
            "physics": bool(result["physics_available"]),
            "resources": bool(result["resources_available"]),
            "hybrid_risk": bool(result["risk_available"]),
            "confidence_gate": bool(result["gate_available"]),
            "cnn": bool(result["cnn_available"]),
        },
        "radiation_mapping": {
            "value": result["resource_radiation_value"],
            "source_column": result["resource_radiation_source_column"],
        },
        "risk_mapping": {
            "value": result["risk_score"],
            "source_column": result["risk_score_source_column"],
        },
        "timestamp_alignment_verified": False,
        "autonomous_control_enabled": False,
        "human_operator_authority": True,
        "component_status_records": int(len(component_status)),
        "audit_records": int(len(audit)),
        "limitations": [
            "Component availability does not prove scientific accuracy.",
            "Latest records may not be time-aligned.",
            "CNN outputs require independent evaluation.",
            "No autonomous spacecraft control is implemented.",
        ],
    }

    OUTPUTS["metadata"].write_text(
        json.dumps(
            metadata,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )


# ------------------------------------------------------------
# 20. MAIN EXECUTION
# ------------------------------------------------------------

def main():
    print("\nStarting SolarGuard Day 64...")
    print("Loading project inputs...")

    inputs = load_all_inputs()

    physics = extract_physics(inputs["physics"])
    resources = extract_resources(inputs["resources"])
    risk = extract_risk(inputs["risk"])
    gate = extract_gate(inputs["gate"])

    cnn = extract_cnn(
        inputs["cnn"],
        inputs["cnn_status"]
    )

    extracted = {
        **physics,
        **resources,
        **risk,
        **gate,
        **cnn,
    }

    component_status = build_component_status(
        inputs,
        extracted
    )

    result = build_engine_result(extracted)

    results_df = pd.DataFrame([result])
    audit_df = build_audit(result)
    summary_df = build_summary(result)

    # Save primary result.
    results_df.to_csv(
        OUTPUTS["results"],
        index=False
    )

    # Save component status.
    component_status.to_csv(
        OUTPUTS["components"],
        index=False
    )

    # Save decision audit.
    audit_df.to_csv(
        OUTPUTS["audit"],
        index=False
    )

    # Save summary.
    summary_df.to_csv(
        OUTPUTS["summary"],
        index=False
    )

    # Create plot and report.
    create_plot(result)
    write_report(result, audit_df, summary_df)

    # Save metadata.
    write_metadata(
        result,
        component_status,
        audit_df
    )

    print("\nDay 64 completed.")
    print(f"Engine status: {result['engine_status']}")
    print(
        "Recommendation status: "
        f"{result['recommendation_status']}"
    )

    print("\nExtracted resource values:")
    print(
        "Radiation value: "
        f"{result['resource_radiation_value']}"
    )
    print(
        "Radiation source column: "
        f"{result['resource_radiation_source_column']}"
    )

    print("\nOutput files:")

    for name, path in OUTPUTS.items():
        print(f"{name}: {path}")

    print("\nComponent status:")
    print(
        component_status[
            [
                "component",
                "available",
                "schema_status",
                "usable_for_engine",
            ]
        ].to_string(index=False)
    )

    print("\nDecision audit:")
    print(
        audit_df[
            [
                "audit_check",
                "status",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()