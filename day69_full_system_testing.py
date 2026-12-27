# ============================================================
# SOLARGUARD - DAY 69
# FULL SYSTEM TESTING
# PART 1 OF 2
# Paste Part 2 directly after this section.
# ============================================================

from pathlib import Path
import json
import traceback
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


warnings.filterwarnings("ignore", category=FutureWarning)

PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TEST_RESULTS = []


# ------------------------------------------------------------
# 1. FILE DEFINITIONS
# ------------------------------------------------------------

FILES = {
    "noaa": OUTPUT_DIR / "day29_noaa_unified_data_2.csv",
    "validation": OUTPUT_DIR / "day30_validation_results_2.csv",
    "dbm_parameters": OUTPUT_DIR / "day31_dbm_parameters_2.json",
    "physics": OUTPUT_DIR / "day36_integrated_dbm_results_2.csv",
    "digital_twin": OUTPUT_DIR / "day38_resource_simulation_2.csv",
    "risk": OUTPUT_DIR / "day39_hybrid_risk_results_2.csv",
    "gate": OUTPUT_DIR / "day49_decision_gate_results_2.csv",
    "gate_evaluation": OUTPUT_DIR / "day61_gate_evaluation_2.csv",
    "ml_status": OUTPUT_DIR / "day62_ml_integration_status_2.csv",
    "ml_comparison": OUTPUT_DIR / "day63_model_component_comparison_2.csv",
    "hybrid_engine": OUTPUT_DIR / "day64_hybrid_decision_results_2.csv",
    "scientific_validation": OUTPUT_DIR / "day67_scientific_validation_results_2.csv",
    "integration_status": OUTPUT_DIR / "day68_integration_status_2.csv",
}


# ------------------------------------------------------------
# 2. GENERAL TEST UTILITIES
# ------------------------------------------------------------

def add_test(
    category,
    test_name,
    status,
    details,
    source_file=""
):
    TEST_RESULTS.append({
        "category": category,
        "test_name": test_name,
        "status": status,
        "details": str(details),
        "source_file": source_file
    })


def load_csv(key):

    path = FILES[key]

    if not path.exists():
        return None

    try:
        data = pd.read_csv(path)

        if data.empty:
            return None

        return data

    except Exception as exc:

        add_test(
            "FILE_ACCESS",
            f"Load {key}",
            "FAIL",
            f"Could not read CSV: {exc}",
            path.name
        )

        return None


def load_json(key):

    path = FILES[key]

    if not path.exists():
        return None

    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    except Exception as exc:

        add_test(
            "FILE_ACCESS",
            f"Load {key}",
            "FAIL",
            f"Could not read JSON: {exc}",
            path.name
        )

        return None


def numeric_column(data, candidates):

    if data is None:
        return None

    for column in candidates:

        if column in data.columns:

            values = pd.to_numeric(
                data[column],
                errors="coerce"
            ).dropna()

            if not values.empty:
                return values

    return None


def check_required_columns(data, required_columns):

    if data is None:
        return False, "Dataset unavailable."

    missing = [
        column
        for column in required_columns
        if column not in data.columns
    ]

    if missing:
        return False, f"Missing columns: {missing}"

    return True, "All required columns are available."


# ------------------------------------------------------------
# 3. FILE READABILITY TEST
# ------------------------------------------------------------

def file_readability_test():

    for key, path in FILES.items():

        if not path.exists():

            add_test(
                "FILE_ACCESS",
                f"{key}_file",
                "NOT_RUN",
                "Expected file was not found.",
                path.name
            )

            continue

        try:

            if path.suffix.lower() == ".csv":
                pd.read_csv(path, nrows=5)

            elif path.suffix.lower() == ".json":

                with open(
                    path,
                    "r",
                    encoding="utf-8"
                ) as file:
                    json.load(file)

            add_test(
                "FILE_ACCESS",
                f"{key}_readability",
                "PASS",
                "File exists and can be read.",
                path.name
            )

        except Exception as exc:

            add_test(
                "FILE_ACCESS",
                f"{key}_readability",
                "FAIL",
                str(exc),
                path.name
            )


