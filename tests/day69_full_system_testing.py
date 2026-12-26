from pathlib import Path
import ast
import json
import math

import pandas as pd
import streamlit as st


# ============================================================
# SOLARGUARD - DAY 69
# FULL SYSTEM TESTING
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_DIR / "outputs"

TEST_RESULTS_FILE = OUTPUT_DIR / "day69_test_results_2.csv"
TEST_SUMMARY_FILE = OUTPUT_DIR / "day69_test_summary_2.csv"
TEST_REPORT_FILE = OUTPUT_DIR / "day69_system_test_report_2.txt"

# ------------------------------------------------------------
# PROJECT FILE SPECIFICATIONS
# ------------------------------------------------------------

CSV_SPECS = [
    {
        "name": "NOAA Unified Data",
        "file": "day29_noaa_unified_data_2.csv",
        "required": ["time_tag", "speed", "bz_gsm"],
    },
    {
        "name": "Data Validation",
        "file": "day30_validation_results_2.csv",
        "required": ["valid_timestamp", "valid_speed", "valid_bz"],
    },
    {
        "name": "DBM Simulation",
        "file": "day32_dbm_simulation_2.csv",
        "required": ["time_hours", "velocity_km_s"],
    },
    {
        "name": "CME Scenarios",
        "file": "day33_cme_scenarios_2.csv",
        "required": [],
    },
    {
        "name": "Physics Validation",
        "file": "day34_physics_validation_2.csv",
        "required": [],
    },
    {
        "name": "DBM Testing",
        "file": "day35_dbm_testing_summary_2.csv",
        "required": [],
    },
    {
        "name": "Integrated DBM",
        "file": "day36_integrated_dbm_results_2.csv",
        "required": ["time_hours", "velocity_km_s"],
    },
    {
        "name": "Resource Simulation",
        "file": "day38_resource_simulation_2.csv",
        "required": ["scenario", "time_hours"],
    },
    {
        "name": "Hybrid Risk Assessment",
        "file": "day39_hybrid_risk_results_2.csv",
        "required": [],
    },
    {
        "name": "Day 46 Historical Timeline",
        "file": "day46_historical_timeline_2.csv",
        "required": ["time_tag", "speed", "bz_gsm"],
    },
    {
        "name": "Day 68 Integration Results",
        "file": "day68_integration_results_2.csv",
        "required": ["check", "status", "details"],
    },
]

JSON_SPECS = [
    {
        "name": "Digital Twin Profile",
        "file": "day37_spacecraft_profile_2.json",
    },
    {
        "name": "Dashboard Data Contract",
        "file": "day40_dashboard_data_contract_2.json",
    },
]

PYTHON_FILES = [
    "day29_noaa_pipeline.py",
    "day30_data_validation.py",
    "day31_dbm_foundation.py",
    "day32_dbm_simulation.py",
    "day33_cme_scenarios.py",
    "day34_physics_validation.py",
    "day35_dbm_testing.py",
    "day36_physics_integration.py",
    "day37_digital_twin_architecture.py",
    "day38_resource_simulation.py",
    "day39_hybrid_risk_assessment.py",
    "day40_dashboard_architecture.py",
    "day41_dashboard_foundation.py",
]


# ------------------------------------------------------------
# TEST RESULT HELPER
# ------------------------------------------------------------

def make_result(
    category,
    test_name,
    status,
    details,
):
    return {
        "category": category,
        "test_name": test_name,
        "status": status,
        "details": str(details),
    }


# ------------------------------------------------------------
# FILE EXISTENCE TESTS
# ------------------------------------------------------------

def test_file_existence():
    results = []

    for spec in CSV_SPECS:
        path = OUTPUT_DIR / spec["file"]

        status = "PASS" if path.is_file() else "NOT_AVAILABLE"

        results.append(
            make_result(
                "File Availability",
                spec["name"],
                status,
                (
                    f"Found {spec['file']}."
                    if path.is_file()
                    else f"File not found: {spec['file']}"
                ),
            )
        )

    for spec in JSON_SPECS:
        path = OUTPUT_DIR / spec["file"]

        status = "PASS" if path.is_file() else "NOT_AVAILABLE"

        results.append(
            make_result(
                "File Availability",
                spec["name"],
                status,
                (
                    f"Found {spec['file']}."
                    if path.is_file()
                    else f"File not found: {spec['file']}"
                ),
            )
        )

    return results


