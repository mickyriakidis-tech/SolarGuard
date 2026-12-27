from pathlib import Path
from datetime import datetime, timezone
import json
import math

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILES = {
    "noaa": OUTPUT_DIR / "day29_noaa_unified_data_2.csv",
    "data_quality": OUTPUT_DIR / "day30_validation_results_2.csv",
    "dbm_parameters": OUTPUT_DIR / "day31_dbm_parameters_2.json",
    "physics": OUTPUT_DIR / "day36_integrated_dbm_results_2.csv",
    "resources": OUTPUT_DIR / "day38_resource_simulation_2.csv",
    "risk": OUTPUT_DIR / "day39_hybrid_risk_results_2.csv",
    "gate": OUTPUT_DIR / "day49_decision_gate_results_2.csv",
    "cnn_status": OUTPUT_DIR / "day62_ml_integration_status_2.csv",
    "decision_engine": OUTPUT_DIR / "day64_hybrid_decision_results_2.csv",
}

OUTPUT_FILES = {
    "results": OUTPUT_DIR / "day67_scientific_validation_results_2.csv",
    "physics": OUTPUT_DIR / "day67_physics_validation_2.csv",
    "data_quality": OUTPUT_DIR / "day67_data_quality_validation_2.csv",
    "gate": OUTPUT_DIR / "day67_gate_validation_2.csv",
    "summary": OUTPUT_DIR / "day67_validation_summary_2.csv",
    "plot": OUTPUT_DIR / "day67_scientific_validation_2.png",
    "metadata": OUTPUT_DIR / "day67_scientific_validation_metadata_2.json",
    "report": OUTPUT_DIR / "day67_scientific_validation_report_2.txt",
}


def load_csv(path, name):
    if not path.exists():
        print(f"{name}: file not found.")
        return pd.DataFrame()

    try:
        data = pd.read_csv(path)
        print(f"{name}: loaded {len(data)} records.")
        return data
    except Exception as exc:
        print(f"{name}: read error: {exc}")
        return pd.DataFrame()


def load_json(path, name):
    if not path.exists():
        print(f"{name}: file not found.")
        return {}

    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except Exception as exc:
        print(f"{name}: read error: {exc}")
        return {}


def load_inputs():
    return {
        "noaa": load_csv(INPUT_FILES["noaa"], "NOAA"),
        "data_quality": load_csv(
            INPUT_FILES["data_quality"], "DATA QUALITY"
        ),
        "dbm_parameters": load_json(
            INPUT_FILES["dbm_parameters"], "DBM PARAMETERS"
        ),
        "physics": load_csv(INPUT_FILES["physics"], "PHYSICS"),
        "resources": load_csv(INPUT_FILES["resources"], "RESOURCES"),
        "risk": load_csv(INPUT_FILES["risk"], "RISK"),
        "gate": load_csv(INPUT_FILES["gate"], "GATE"),
        "cnn_status": load_csv(
            INPUT_FILES["cnn_status"], "CNN STATUS"
        ),
        "decision_engine": load_csv(
            INPUT_FILES["decision_engine"], "DECISION ENGINE"
        ),
    }


def numeric_column(data, candidates):
    for column in candidates:
        if column in data.columns:
            return pd.to_numeric(data[column], errors="coerce"), column

    return pd.Series(dtype=float), None


def add_check(rows, category, check_name, passed, details, severity="MEDIUM"):
    rows.append({
        "category": category,
        "check_name": check_name,
        "status": "PASS" if passed else "REVIEW_REQUIRED",
        "severity": severity,
        "details": str(details),
    })


def validate_noaa(data):
    rows = []

    if data.empty:
        add_check(
            rows, "NOAA", "INPUT_AVAILABLE",
            False, "NOAA dataset is missing or empty.", "HIGH"
        )
        return rows

    add_check(
        rows, "NOAA", "INPUT_AVAILABLE",
        True, f"{len(data)} records loaded."
    )

    speed, speed_column = numeric_column(
        data, ["speed", "proton_speed", "speed_km_s"]
    )

    bz, bz_column = numeric_column(
        data, ["bz_gsm", "bz", "imf_bz"]
    )

    add_check(
        rows, "NOAA", "SOLAR_WIND_COLUMN",
        speed_column is not None,
        f"Detected column: {speed_column}"
    )

    add_check(
        rows, "NOAA", "IMF_BZ_COLUMN",
        bz_column is not None,
        f"Detected column: {bz_column}"
    )

    if speed_column is not None:
        valid_speed = speed.dropna().between(0, 3000)

        add_check(
            rows, "NOAA", "SOLAR_WIND_NUMERIC_RANGE",
            bool(valid_speed.all() and speed.notna().any()),
            f"Valid values: {int(valid_speed.sum())}/{int(speed.notna().sum())}. "
            "Range 0-3000 km/s is a prototype screening range."
        )

    if bz_column is not None:
        valid_bz = bz.dropna().between(-100, 100)

        add_check(
            rows, "NOAA", "IMF_BZ_NUMERIC_RANGE",
            bool(valid_bz.all() and bz.notna().any()),
            f"Valid values: {int(valid_bz.sum())}/{int(bz.notna().sum())}. "
            "Range -100 to 100 nT is a prototype screening range."
        )

    return rows