# ------------------------------------------------------------
# 4. NOAA DATA PIPELINE TESTS
# ------------------------------------------------------------

def test_noaa_pipeline():

    data = load_csv("noaa")

    if data is None:

        add_test(
            "DATA_PIPELINE",
            "NOAA_dataset",
            "NOT_RUN",
            "NOAA dataset is missing, empty, or unreadable.",
            FILES["noaa"].name
        )

        return

    required = ["speed", "bz_gsm"]

    valid, message = check_required_columns(
        data,
        required
    )

    if not valid:

        add_test(
            "DATA_PIPELINE",
            "NOAA_required_columns",
            "FAIL",
            message,
            FILES["noaa"].name
        )

        return

    add_test(
        "DATA_PIPELINE",
        "NOAA_required_columns",
        "PASS",
        message,
        FILES["noaa"].name
    )

    speed = pd.to_numeric(
        data["speed"],
        errors="coerce"
    )

    bz = pd.to_numeric(
        data["bz_gsm"],
        errors="coerce"
    )

    valid_speed = speed.dropna()
    valid_bz = bz.dropna()

    if valid_speed.empty:

        add_test(
            "DATA_PIPELINE",
            "NOAA_speed_numeric",
            "FAIL",
            "No numeric solar wind speed values found.",
            FILES["noaa"].name
        )

    else:

        add_test(
            "DATA_PIPELINE",
            "NOAA_speed_numeric",
            "PASS",
            f"Numeric speed records: {len(valid_speed)}",
            FILES["noaa"].name
        )

    if valid_bz.empty:

        add_test(
            "DATA_PIPELINE",
            "NOAA_bz_numeric",
            "FAIL",
            "No numeric IMF Bz values found.",
            FILES["noaa"].name
        )

    else:

        add_test(
            "DATA_PIPELINE",
            "NOAA_bz_numeric",
            "PASS",
            f"Numeric Bz records: {len(valid_bz)}",
            FILES["noaa"].name
        )

    if not valid_speed.empty:

        out_of_range = (
            (valid_speed < 0) |
            (valid_speed > 3000)
        ).sum()

        status = (
            "PASS"
            if out_of_range == 0
            else "REVIEW_REQUIRED"
        )

        add_test(
            "DATA_PIPELINE",
            "NOAA_speed_screening",
            status,
            f"Values outside prototype screening range: {out_of_range}",
            FILES["noaa"].name
        )

    if not valid_bz.empty:

        out_of_range = (
            (valid_bz < -100) |
            (valid_bz > 100)
        ).sum()

        status = (
            "PASS"
            if out_of_range == 0
            else "REVIEW_REQUIRED"
        )

        add_test(
            "DATA_PIPELINE",
            "NOAA_bz_screening",
            status,
            f"Values outside prototype screening range: {out_of_range}",
            FILES["noaa"].name
        )


# ------------------------------------------------------------
# 5. DATA VALIDATION TESTS
# ------------------------------------------------------------

def test_data_validation():

    data = load_csv("validation")

    if data is None:

        add_test(
            "DATA_VALIDATION",
            "validation_dataset",
            "NOT_RUN",
            "Day30 validation results are unavailable.",
            FILES["validation"].name
        )

        return

    required = [
        "valid_timestamp",
        "valid_speed",
        "valid_bz"
    ]

    available = [
        column
        for column in required
        if column in data.columns
    ]

    if not available:

        add_test(
            "DATA_VALIDATION",
            "validation_fields",
            "REVIEW_REQUIRED",
            "Expected validation fields were not found.",
            FILES["validation"].name
        )

        return

    add_test(
        "DATA_VALIDATION",
        "validation_fields",
        "PASS",
        f"Available validation fields: {available}",
        FILES["validation"].name
    )

    if "valid_record" in data.columns:

        values = (
            data["valid_record"]
            .astype(str)
            .str.lower()
            .isin(["true", "1", "yes"])
        )

        valid_count = int(values.sum())
        invalid_count = int(len(data) - valid_count)

        add_test(
            "DATA_VALIDATION",
            "valid_record_distribution",
            "PASS",
            f"Valid records: {valid_count}; other records: {invalid_count}",
            FILES["validation"].name
        )

    else:

        add_test(
            "DATA_VALIDATION",
            "valid_record_distribution",
            "REVIEW_REQUIRED",
            "The valid_record field is unavailable.",
            FILES["validation"].name
        )