# ------------------------------------------------------------
# CSV READ AND SCHEMA TESTS
# ------------------------------------------------------------

def test_csv_files():
    results = []

    for spec in CSV_SPECS:
        path = OUTPUT_DIR / spec["file"]

        if not path.exists():
            results.append(
                make_result(
                    "CSV Validation",
                    spec["name"],
                    "NOT_AVAILABLE",
                    "Input file is missing.",
                )
            )
            continue

        try:
            df = pd.read_csv(path)

            if df.empty:
                results.append(
                    make_result(
                        "CSV Validation",
                        spec["name"],
                        "WARNING",
                        "CSV file contains no data rows.",
                    )
                )
                continue

            missing = [
                column
                for column in spec["required"]
                if column not in df.columns
            ]

            if missing:
                results.append(
                    make_result(
                        "CSV Validation",
                        spec["name"],
                        "FAIL",
                        "Missing columns: " + ", ".join(missing),
                    )
                )
            else:
                results.append(
                    make_result(
                        "CSV Validation",
                        spec["name"],
                        "PASS",
                        (
                            f"Loaded {len(df)} rows and "
                            f"{len(df.columns)} columns."
                        ),
                    )
                )

        except Exception as error:
            results.append(
                make_result(
                    "CSV Validation",
                    spec["name"],
                    "FAIL",
                    f"CSV read error: {error}",
                )
            )

    return results


# ------------------------------------------------------------
# JSON READ TESTS
# ------------------------------------------------------------

def test_json_files():
    results = []

    for spec in JSON_SPECS:
        path = OUTPUT_DIR / spec["file"]

        if not path.exists():
            results.append(
                make_result(
                    "JSON Validation",
                    spec["name"],
                    "NOT_AVAILABLE",
                    "JSON file is missing.",
                )
            )
            continue

        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)

            if not isinstance(data, (dict, list)):
                status = "FAIL"
                details = "JSON root must be an object or array."
            elif not data:
                status = "WARNING"
                details = "JSON structure is empty."
            else:
                status = "PASS"
                details = "JSON loaded successfully."

            results.append(
                make_result(
                    "JSON Validation",
                    spec["name"],
                    status,
                    details,
                )
            )

        except Exception as error:
            results.append(
                make_result(
                    "JSON Validation",
                    spec["name"],
                    "FAIL",
                    f"JSON read error: {error}",
                )
            )

    return results


# ------------------------------------------------------------
# NUMERIC DATA VALIDATION
# ------------------------------------------------------------

def test_numeric_column(
    df,
    column,
    minimum=None,
    maximum=None,
):
    if column not in df.columns:
        return False, f"Column {column} is missing."

    values = pd.to_numeric(
        df[column],
        errors="coerce",
    )

    if values.notna().sum() == 0:
        return False, f"Column {column} has no numeric values."

    finite_values = values.dropna()

    if not finite_values.map(
        lambda value: math.isfinite(float(value))
    ).all():
        return False, f"Column {column} contains non-finite values."

    if minimum is not None and (finite_values < minimum).any():
        return False, f"Column {column} contains values below {minimum}."

    if maximum is not None and (finite_values > maximum).any():
        return False, f"Column {column} contains values above {maximum}."

    return True, f"Column {column} passed numeric checks."