def validate_physics(data, parameters):
    rows = []
    output_rows = []

    if data.empty:
        add_check(
            rows, "PHYSICS", "DBM_OUTPUT_AVAILABLE",
            False, "DBM output is missing or empty.", "HIGH"
        )
        return rows, pd.DataFrame()

    time_values, time_column = numeric_column(
        data, ["time_hours", "time", "elapsed_hours"]
    )

    velocity, velocity_column = numeric_column(
        data, ["velocity_km_s", "speed_km_s", "velocity"]
    )

    distance_sr, distance_sr_column = numeric_column(
        data, ["distance_solar_radii"]
    )

    distance_km, distance_km_column = numeric_column(
        data, ["distance_km", "distance"]
    )

    add_check(
        rows, "PHYSICS", "TIME_COLUMN",
        time_column is not None,
        f"Detected column: {time_column}"
    )

    add_check(
        rows, "PHYSICS", "VELOCITY_COLUMN",
        velocity_column is not None,
        f"Detected column: {velocity_column}"
    )

    distance_available = (
        distance_sr_column is not None
        or distance_km_column is not None
    )

    add_check(
        rows, "PHYSICS", "DISTANCE_COLUMN",
        distance_available,
        f"Solar radii: {distance_sr_column}; km: {distance_km_column}"
    )

    if velocity_column is not None:
        valid_velocity = velocity.dropna()

        finite_velocity = np.isfinite(valid_velocity).all()
        nonnegative_velocity = bool((valid_velocity >= 0).all())

        add_check(
            rows, "PHYSICS", "VELOCITY_FINITE",
            bool(finite_velocity),
            f"Finite velocity values: {len(valid_velocity)}"
        )

        add_check(
            rows, "PHYSICS", "VELOCITY_NONNEGATIVE",
            nonnegative_velocity,
            "Velocity values should not be negative in this model."
        )

        if len(valid_velocity) > 1:
            velocity_difference = np.diff(valid_velocity.to_numpy())

            add_check(
                rows, "PHYSICS", "VELOCITY_NUMERICAL_STABILITY",
                bool(np.isfinite(velocity_difference).all()),
                "Checks whether consecutive velocity differences are finite."
            )

    if time_column is not None:
        valid_time = time_values.dropna()

        add_check(
            rows, "PHYSICS", "TIME_FINITE",
            bool(
                len(valid_time) > 0
                and np.isfinite(valid_time).all()
            ),
            f"Valid time values: {len(valid_time)}"
        )

        if len(valid_time) > 1:
            monotonic = bool(valid_time.is_monotonic_increasing)

            add_check(
                rows, "PHYSICS", "TIME_ORDER",
                monotonic,
                "Time values should be ordered increasingly."
            )

    if distance_sr_column is not None:
        distance_values = distance_sr.dropna()

        add_check(
            rows, "PHYSICS", "DISTANCE_NONNEGATIVE",
            bool(
                len(distance_values) > 0
                and (distance_values >= 0).all()
            ),
            "Distance in solar radii should be nonnegative."
        )

    elif distance_km_column is not None:
        distance_values = distance_km.dropna()

        add_check(
            rows, "PHYSICS", "DISTANCE_NONNEGATIVE",
            bool(
                len(distance_values) > 0
                and (distance_values >= 0).all()
            ),
            "Distance in kilometres should be nonnegative."
        )

    parameter_values = parameters.get("parameters", {})

    required_parameters = [
        "initial_cme_speed_km_s",
        "solar_wind_speed_km_s",
        "drag_parameter_per_km",
        "initial_distance_solar_radii",
    ]

    missing_parameters = [
        key for key in required_parameters
        if key not in parameter_values
    ]

    add_check(
        rows, "PHYSICS", "DBM_PARAMETER_COMPLETENESS",
        len(missing_parameters) == 0,
        f"Missing parameters: {missing_parameters}"
    )

    if not missing_parameters:
        gamma = parameter_values["drag_parameter_per_km"]

        add_check(
            rows, "PHYSICS", "DRAG_PARAMETER_POSITIVE",
            isinstance(gamma, (int, float)) and gamma > 0,
            f"Drag parameter: {gamma}"
        )

    output_rows.append({
        "record_count": len(data),
        "time_column": time_column,
        "velocity_column": velocity_column,
        "distance_solar_radii_column": distance_sr_column,
        "distance_km_column": distance_km_column,
        "velocity_min_km_s": (
            float(velocity.min()) if velocity.notna().any() else None
        ),
        "velocity_max_km_s": (
            float(velocity.max()) if velocity.notna().any() else None
        ),
    })

    return rows, pd.DataFrame(output_rows)