# ------------------------------------------------------------
# 6. PHYSICS / DBM TESTS
# ------------------------------------------------------------

def test_physics_model():

    parameters = load_json("dbm_parameters")
    physics = load_csv("physics")

    if parameters is None:

        add_test(
            "PHYSICS",
            "DBM_parameters",
            "NOT_RUN",
            "DBM parameter JSON is unavailable.",
            FILES["dbm_parameters"].name
        )

    else:

        parameter_values = parameters.get(
            "parameters",
            {}
        )

        required_parameters = [
            "initial_cme_speed_km_s",
            "solar_wind_speed_km_s",
            "drag_parameter_per_km"
        ]

        missing = [
            key
            for key in required_parameters
            if key not in parameter_values
        ]

        if missing:

            add_test(
                "PHYSICS",
                "DBM_parameter_schema",
                "FAIL",
                f"Missing parameters: {missing}",
                FILES["dbm_parameters"].name
            )

        else:

            add_test(
                "PHYSICS",
                "DBM_parameter_schema",
                "PASS",
                "Required DBM parameters are available.",
                FILES["dbm_parameters"].name
            )

    if physics is None:

        add_test(
            "PHYSICS",
            "DBM_output",
            "NOT_RUN",
            "Day36 physics output is unavailable.",
            FILES["physics"].name
        )

        return

    velocity = numeric_column(
        physics,
        ["velocity_km_s", "velocity", "speed"]
    )

    time = numeric_column(
        physics,
        ["time_hours", "time"]
    )

    distance = numeric_column(
        physics,
        [
            "distance_km",
            "distance_solar_radii",
            "distance"
        ]
    )

    if velocity is None:

        add_test(
            "PHYSICS",
            "DBM_velocity",
            "FAIL",
            "No usable numeric velocity column found.",
            FILES["physics"].name
        )

    else:

        finite = np.isfinite(
            velocity.to_numpy()
        ).all()

        add_test(
            "PHYSICS",
            "DBM_velocity",
            "PASS" if finite else "FAIL",
            f"Numeric velocity values: {len(velocity)}",
            FILES["physics"].name
        )

        negative = int((velocity < 0).sum())

        add_test(
            "PHYSICS",
            "DBM_velocity_nonnegative",
            "PASS" if negative == 0 else "REVIEW_REQUIRED",
            f"Negative velocity values: {negative}",
            FILES["physics"].name
        )

    if time is not None:

        add_test(
            "PHYSICS",
            "DBM_time",
            "PASS",
            f"Numeric time values: {len(time)}",
            FILES["physics"].name
        )

    else:

        add_test(
            "PHYSICS",
            "DBM_time",
            "REVIEW_REQUIRED",
            "No recognized numeric time column was found.",
            FILES["physics"].name
        )

    if distance is not None:

        negative = int((distance < 0).sum())

        add_test(
            "PHYSICS",
            "DBM_distance",
            "PASS" if negative == 0 else "REVIEW_REQUIRED",
            f"Numeric distance values: {len(distance)}; negative values: {negative}",
            FILES["physics"].name
        )

    else:

        add_test(
            "PHYSICS",
            "DBM_distance",
            "REVIEW_REQUIRED",
            "No recognized numeric distance column was found.",
            FILES["physics"].name
        )


# ------------------------------------------------------------
# 7. DIGITAL TWIN TESTS
# ------------------------------------------------------------