def test_noaa_numeric_values():
    path = OUTPUT_DIR / "day29_noaa_unified_data_2.csv"

    if not path.exists():
        return [
            make_result(
                "Numeric Validation",
                "NOAA Numeric Values",
                "NOT_AVAILABLE",
                "NOAA input file is missing.",
            )
        ]

    try:
        df = pd.read_csv(path)

        speed_ok, speed_message = test_numeric_column(
            df,
            "speed",
            minimum=0,
            maximum=3000,
        )

        bz_ok, bz_message = test_numeric_column(
            df,
            "bz_gsm",
            minimum=-100,
            maximum=100,
        )

        return [
            make_result(
                "Numeric Validation",
                "Solar Wind Speed",
                "PASS" if speed_ok else "FAIL",
                speed_message,
            ),
            make_result(
                "Numeric Validation",
                "IMF Bz",
                "PASS" if bz_ok else "FAIL",
                bz_message,
            ),
        ]

    except Exception as error:
        return [
            make_result(
                "Numeric Validation",
                "NOAA Numeric Values",
                "FAIL",
                str(error),
            )
        ]


# ------------------------------------------------------------
# TIMESTAMP AND DUPLICATE TESTS
# ------------------------------------------------------------

def test_noaa_timestamps():
    path = OUTPUT_DIR / "day29_noaa_unified_data_2.csv"

    if not path.exists():
        return [
            make_result(
                "Timestamp Validation",
                "NOAA Timestamps",
                "NOT_AVAILABLE",
                "NOAA input file is missing.",
            )
        ]

    try:
        df = pd.read_csv(path)

        if "time_tag" not in df.columns:
            return [
                make_result(
                    "Timestamp Validation",
                    "NOAA Timestamps",
                    "FAIL",
                    "Missing time_tag column.",
                )
            ]

        timestamps = pd.to_datetime(
            df["time_tag"],
            errors="coerce",
            utc=True,
        )

        valid_count = int(timestamps.notna().sum())
        invalid_count = int(timestamps.isna().sum())

        duplicate_count = int(
            timestamps.dropna().duplicated().sum()
        )

        results = [
            make_result(
                "Timestamp Validation",
                "Valid Timestamps",
                "PASS" if valid_count > 0 else "FAIL",
                (
                    f"Valid timestamps: {valid_count}; "
                    f"invalid timestamps: {invalid_count}."
                ),
            ),
            make_result(
                "Timestamp Validation",
                "Duplicate Timestamps",
                "WARNING" if duplicate_count > 0 else "PASS",
                f"Duplicate timestamps detected: {duplicate_count}.",
            ),
        ]

        return results

    except Exception as error:
        return [
            make_result(
                "Timestamp Validation",
                "NOAA Timestamps",
                "FAIL",
                str(error),
            )
        ]


# ------------------------------------------------------------
# PYTHON SOURCE SYNTAX TESTS
# ------------------------------------------------------------

def test_python_syntax():
    results = []

    for filename in PYTHON_FILES:
        path = PROJECT_DIR / filename

        if not path.exists():
            results.append(
                make_result(
                    "Python Syntax",
                    filename,
                    "NOT_AVAILABLE",
                    "Python source file is missing.",
                )
            )
            continue

        try:
            source = path.read_text(encoding="utf-8")
            ast.parse(source, filename=filename)

            results.append(
                make_result(
                    "Python Syntax",
                    filename,
                    "PASS",
                    "Python syntax parsed successfully.",
                )
            )

        except SyntaxError as error:
            results.append(
                make_result(
                    "Python Syntax",
                    filename,
                    "FAIL",
                    (
                        f"Line {error.lineno}: "
                        f"{error.msg}"
                    ),
                )
            )

        except Exception as error:
            results.append(
                make_result(
                    "Python Syntax",
                    filename,
                    "FAIL",
                    str(error),
                )
            )

    return results


# ============================================================
# END OF PART 1
# CONTINUE DIRECTLY WITH PART 2
# ============================================================

# ------------------------------------------------------------
# SYNTHETIC INPUT TESTS
# ------------------------------------------------------------