def validate_resources(data):
    rows = []

    if data.empty:
        add_check(
            rows, "RESOURCES", "RESOURCE_DATA_AVAILABLE",
            False, "Resource simulation file is missing or empty."
        )
        return rows

    add_check(
        rows, "RESOURCES", "RESOURCE_DATA_AVAILABLE",
        True, f"{len(data)} records loaded."
    )

    numeric_candidates = {
        "energy": [
            "battery_energy_wh", "energy_wh",
            "remaining_energy_wh", "battery_wh"
        ],
        "memory": [
            "memory_used_mb", "memory_usage_mb",
            "memory_mb", "memory_used"
        ],
        "radiation": [
            "radiation_index", "radiation_level",
            "radiation_risk"
        ],
    }

    for metric, candidates in numeric_candidates.items():
        values, column = numeric_column(data, candidates)

        if column is None:
            add_check(
                rows, "RESOURCES", f"{metric.upper()}_COLUMN",
                False, f"No recognized {metric} column found."
            )
            continue

        valid = values.dropna()

        add_check(
            rows, "RESOURCES", f"{metric.upper()}_FINITE",
            bool(
                len(valid) > 0
                and np.isfinite(valid).all()
            ),
            f"Detected column: {column}; valid records: {len(valid)}"
        )

        if metric in ["energy", "memory"]:
            nonnegative = bool(
                len(valid) > 0 and (valid >= 0).all()
            )

            add_check(
                rows, "RESOURCES", f"{metric.upper()}_NONNEGATIVE",
                nonnegative,
                "Resource values should not be negative."
            )

    return rows


def validate_risk(data):
    rows = []

    if data.empty:
        add_check(
            rows, "RISK", "RISK_DATA_AVAILABLE",
            False, "Hybrid risk file is missing or empty."
        )
        return rows

    risk_score, column = numeric_column(
        data, ["risk_score", "hybrid_risk_score", "overall_risk"]
    )

    add_check(
        rows, "RISK", "RISK_SCORE_COLUMN",
        column is not None,
        f"Detected column: {column}"
    )

    if column is not None:
        valid = risk_score.dropna()

        add_check(
            rows, "RISK", "RISK_SCORE_FINITE",
            bool(
                len(valid) > 0
                and np.isfinite(valid).all()
            ),
            f"Valid numeric risk values: {len(valid)}"
        )

        add_check(
            rows, "RISK", "RISK_SCORE_NONNEGATIVE",
            bool(
                len(valid) > 0
                and (valid >= 0).all()
            ),
            "Checks nonnegative scores without assuming calibration."
        )

    return rows