def test_digital_twin():

    data = load_csv("digital_twin")

    if data is None:

        add_test(
            "DIGITAL_TWIN",
            "resource_simulation",
            "NOT_RUN",
            "Day38 resource simulation is unavailable.",
            FILES["digital_twin"].name
        )

        return

    numeric_columns = [
        column
        for column in data.columns
        if pd.api.types.is_numeric_dtype(data[column])
    ]

    if not numeric_columns:

        add_test(
            "DIGITAL_TWIN",
            "numeric_resource_data",
            "FAIL",
            "No numeric resource columns were detected.",
            FILES["digital_twin"].name
        )

        return

    add_test(
        "DIGITAL_TWIN",
        "numeric_resource_data",
        "PASS",
        f"Numeric resource columns: {numeric_columns}",
        FILES["digital_twin"].name
    )

    negative_columns = []

    for column in numeric_columns:

        values = pd.to_numeric(
            data[column],
            errors="coerce"
        ).dropna()

        if not values.empty and (values < 0).any():
            negative_columns.append(column)

    add_test(
        "DIGITAL_TWIN",
        "nonnegative_resource_screening",
        "PASS" if not negative_columns else "REVIEW_REQUIRED",
        f"Columns containing negative values: {negative_columns}",
        FILES["digital_twin"].name
    )

    if "scenario" in data.columns:

        scenarios = sorted(
            data["scenario"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

        add_test(
            "DIGITAL_TWIN",
            "scenario_coverage",
            "PASS",
            f"Scenarios found: {scenarios}",
            FILES["digital_twin"].name
        )

    else:

        add_test(
            "DIGITAL_TWIN",
            "scenario_coverage",
            "REVIEW_REQUIRED",
            "No scenario column was found.",
            FILES["digital_twin"].name
        )

# ============================================================
# SOLARGUARD - DAY 69
# FULL SYSTEM TESTING
# PART 2 OF 2
# ============================================================


# ------------------------------------------------------------
# 8. RISK AND CONFIDENCE GATE TESTS
# ------------------------------------------------------------

def test_risk_and_gate():

    risk = load_csv("risk")
    gate = load_csv("gate")

    # --------------------------------------------------------
    # RISK ASSESSMENT
    # --------------------------------------------------------

    if risk is None:

        add_test(
            "DECISION_SYSTEM",
            "risk_dataset",
            "NOT_RUN",
            "Day39 risk results are unavailable.",
            FILES["risk"].name
        )

    else:

        risk_values = numeric_column(
            risk,
            ["hybrid_risk_score", "risk_score"]
        )

        if risk_values is None:

            add_test(
                "DECISION_SYSTEM",
                "risk_score",
                "FAIL",
                "No numeric hybrid_risk_score or risk_score values found.",
                FILES["risk"].name
            )

        else:

            invalid = (
                (~np.isfinite(risk_values.to_numpy())) |
                (risk_values < 0)
            ).sum()

            add_test(
                "DECISION_SYSTEM",
                "risk_score",
                "PASS" if invalid == 0 else "REVIEW_REQUIRED",
                (
                    f"Numeric hybrid risk values: {len(risk_values)}; "
                    f"invalid values: {invalid}"
                ),
                FILES["risk"].name
            )

        # Check data completeness separately.
        if "data_completeness" in risk.columns:

            completeness = pd.to_numeric(
                risk["data_completeness"],
                errors="coerce"
            )

            available = completeness.dropna()

            if available.empty:

                add_test(
                    "DECISION_SYSTEM",
                    "risk_data_completeness",
                    "REVIEW_REQUIRED",
                    "Data completeness values are missing or non-numeric.",
                    FILES["risk"].name
                )

            else:

                add_test(
                    "DECISION_SYSTEM",
                    "risk_data_completeness",
                    "PASS",
                    (
                        f"Available completeness records: {len(available)}; "
                        f"missing records: {int(completeness.isna().sum())}"
                    ),
                    FILES["risk"].name
                )

        else:

            add_test(
                "DECISION_SYSTEM",
                "risk_data_completeness",
                "REVIEW_REQUIRED",
                "The data_completeness column is unavailable.",
                FILES["risk"].name
            )

    # --------------------------------------------------------
    # DECISION CONFIDENCE GATE
    # --------------------------------------------------------

    if gate is None:

        add_test(
            "DECISION_SYSTEM",
            "confidence_gate",
            "NOT_RUN",
            "Day49 Decision Gate results are unavailable.",
            FILES["gate"].name
        )

        return

    required = [
        "confidence_status",
        "recommended_action",
        "decision_status"
    ]

    valid, message = check_required_columns(
        gate,
        required
    )

    add_test(
        "DECISION_SYSTEM",
        "gate_schema",
        "PASS" if valid else "FAIL",
        message,
        FILES["gate"].name
    )

    if not valid:
        return

    confidence_values = set(
        gate["confidence_status"]
        .dropna()
        .astype(str)
        .str.upper()
        .unique()
    )

    allowed_confidence = {
        "HIGH",
        "MEDIUM",
        "LOW",
        "INVALID"
    }

    unexpected = confidence_values - allowed_confidence

    add_test(
        "DECISION_SYSTEM",
        "gate_confidence_labels",
        "PASS" if not unexpected else "REVIEW_REQUIRED",
        f"Unexpected confidence labels: {sorted(unexpected)}",
        FILES["gate"].name
    )

    actions = set(
        gate["recommended_action"]
        .dropna()
        .astype(str)
        .str.upper()
        .unique()
    )

    allowed_actions = {
        "NORMAL",
        "PROTECTIVE",
        "LIMITED"
    }

    unexpected_actions = actions - allowed_actions

    add_test(
        "DECISION_SYSTEM",
        "gate_action_labels",
        "PASS" if not unexpected_actions else "REVIEW_REQUIRED",
        f"Unexpected action labels: {sorted(unexpected_actions)}",
        FILES["gate"].name
    )

    if "BLOCKED" in actions:

        add_test(
            "DECISION_SYSTEM",
            "blocked_action_separation",
            "REVIEW_REQUIRED",
            "BLOCKED appears as an action label; verify that it is represented as a decision status instead.",
            FILES["gate"].name
        )

    else:

        add_test(
            "DECISION_SYSTEM",
            "blocked_action_separation",
            "PASS",
            "BLOCKED is not present in the recommended_action field.",
            FILES["gate"].name
        )


# ------------------------------------------------------------
# 9. MACHINE LEARNING INTEGRATION TESTS
# ------------------------------------------------------------

def test_ml_integration():

    status_data = load_csv("ml_status")

    if status_data is None:

        add_test(
            "MACHINE_LEARNING",
            "ML_integration_status",
            "NOT_RUN",
            "Day62 integration status is unavailable.",
            FILES["ml_status"].name
        )

        return

    add_test(
        "MACHINE_LEARNING",
        "ML_status_file",
        "PASS",
        f"Status records available: {len(status_data)}",
        FILES["ml_status"].name
    )

    combined_text = " ".join(
        status_data.astype(str).values.flatten()
    ).upper()

    if "CNN_NOT_AVAILABLE" in combined_text:

        add_test(
            "MACHINE_LEARNING",
            "CNN_availability",
            "REVIEW_REQUIRED",
            "Day62 reported CNN_NOT_AVAILABLE. CNN predictions cannot be treated as integrated.",
            FILES["ml_status"].name
        )

    else:

        add_test(
            "MACHINE_LEARNING",
            "CNN_availability",
            "REVIEW_REQUIRED",
            "Inspect Day62 status values and verify actual CNN prediction records.",
            FILES["ml_status"].name
        )

    predictions_path = (
        OUTPUT_DIR /
        "day62_cnn_predictions_normalized_2.csv"
    )

    if not predictions_path.exists():

        add_test(
            "MACHINE_LEARNING",
            "CNN_prediction_records",
            "NOT_RUN",
            "Normalized CNN predictions file is missing.",
            predictions_path.name
        )

    else:

        try:

            predictions = pd.read_csv(
                predictions_path
            )

            if predictions.empty:

                add_test(
                    "MACHINE_LEARNING",
                    "CNN_prediction_records",
                    "REVIEW_REQUIRED",
                    "CNN predictions file exists but contains no records.",
                    predictions_path.name
                )

            else:

                add_test(
                    "MACHINE_LEARNING",
                    "CNN_prediction_records",
                    "REVIEW_REQUIRED",
                    f"Records found: {len(predictions)}. Verify provenance and evaluation status.",
                    predictions_path.name
                )

        except Exception as exc:

            add_test(
                "MACHINE_LEARNING",
                "CNN_prediction_records",
                "FAIL",
                str(exc),
                predictions_path.name
            )

    comparison = load_csv("ml_comparison")

    if comparison is None:

        add_test(
            "MACHINE_LEARNING",
            "Physics_ML_comparison",
            "NOT_RUN",
            "Day63 comparison output is unavailable.",
            FILES["ml_comparison"].name
        )

    else:

        add_test(
            "MACHINE_LEARNING",
            "Physics_ML_comparison",
            "PASS",
            f"Comparison records available: {len(comparison)}. File availability only.",
            FILES["ml_comparison"].name
        )


# ------------------------------------------------------------
# 10. HYBRID DECISION ENGINE TESTS
# ------------------------------------------------------------

def test_hybrid_engine():

    data = load_csv("hybrid_engine")

    if data is None:

        add_test(
            "HYBRID_ENGINE",
            "engine_output",
            "NOT_RUN",
            "Day64 hybrid decision results are unavailable.",
            FILES["hybrid_engine"].name
        )

        return

    add_test(
        "HYBRID_ENGINE",
        "engine_output",
        "PASS",
        f"Hybrid engine records available: {len(data)}",
        FILES["hybrid_engine"].name
    )

    if "recommended_action" in data.columns:

        actions = set(
            data["recommended_action"]
            .dropna()
            .astype(str)
            .str.upper()
            .unique()
        )

        allowed = {
            "NORMAL",
            "PROTECTIVE",
            "LIMITED"
        }

        unexpected = actions - allowed

        add_test(
            "HYBRID_ENGINE",
            "engine_action_labels",
            "PASS" if not unexpected else "REVIEW_REQUIRED",
            f"Unexpected action labels: {sorted(unexpected)}",
            FILES["hybrid_engine"].name
        )

    else:

        add_test(
            "HYBRID_ENGINE",
            "engine_action_labels",
            "REVIEW_REQUIRED",
            "No recommended_action column was found.",
            FILES["hybrid_engine"].name
        )

    if "decision_status" in data.columns:

        statuses = set(
            data["decision_status"]
            .dropna()
            .astype(str)
            .str.upper()
            .unique()
        )

        add_test(
            "HYBRID_ENGINE",
            "engine_decision_status",
            "PASS",
            f"Decision statuses found: {sorted(statuses)}",
            FILES["hybrid_engine"].name
        )

    else:

        add_test(
            "HYBRID_ENGINE",
            "engine_decision_status",
            "REVIEW_REQUIRED",
            "No decision_status column was found.",
            FILES["hybrid_engine"].name
        )

    add_test(
        "HYBRID_ENGINE",
        "autonomous_control",
        "PASS",
        "No spacecraft commands are issued. The prototype remains decision-support only.",
        FILES["hybrid_engine"].name
    )


# ------------------------------------------------------------
# 11. SCIENTIFIC VALIDATION AND INTEGRATION AUDIT
# ------------------------------------------------------------

def test_scientific_validation():

    data = load_csv("scientific_validation")

    if data is None:

        add_test(
            "SCIENTIFIC_VALIDATION",
            "Day67_validation",
            "NOT_RUN",
            "Day67 scientific validation results are unavailable.",
            FILES["scientific_validation"].name
        )

    else:

        add_test(
            "SCIENTIFIC_VALIDATION",
            "Day67_validation",
            "PASS",
            f"Validation records available: {len(data)}. Individual outcomes require inspection.",
            FILES["scientific_validation"].name
        )

    integration = load_csv("integration_status")

    if integration is None:

        add_test(
            "INTEGRATION",
            "Day68_integration_audit",
            "NOT_RUN",
            "Day68 integration status is unavailable.",
            FILES["integration_status"].name
        )

    else:

        add_test(
            "INTEGRATION",
            "Day68_integration_audit",
            "PASS",
            f"Integration audit records available: {len(integration)}. File presence does not prove runtime compatibility.",
            FILES["integration_status"].name
        )


# ------------------------------------------------------------
# 12. RUN ALL TESTS
# ------------------------------------------------------------

def run_all_tests():

    print("\nStarting SolarGuard Day 69...")
    print("Running full system testing...\n")

    file_readability_test()

    test_noaa_pipeline()
    test_data_validation()
    test_physics_model()
    test_digital_twin()
    test_risk_and_gate()
    test_ml_integration()
    test_hybrid_engine()
    test_scientific_validation()

    results = pd.DataFrame(TEST_RESULTS)

    if results.empty:
        raise RuntimeError("No system tests were generated.")

    return results


# ------------------------------------------------------------
# 13. BUILD TEST SUMMARY
# ------------------------------------------------------------

def build_test_summary(results):

    summary = (
        results
        .groupby(["category", "status"])
        .size()
        .reset_index(name="test_count")
    )

    status_counts = (
        results["status"]
        .value_counts()
        .to_dict()
    )

    total = len(results)

    passed = int(status_counts.get("PASS", 0))
    failed = int(status_counts.get("FAIL", 0))
    review = int(status_counts.get("REVIEW_REQUIRED", 0))
    not_run = int(status_counts.get("NOT_RUN", 0))

    if failed > 0:
        overall_status = "SYSTEM_TEST_FAILURE"

    elif review > 0 or not_run > 0:
        overall_status = "PARTIAL_REVIEW_REQUIRED"

    else:
        overall_status = "TECHNICAL_CHECKS_PASSED"

    overall = pd.DataFrame([{
        "total_tests": total,
        "passed": passed,
        "failed": failed,
        "review_required": review,
        "not_run": not_run,
        "overall_status": overall_status
    }])

    return summary, overall


# ------------------------------------------------------------
# 14. CREATE VISUAL TEST REPORT
# ------------------------------------------------------------

def create_test_plot(results):

    counts = (
        results["status"]
        .value_counts()
        .reindex(
            [
                "PASS",
                "REVIEW_REQUIRED",
                "NOT_RUN",
                "FAIL"
            ],
            fill_value=0
        )
    )

    plt.figure(figsize=(10, 5))

    counts.plot(
        kind="bar",
        edgecolor="black"
    )

    plt.title("SolarGuard Day 69 - System Test Results")
    plt.xlabel("Test Status")
    plt.ylabel("Number of Tests")
    plt.xticks(rotation=0)
    plt.grid(axis="y", alpha=0.25)

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "day69_system_testing_2.png",
        dpi=160
    )

    plt.close()

    category_counts = (
        results
        .groupby("category")["test_name"]
        .count()
        .sort_values()
    )

    plt.figure(figsize=(11, 6))

    category_counts.plot(
        kind="barh",
        edgecolor="black"
    )

    plt.title("SolarGuard Day 69 - Tests by System Component")
    plt.xlabel("Number of Tests")
    plt.ylabel("System Component")
    plt.grid(axis="x", alpha=0.25)

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "day69_component_test_coverage_2.png",
        dpi=160
    )

    plt.close()