def test_synthetic_inputs():
    results = []

    # Test 1: Valid numeric input
    valid_df = pd.DataFrame({
        "speed": [350, 420, 510],
        "bz_gsm": [-2.5, 1.2, -4.1],
    })

    speed_ok, _ = test_numeric_column(
        valid_df,
        "speed",
        minimum=0,
        maximum=3000,
    )

    bz_ok, _ = test_numeric_column(
        valid_df,
        "bz_gsm",
        minimum=-100,
        maximum=100,
    )

    results.append(
        make_result(
            "Synthetic Input",
            "Valid Numeric Data",
            "PASS" if speed_ok and bz_ok else "FAIL",
            "Expected numeric values were accepted.",
        )
    )

    # Test 2: Invalid numeric text
    invalid_df = pd.DataFrame({
        "speed": ["invalid", "unknown"],
    })

    invalid_ok, invalid_message = test_numeric_column(
        invalid_df,
        "speed",
        minimum=0,
        maximum=3000,
    )

    results.append(
        make_result(
            "Synthetic Input",
            "Invalid Numeric Data",
            "PASS" if not invalid_ok else "FAIL",
            (
                "Invalid numeric values were rejected. "
                + invalid_message
            ),
        )
    )

    # Test 3: Missing required column
    missing_column_df = pd.DataFrame({
        "speed": [400, 450],
    })

    missing_ok, missing_message = test_numeric_column(
        missing_column_df,
        "bz_gsm",
    )

    results.append(
        make_result(
            "Synthetic Input",
            "Missing Column",
            "PASS" if not missing_ok else "FAIL",
            (
                "Missing column was detected. "
                + missing_message
            ),
        )
    )

    # Test 4: Duplicate timestamps
    duplicate_df = pd.DataFrame({
        "time_tag": [
            "2026-01-01T00:00:00Z",
            "2026-01-01T00:00:00Z",
            "2026-01-01T00:01:00Z",
        ]
    })

    parsed = pd.to_datetime(
        duplicate_df["time_tag"],
        errors="coerce",
        utc=True,
    )

    duplicate_count = int(parsed.duplicated().sum())

    results.append(
        make_result(
            "Synthetic Input",
            "Duplicate Timestamp Detection",
            "PASS" if duplicate_count == 1 else "FAIL",
            f"Expected 1 duplicate; detected {duplicate_count}.",
        )
    )

    # Test 5: Invalid timestamp
    invalid_time_df = pd.DataFrame({
        "time_tag": [
            "2026-01-01T00:00:00Z",
            "not-a-timestamp",
        ]
    })

    parsed_invalid = pd.to_datetime(
        invalid_time_df["time_tag"],
        errors="coerce",
        utc=True,
    )

    invalid_time_count = int(parsed_invalid.isna().sum())

    results.append(
        make_result(
            "Synthetic Input",
            "Invalid Timestamp Detection",
            "PASS" if invalid_time_count == 1 else "FAIL",
            (
                f"Expected 1 invalid timestamp; "
                f"detected {invalid_time_count}."
            ),
        )
    )

    # Test 6: Empty dataset
    empty_df = pd.DataFrame(
        columns=["speed", "bz_gsm"]
    )

    empty_detected = empty_df.empty

    results.append(
        make_result(
            "Synthetic Input",
            "Empty Dataset Detection",
            "PASS" if empty_detected else "FAIL",
            "Empty input was correctly identified.",
        )
    )

    return results


# ------------------------------------------------------------
# DECISION CONFIDENCE GATE LABEL TESTS
# ------------------------------------------------------------

def validate_confidence_label(value):
    allowed_labels = {
        "HIGH",
        "MEDIUM",
        "LOW",
        "INVALID",
    }

    if not isinstance(value, str):
        return False

    return value.strip().upper() in allowed_labels


def test_confidence_gate_labels():
    test_cases = [
        ("HIGH", True),
        ("MEDIUM", True),
        ("LOW", True),
        ("INVALID", True),
        ("UNKNOWN", False),
        ("", False),
        (None, False),
        (123, False),
    ]

    results = []

    for value, expected in test_cases:
        actual = validate_confidence_label(value)

        passed = actual == expected

        results.append(
            make_result(
                "Confidence Gate",
                f"Label Test: {value}",
                "PASS" if passed else "FAIL",
                (
                    f"Expected {expected}; "
                    f"received {actual}."
                ),
            )
        )

    return results