def validate_gate(data):
    rows = []
    audit_rows = []

    if data.empty:
        add_check(
            rows, "GATE", "GATE_DATA_AVAILABLE",
            False, "Decision Gate file is missing or empty.", "HIGH"
        )
        return rows, pd.DataFrame()

    required = [
        "confidence_status",
        "recommended_action",
        "decision_status",
    ]

    missing = [
        column for column in required
        if column not in data.columns
    ]

    add_check(
        rows, "GATE", "GATE_REQUIRED_COLUMNS",
        len(missing) == 0,
        f"Missing columns: {missing}",
        "HIGH"
    )

    if "confidence_status" in data.columns:
        confidence = (
            data["confidence_status"]
            .fillna("UNKNOWN")
            .astype(str)
            .str.upper()
        )

        allowed_confidence = {
            "HIGH", "MEDIUM", "LOW", "INVALID"
        }

        invalid_confidence = sorted(
            set(confidence.unique()) - allowed_confidence
        )

        add_check(
            rows, "GATE", "CONFIDENCE_LABELS",
            len(invalid_confidence) == 0,
            f"Unexpected labels: {invalid_confidence}"
        )

        for label, count in confidence.value_counts().items():
            audit_rows.append({
                "audit_type": "CONFIDENCE_DISTRIBUTION",
                "label": label,
                "count": int(count),
            })

    if "recommended_action" in data.columns:
        actions = (
            data["recommended_action"]
            .fillna("UNKNOWN")
            .astype(str)
            .str.upper()
        )

        allowed_actions = {
            "NORMAL", "PROTECTIVE", "LIMITED", "UNKNOWN", "NONE"
        }

        unexpected = sorted(
            set(actions.unique()) - allowed_actions
        )

        add_check(
            rows, "GATE", "ACTION_LABELS",
            len(unexpected) == 0,
            f"Unexpected action labels: {unexpected}"
        )

        add_check(
            rows, "GATE", "BLOCKED_NOT_USED_AS_ACTION",
            "BLOCKED" not in set(actions.unique()),
            "BLOCKED must be represented as a decision status, not an action."
        )

    if "decision_status" in data.columns:
        statuses = (
            data["decision_status"]
            .fillna("UNKNOWN")
            .astype(str)
            .str.upper()
        )

        for label, count in statuses.value_counts().items():
            audit_rows.append({
                "audit_type": "DECISION_STATUS_DISTRIBUTION",
                "label": label,
                "count": int(count),
            })

    return rows, pd.DataFrame(audit_rows)


def validate_integration(cnn_status, engine):
    rows = []

    if cnn_status.empty:
        add_check(
            rows, "AI_INTEGRATION", "CNN_STATUS_AVAILABLE",
            False, "CNN integration status is unavailable."
        )
    else:
        add_check(
            rows, "AI_INTEGRATION", "CNN_STATUS_AVAILABLE",
            True, f"{len(cnn_status)} status records loaded."
        )

    if engine.empty:
        add_check(
            rows, "AI_INTEGRATION", "DECISION_ENGINE_AVAILABLE",
            False, "Day64 decision engine output is unavailable."
        )
    else:
        add_check(
            rows, "AI_INTEGRATION", "DECISION_ENGINE_AVAILABLE",
            True, f"{len(engine)} engine records loaded."
        )

        if "autonomous_control_enabled" in engine.columns:
            control_values = (
                engine["autonomous_control_enabled"]
                .fillna(False)
                .astype(str)
                .str.lower()
            )

            disabled = control_values.isin(
                ["false", "0", "no"]
            ).all()

            add_check(
                rows, "AI_INTEGRATION", "AUTONOMOUS_CONTROL_DISABLED",
                bool(disabled),
                "Prototype must not autonomously control spacecraft."
            )

        if "timestamp_alignment_verified" in engine.columns:
            alignment = (
                engine["timestamp_alignment_verified"]
                .fillna(False)
                .astype(str)
                .str.lower()
            )

            verified = alignment.isin(
                ["true", "1", "yes"]
            ).any()

            add_check(
                rows, "AI_INTEGRATION", "TIMESTAMP_ALIGNMENT_DISCLOSURE",
                True,
                f"Alignment marked verified in at least one row: {verified}. "
                "Independent timestamp validation is still required."
            )

    return rows


def build_summary(results):
    if results.empty:
        return pd.DataFrame([{
            "total_checks": 0,
            "passed": 0,
            "review_required": 0,
            "pass_rate_percent": None,
        }])

    passed = int((results["status"] == "PASS").sum())
    review = int((results["status"] == "REVIEW_REQUIRED").sum())

    return pd.DataFrame([{
        "total_checks": int(len(results)),
        "passed": passed,
        "review_required": review,
        "pass_rate_percent": round(
            100 * passed / len(results), 2
        ),
    }])


def create_plot(results):
    counts = (
        results["status"]
        .value_counts()
        .reindex(["PASS", "REVIEW_REQUIRED"], fill_value=0)
    )

    fig, ax = plt.subplots(figsize=(8, 5))

    ax.bar(
        counts.index,
        counts.values,
        edgecolor="black"
    )

    ax.set_title("SolarGuard Day 67 - Scientific Validation")
    ax.set_ylabel("Number of checks")
    ax.grid(axis="y", alpha=0.25)

    for index, value in enumerate(counts.values):
        ax.text(index, value + 0.05, str(value), ha="center")

    plt.tight_layout()
    plt.savefig(OUTPUT_FILES["plot"], dpi=160)
    plt.close()