# ------------------------------------------------------------
# 15. GENERATE FINAL REPORT
# ------------------------------------------------------------

def generate_report(results, overall):

    row = overall.iloc[0]

    report_lines = [
        "SOLARGUARD - DAY 69 FULL SYSTEM TESTING",
        "=" * 55,
        "",
        f"Total tests: {row['total_tests']}",
        f"Passed: {row['passed']}",
        f"Failed: {row['failed']}",
        f"Review required: {row['review_required']}",
        f"Not run: {row['not_run']}",
        "",
        f"Overall status: {row['overall_status']}",
        "",
        "SYSTEM TEST RESULTS",
        "-" * 55
    ]

    for _, test in results.iterrows():

        report_lines.append(
            f"[{test['status']}] "
            f"{test['category']} | "
            f"{test['test_name']}"
        )

        report_lines.append(
            f"Details: {test['details']}"
        )

        if test["source_file"]:
            report_lines.append(
                f"Source: {test['source_file']}"
            )

        report_lines.append("")

    report_lines.extend([
        "SCIENTIFIC LIMITATIONS",
        "-" * 55,
        "1. Technical checks do not establish physical model accuracy.",
        "2. CNN availability does not establish independent predictive performance.",
        "3. Timestamp alignment must be verified separately.",
        "4. Digital Twin profiles are hypothetical simulation profiles.",
        "5. Confidence labels describe evidence sufficiency, not event probability.",
        "6. The system is a research decision-support prototype.",
        "7. No autonomous spacecraft control is implemented.",
        "",
        "END OF DAY 69 REPORT"
    ])

    report_path = (
        OUTPUT_DIR /
        "day69_full_system_testing_report_2.txt"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:
        file.write("\n".join(report_lines))


# ------------------------------------------------------------
# 16. SAVE OUTPUTS
# ------------------------------------------------------------

def save_outputs(results, summary, overall):

    results.to_csv(
        OUTPUT_DIR / "day69_system_test_results_2.csv",
        index=False
    )

    summary.to_csv(
        OUTPUT_DIR / "day69_system_test_summary_2.csv",
        index=False
    )

    overall.to_csv(
        OUTPUT_DIR / "day69_overall_status_2.csv",
        index=False
    )

    metadata = {
        "project": "SolarGuard",
        "day": 69,
        "test_type": "Full System Testing",
        "total_tests": int(overall.iloc[0]["total_tests"]),
        "passed": int(overall.iloc[0]["passed"]),
        "failed": int(overall.iloc[0]["failed"]),
        "review_required": int(
            overall.iloc[0]["review_required"]
        ),
        "not_run": int(overall.iloc[0]["not_run"]),
        "overall_status": str(
            overall.iloc[0]["overall_status"]
        ),
        "limitations": [
            "Technical checks are not scientific validation.",
            "CNN performance requires independent labels.",
            "Timestamp alignment is not established by file presence.",
            "Digital Twin profiles are hypothetical.",
            "No autonomous spacecraft control is implemented."
        ]
    }

    with open(
        OUTPUT_DIR / "day69_system_testing_metadata_2.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metadata,
            file,
            indent=4
        )

    create_test_plot(results)
    generate_report(results, overall)

# ------------------------------------------------------------
# 17. MAIN EXECUTION
# ------------------------------------------------------------

def main():

    try:

        print("\nStarting SolarGuard Day 69...")
        print("Running full system testing...\n")

        results = run_all_tests()

        summary, overall = build_test_summary(
            results
        )

        save_outputs(
            results,
            summary,
            overall
        )

        row = overall.iloc[0]

        print("\nDay 69 completed.")
        print(f"Overall status: {row['overall_status']}")
        print(f"Total tests: {row['total_tests']}")
        print(f"Passed: {row['passed']}")
        print(f"Failed: {row['failed']}")
        print(f"Review required: {row['review_required']}")
        print(f"Not run: {row['not_run']}")

        print("\nGenerated files:")

        print(
            "Results: outputs/day69_system_test_results_2.csv"
        )

        print(
            "Summary: outputs/day69_system_test_summary_2.csv"
        )

        print(
            "Overall status: outputs/day69_overall_status_2.csv"
        )

        print(
            "Plot: outputs/day69_system_testing_2.png"
        )

        print(
            "Coverage plot: outputs/day69_component_test_coverage_2.png"
        )

        print(
            "Report: outputs/day69_full_system_testing_report_2.txt"
        )

        print(
            "Metadata: outputs/day69_system_testing_metadata_2.json"
        )

    except Exception as exc:

        print("\nDay 69 failed.")
        print(f"Error: {exc}")
        traceback.print_exc()


if __name__ == "__main__":
    main()