# ------------------------------------------------------------
# DIGITAL TWIN PROFILE CHECKS
# ------------------------------------------------------------

def test_digital_twin_profile():
    path = OUTPUT_DIR / "day37_spacecraft_profile_2.json"

    if not path.exists():
        return [
            make_result(
                "Digital Twin",
                "Profile Structure",
                "NOT_AVAILABLE",
                "Digital Twin profile is missing.",
            )
        ]

    try:
        with path.open("r", encoding="utf-8") as file:
            profile = json.load(file)

        if not isinstance(profile, dict):
            return [
                make_result(
                    "Digital Twin",
                    "Profile Structure",
                    "FAIL",
                    "Expected a JSON object.",
                )
            ]

        sections = [
            "power_system",
            "communication_system",
            "onboard_computer",
            "radiation_monitoring",
            "thermal_system",
        ]

        present = [
            section
            for section in sections
            if isinstance(profile.get(section), dict)
        ]

        missing = [
            section
            for section in sections
            if section not in present
        ]

        results = [
            make_result(
                "Digital Twin",
                "Profile Sections",
                "PASS" if not missing else "WARNING",
                (
                    f"Found {len(present)} of {len(sections)} "
                    "expected sections."
                ),
            )
        ]

        if missing:
            results.append(
                make_result(
                    "Digital Twin",
                    "Missing Profile Sections",
                    "WARNING",
                    ", ".join(missing),
                )
            )

        return results

    except Exception as error:
        return [
            make_result(
                "Digital Twin",
                "Profile Structure",
                "FAIL",
                str(error),
            )
        ]


# ------------------------------------------------------------
# RUN ALL TESTS
# ------------------------------------------------------------

def run_all_tests():
    results = []

    results.extend(test_file_existence())
    results.extend(test_csv_files())
    results.extend(test_json_files())
    results.extend(test_noaa_numeric_values())
    results.extend(test_noaa_timestamps())
    results.extend(test_python_syntax())
    results.extend(test_synthetic_inputs())
    results.extend(test_confidence_gate_labels())
    results.extend(test_digital_twin_profile())

    return pd.DataFrame(results)


# ------------------------------------------------------------
# TEST SUMMARY
# ------------------------------------------------------------

def build_summary(results):
    counts = (
        results["status"]
        .value_counts()
        .to_dict()
    )

    total = len(results)

    passed = int(counts.get("PASS", 0))
    failed = int(counts.get("FAIL", 0))
    warnings = int(counts.get("WARNING", 0))
    unavailable = int(counts.get("NOT_AVAILABLE", 0))

    summary = pd.DataFrame([
        {
            "total_tests": total,
            "passed": passed,
            "failed": failed,
            "warnings": warnings,
            "not_available": unavailable,
            "pass_percentage": (
                round(passed / total * 100, 2)
                if total else 0
            ),
        }
    ])

    return summary


# ------------------------------------------------------------
# REPORT GENERATION
# ------------------------------------------------------------

def generate_report(results, summary):
    row = summary.iloc[0]

    lines = [
        "SOLARGUARD - DAY 69",
        "FULL SYSTEM TESTING REPORT",
        "=" * 65,
        "",
        f"Total tests: {int(row['total_tests'])}",
        f"Passed: {int(row['passed'])}",
        f"Failed: {int(row['failed'])}",
        f"Warnings: {int(row['warnings'])}",
        f"Not available: {int(row['not_available'])}",
        f"Pass percentage: {row['pass_percentage']:.2f}%",
        "",
        "DETAILED TEST RESULTS",
        "-" * 65,
    ]

    for _, result in results.iterrows():
        lines.append(
            f"{result['category']} | "
            f"{result['test_name']} | "
            f"{result['status']}"
        )
        lines.append(
            f"Details: {result['details']}"
        )
        lines.append("")

    lines.extend([
        "TESTING LIMITATIONS",
        "-" * 65,
        "- Python syntax checks do not execute the modules.",
        "- File checks do not prove scientific correctness.",
        "- Synthetic tests do not represent real space weather.",
        "- Confidence label tests do not validate model calibration.",
        "- No real spacecraft is controlled or tested.",
        "- Missing files are reported as unavailable, not passed.",
        "",
        "END OF REPORT",
    ])

    TEST_REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )


# ------------------------------------------------------------
# STREAMLIT APPLICATION
# ------------------------------------------------------------

def main():
    st.set_page_config(
        page_title="SolarGuard - Day 69 Testing",
        page_icon="🌞",
        layout="wide",
    )

    st.markdown(
        """
        <style>
        .stApp {
            background-color: #081321;
            color: #e6edf5;
        }

        [data-testid="stSidebar"] {
            background-color: #0c1929;
        }

        h1, h2, h3 {
            color: #e6edf5;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    st.sidebar.title("SOLARGUARD")
    st.sidebar.caption("SYSTEM TESTING")
    st.sidebar.divider()

    st.sidebar.info(
        "Day 69 | Full System Testing"
    )

    st.title("FULL SYSTEM TESTING")
    st.caption(
        "Automated checks for files, schemas, data quality, "
        "source syntax, and synthetic test cases."
    )

    st.divider()

    if st.button(
        "RUN FULL TEST SUITE",
        type="primary",
        use_container_width=True,
    ):
        with st.spinner("Running SolarGuard tests..."):
            results = run_all_tests()
            summary = build_summary(results)

            results.to_csv(
                TEST_RESULTS_FILE,
                index=False,
            )

            summary.to_csv(
                TEST_SUMMARY_FILE,
                index=False,
            )

            generate_report(
                results,
                summary,
            )

        st.session_state["day69_results"] = results
        st.session_state["day69_summary"] = summary
        st.success("Testing completed.")

    if "day69_results" not in st.session_state:
        st.info(
            "Select RUN FULL TEST SUITE to begin testing."
        )
        return

    results = st.session_state["day69_results"]
    summary = st.session_state["day69_summary"]
    row = summary.iloc[0]

    st.markdown("### TEST SUMMARY")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("TOTAL TESTS", int(row["total_tests"]))
    col2.metric("PASSED", int(row["passed"]))
    col3.metric("FAILED", int(row["failed"]))
    col4.metric("WARNINGS", int(row["warnings"]))

    st.metric(
        "PASS PERCENTAGE",
        f"{row['pass_percentage']:.2f}%",
    )

    st.divider()

    st.markdown("### DETAILED TEST RESULTS")

    selected_category = st.selectbox(
        "Filter by test category",
        ["All"] + sorted(results["category"].unique().tolist()),
    )

    if selected_category == "All":
        displayed_results = results
    else:
        displayed_results = results[
            results["category"] == selected_category
        ]

    st.dataframe(
        displayed_results,
        width="stretch",
        hide_index=True,
    )

    st.divider()

    st.markdown("### TEST STATUS DISTRIBUTION")

    status_counts = (
        results["status"]
        .value_counts()
        .rename_axis("status")
        .reset_index(name="count")
    )

    st.bar_chart(
        status_counts.set_index("status")
    )

    st.divider()

    st.markdown("### OUTPUT FILES")

    st.write(f"- `{TEST_RESULTS_FILE}`")
    st.write(f"- `{TEST_SUMMARY_FILE}`")
    st.write(f"- `{TEST_REPORT_FILE}`")

    if int(row["failed"]) > 0:
        st.error(
            "Some tests failed. Review the details before release."
        )
    elif int(row["not_available"]) > 0:
        st.warning(
            "Some tests could not run because required files "
            "were unavailable."
        )
    else:
        st.success(
            "No failed tests were detected in this test suite."
        )

    st.caption(
        "SolarGuard Research Prototype | "
        "Testing only | No operational spacecraft control."
    )


if __name__ == "__main__":
    main()