def write_report(results, summary, physics_summary):
    summary_record = summary.iloc[0].to_dict()

    lines = [
        "SOLARGUARD DAY 67 - SCIENTIFIC VALIDATION",
        "=" * 60,
        "",
        f"Generated UTC: {datetime.now(timezone.utc).isoformat()}",
        "",
        "VALIDATION SUMMARY",
        "-" * 35,
    ]

    for key, value in summary_record.items():
        lines.append(f"{key}: {value}")

    if not physics_summary.empty:
        lines.extend([
            "",
            "PHYSICS DATA SUMMARY",
            "-" * 35,
        ])

        for key, value in physics_summary.iloc[0].to_dict().items():
            lines.append(f"{key}: {value}")

    lines.extend([
        "",
        "VALIDATION CHECKS",
        "-" * 35,
    ])

    for _, row in results.iterrows():
        lines.append(
            f"{row['status']} | {row['category']} | "
            f"{row['check_name']} | {row['details']}"
        )

    lines.extend([
        "",
        "SCIENTIFIC LIMITATIONS",
        "-" * 35,
        "1. Numerical consistency does not prove physical accuracy.",
        "2. DBM parameters have not been independently calibrated here.",
        "3. NOAA screening ranges are prototype checks, not official limits.",
        "4. Synthetic spacecraft scenarios are not real spacecraft telemetry.",
        "5. Risk scores are not calibrated event probabilities.",
        "6. CNN availability does not prove independent predictive skill.",
        "7. Confidence labels describe evidence sufficiency.",
        "8. Timestamp alignment must be tested separately.",
        "9. Human operator authority remains mandatory.",
        "",
        "END OF REPORT",
    ])

    OUTPUT_FILES["report"].write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


def main():
    print("\nStarting SolarGuard Day 67...")
    inputs = load_inputs()

    all_checks = []

    all_checks.extend(validate_noaa(inputs["noaa"]))

    physics_checks, physics_summary = validate_physics(
        inputs["physics"],
        inputs["dbm_parameters"]
    )
    all_checks.extend(physics_checks)

    all_checks.extend(
        validate_resources(inputs["resources"])
    )

    all_checks.extend(
        validate_risk(inputs["risk"])
    )

    gate_checks, gate_audit = validate_gate(inputs["gate"])
    all_checks.extend(gate_checks)

    all_checks.extend(
        validate_integration(
            inputs["cnn_status"],
            inputs["decision_engine"]
        )
    )

    results = pd.DataFrame(all_checks)

    summary = build_summary(results)

    physics_summary.to_csv(
        OUTPUT_FILES["physics"],
        index=False
    )

    results[
        results["category"].isin(["NOAA", "RESOURCES"])
    ].to_csv(
        OUTPUT_FILES["data_quality"],
        index=False
    )

    gate_audit.to_csv(
        OUTPUT_FILES["gate"],
        index=False
    )

    results.to_csv(
        OUTPUT_FILES["results"],
        index=False
    )

    summary.to_csv(
        OUTPUT_FILES["summary"],
        index=False
    )

    create_plot(results)

    metadata = {
        "day": 67,
        "project": "SolarGuard",
        "module": "Scientific Validation",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "total_checks": int(len(results)),
        "passed": int(
            (results["status"] == "PASS").sum()
        ),
        "review_required": int(
            (results["status"] == "REVIEW_REQUIRED").sum()
        ),
        "input_files": {
            name: str(path)
            for name, path in INPUT_FILES.items()
        },
        "output_files": {
            name: str(path)
            for name, path in OUTPUT_FILES.items()
        },
        "validation_scope": [
            "NOAA data screening",
            "DBM numerical consistency",
            "Resource value screening",
            "Hybrid risk score screening",
            "Decision Gate label consistency",
            "AI integration status",
        ],
        "scientific_accuracy_established": False,
    }

    OUTPUT_FILES["metadata"].write_text(
        json.dumps(metadata, indent=4),
        encoding="utf-8"
    )

    write_report(results, summary, physics_summary)

    print("\nDay 67 completed successfully.")
    print(f"Total checks: {metadata['total_checks']}")
    print(f"Passed: {metadata['passed']}")
    print(f"Review required: {metadata['review_required']}")
    print(f"Summary: {OUTPUT_FILES['summary']}")
    print(f"Report: {OUTPUT_FILES['report']}")
    print(f"Plot: {OUTPUT_FILES['plot']}")


if __name__ == "__main__":
    main()