from pathlib import Path
from datetime import datetime, timezone
import json

import pandas as pd
import streamlit as st


# ============================================================
# SOLARGUARD - DAY 70
# FINAL PROTOTYPE RELEASE CHECK
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_DIR / "outputs"
DOCUMENTATION_DIR = PROJECT_DIR / "documentation"

RELEASE_CHECK_FILE = OUTPUT_DIR / "day70_release_check_2.csv"
RELEASE_REPORT_FILE = OUTPUT_DIR / "day70_final_system_report_2.txt"
RELEASE_MANIFEST_FILE = OUTPUT_DIR / "day70_release_manifest_2.json"


# ------------------------------------------------------------
# REQUIRED PROJECT FILES
# ------------------------------------------------------------

REQUIRED_FILES = [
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
    "day68_integration_validation.py",
    "day69_full_system_testing.py",
    "day70_final_release_check.py",
]

REQUIRED_OUTPUTS = [
    "day29_noaa_unified_data_2.csv",
    "day30_validation_results_2.csv",
    "day32_dbm_simulation_2.csv",
    "day33_cme_scenarios_2.csv",
    "day36_integrated_dbm_results_2.csv",
    "day37_spacecraft_profile_2.json",
    "day38_resource_simulation_2.csv",
    "day39_hybrid_risk_results_2.csv",
    "day68_integration_results_2.csv",
    "day69_test_results_2.csv",
    "day69_test_summary_2.csv",
]

REQUIRED_DOCUMENTATION = [
    "system_architecture.md",
    "scientific_methodology.md",
    "final_report.md",
]


# ------------------------------------------------------------
# CHECK RESULT HELPER
# ------------------------------------------------------------

def make_check(category, item, status, details):
    return {
        "category": category,
        "item": item,
        "status": status,
        "details": str(details),
    }


# ------------------------------------------------------------
# PROJECT SOURCE CHECK
# ------------------------------------------------------------

def check_project_files():
    results = []

    for filename in REQUIRED_FILES:
        path = PROJECT_DIR / filename

        if path.is_file():
            results.append(
                make_check(
                    "Python Source",
                    filename,
                    "PRESENT",
                    "Python source file exists.",
                )
            )
        else:
            results.append(
                make_check(
                    "Python Source",
                    filename,
                    "MISSING",
                    "Required Python source file was not found.",
                )
            )

    return results


# ------------------------------------------------------------
# OUTPUT FILE CHECK
# ------------------------------------------------------------

def check_output_files():
    results = []

    for filename in REQUIRED_OUTPUTS:
        path = OUTPUT_DIR / filename

        if not path.is_file():
            results.append(
                make_check(
                    "Output Data",
                    filename,
                    "MISSING",
                    "Expected output file was not found.",
                )
            )
            continue

        if path.stat().st_size == 0:
            results.append(
                make_check(
                    "Output Data",
                    filename,
                    "EMPTY",
                    "File exists but contains no bytes.",
                )
            )
            continue

        results.append(
            make_check(
                "Output Data",
                filename,
                "PRESENT",
                f"File exists ({path.stat().st_size} bytes).",
            )
        )

    return results


# ------------------------------------------------------------
# DOCUMENTATION CHECK
# ------------------------------------------------------------

def check_documentation():
    results = []

    for filename in REQUIRED_DOCUMENTATION:
        path = DOCUMENTATION_DIR / filename

        if not path.is_file():
            results.append(
                make_check(
                    "Documentation",
                    filename,
                    "MISSING",
                    "Documentation file was not found.",
                )
            )
            continue

        content = path.read_text(
            encoding="utf-8",
            errors="replace",
        ).strip()

        if not content:
            status = "EMPTY"
            details = "Documentation file is empty."
        else:
            status = "PRESENT"
            details = f"Documentation contains {len(content)} characters."

        results.append(
            make_check(
                "Documentation",
                filename,
                status,
                details,
            )
        )

    return results


# ------------------------------------------------------------
# PREVIOUS TEST RESULTS CHECK
# ------------------------------------------------------------

def check_previous_testing():
    path = OUTPUT_DIR / "day69_test_results_2.csv"

    if not path.exists():
        return [
            make_check(
                "Previous Testing",
                "Day 69 Test Results",
                "NOT_AVAILABLE",
                "Day 69 test results are missing.",
            )
        ]

    try:
        df = pd.read_csv(path)

        if "status" not in df.columns:
            return [
                make_check(
                    "Previous Testing",
                    "Day 69 Test Results",
                    "SCHEMA_ERROR",
                    "The status column is missing.",
                )
            ]

        statuses = (
            df["status"]
            .dropna()
            .astype(str)
            .str.upper()
        )

        failed = int((statuses == "FAIL").sum())
        unavailable = int((statuses == "NOT_AVAILABLE").sum())
        warnings = int((statuses == "WARNING").sum())

        details = (
            f"Failed: {failed}; "
            f"unavailable: {unavailable}; "
            f"warnings: {warnings}."
        )

        if failed > 0:
            result_status = "FAILED_TESTS"
        elif unavailable > 0:
            result_status = "INCOMPLETE"
        elif warnings > 0:
            result_status = "REVIEW"
        else:
            result_status = "PASSED"

        return [
            make_check(
                "Previous Testing",
                "Day 69 Test Results",
                result_status,
                details,
            )
        ]

    except Exception as error:
        return [
            make_check(
                "Previous Testing",
                "Day 69 Test Results",
                "READ_ERROR",
                str(error),
            )
        ]


# ------------------------------------------------------------
# INTEGRATION RESULTS CHECK
# ------------------------------------------------------------

def check_previous_integration():
    path = OUTPUT_DIR / "day68_integration_results_2.csv"

    if not path.exists():
        return [
            make_check(
                "Previous Integration",
                "Day 68 Integration Results",
                "NOT_AVAILABLE",
                "Day 68 integration results are missing.",
            )
        ]

    try:
        df = pd.read_csv(path)

        required = ["check", "status", "details"]
        missing = [
            column for column in required
            if column not in df.columns
        ]

        if missing:
            return [
                make_check(
                    "Previous Integration",
                    "Day 68 Integration Results",
                    "SCHEMA_ERROR",
                    "Missing columns: " + ", ".join(missing),
                )
            ]

        status_values = (
            df["status"]
            .dropna()
            .astype(str)
            .str.upper()
        )

        problems = int(
            status_values.isin(
                ["ERROR", "BLOCKED", "SCHEMA_ERROR"]
            ).sum()
        )

        result_status = "REVIEW" if problems else "PRESENT"

        return [
            make_check(
                "Previous Integration",
                "Day 68 Integration Results",
                result_status,
                (
                    f"Integration checks: {len(df)}; "
                    f"items requiring review: {problems}."
                ),
            )
        ]

    except Exception as error:
        return [
            make_check(
                "Previous Integration",
                "Day 68 Integration Results",
                "READ_ERROR",
                str(error),
            )
        ]


# ------------------------------------------------------------
# DIGITAL TWIN PROFILE CHECK
# ------------------------------------------------------------

def check_digital_twin_profile():
    path = OUTPUT_DIR / "day37_spacecraft_profile_2.json"

    if not path.exists():
        return [
            make_check(
                "Digital Twin",
                "Spacecraft Profile",
                "MISSING",
                "Digital Twin profile JSON is missing.",
            )
        ]

    try:
        with path.open("r", encoding="utf-8") as file:
            profile = json.load(file)

        if not isinstance(profile, dict):
            status = "INVALID"
            details = "Expected a JSON object."
        else:
            expected_sections = [
                "power_system",
                "communication_system",
                "onboard_computer",
                "radiation_monitoring",
                "thermal_system",
            ]

            present = [
                section
                for section in expected_sections
                if isinstance(profile.get(section), dict)
            ]

            missing = [
                section
                for section in expected_sections
                if section not in present
            ]

            status = "PRESENT" if not missing else "INCOMPLETE"
            details = (
                f"Found {len(present)} of "
                f"{len(expected_sections)} expected sections."
            )

            if missing:
                details += " Missing: " + ", ".join(missing)

        return [
            make_check(
                "Digital Twin",
                "Spacecraft Profile",
                status,
                details,
            )
        ]

    except Exception as error:
        return [
            make_check(
                "Digital Twin",
                "Spacecraft Profile",
                "READ_ERROR",
                str(error),
            )
        ]


# ============================================================
# END OF PART 1
# CONTINUE DIRECTLY WITH PART 2
# ============================================================

# ------------------------------------------------------------
# RELEASE STATUS CALCULATION
# ------------------------------------------------------------

def calculate_release_status(results):
    df = pd.DataFrame(results)

    blocking_statuses = {
        "MISSING",
        "EMPTY",
        "FAILED_TESTS",
        "READ_ERROR",
        "SCHEMA_ERROR",
        "INVALID",
    }

    review_statuses = {
        "INCOMPLETE",
        "REVIEW",
        "NOT_AVAILABLE",
    }

    blocking_count = int(
        df["status"].isin(blocking_statuses).sum()
    )

    review_count = int(
        df["status"].isin(review_statuses).sum()
    )

    if blocking_count > 0:
        release_status = "NOT_READY"
    elif review_count > 0:
        release_status = "REQUIRES_REVIEW"
    else:
        release_status = "READY_FOR_FINAL_REVIEW"

    return {
        "release_status": release_status,
        "blocking_items": blocking_count,
        "review_items": review_count,
        "total_checks": len(df),
    }


# ------------------------------------------------------------
# RELEASE MANIFEST
# ------------------------------------------------------------

def create_release_manifest(results, release_summary):
    manifest = {
        "project_name": "SolarGuard",
        "release_type": "Research Prototype",
        "generated_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "release_status": release_summary["release_status"],
        "blocking_items": release_summary["blocking_items"],
        "review_items": release_summary["review_items"],
        "total_checks": release_summary["total_checks"],
        "checks": results,
        "limitations": [
            "This is a research prototype.",
            "The Digital Twin is simulation-based.",
            "CME scenarios are not operational forecasts.",
            "Confidence labels are not calibrated event probabilities.",
            "No real spacecraft is controlled by this software.",
        ],
    }

    RELEASE_MANIFEST_FILE.write_text(
        json.dumps(
            manifest,
            indent=4,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


# ------------------------------------------------------------
# FINAL RELEASE REPORT
# ------------------------------------------------------------

def generate_final_report(results, summary):
    lines = [
        "SOLARGUARD",
        "FINAL PROTOTYPE RELEASE REPORT",
        "=" * 65,
        "",
        f"Generated at UTC: {datetime.now(timezone.utc).isoformat()}",
        f"Release status: {summary['release_status']}",
        f"Total checks: {summary['total_checks']}",
        f"Blocking items: {summary['blocking_items']}",
        f"Review items: {summary['review_items']}",
        "",
        "DETAILED RELEASE CHECKS",
        "-" * 65,
    ]

    for item in results:
        lines.append(
            f"{item['category']} | "
            f"{item['item']} | "
            f"{item['status']}"
        )
        lines.append(
            f"Details: {item['details']}"
        )
        lines.append("")

    lines.extend([
        "SCIENTIFIC AND TECHNICAL LIMITATIONS",
        "-" * 65,
        "- File presence does not establish module correctness.",
        "- Test completion does not prove scientific validity.",
        "- The DBM uses simplified assumptions and parameters.",
        "- The Digital Twin represents a hypothetical spacecraft.",
        "- Synthetic scenarios are not real spacecraft telemetry.",
        "- The Decision Confidence Gate requires further evaluation.",
        "- Human review remains necessary for consequential decisions.",
        "",
        "RELEASE INTERPRETATION",
        "-" * 65,
        (
            "READY_FOR_FINAL_REVIEW means that the configured "
            "file and test checks found no blocking issue."
        ),
        (
            "It does not mean that the system is operationally "
            "validated or suitable for real spacecraft control."
        ),
        "",
        "END OF REPORT",
    ])

    RELEASE_REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )


# ------------------------------------------------------------
# RUN FINAL RELEASE CHECKS
# ------------------------------------------------------------

def run_release_checks():
    results = []

    results.extend(check_project_files())
    results.extend(check_output_files())
    results.extend(check_documentation())
    results.extend(check_previous_testing())
    results.extend(check_previous_integration())
    results.extend(check_digital_twin_profile())

    return results


# ------------------------------------------------------------
# STREAMLIT APPLICATION
# ------------------------------------------------------------

def main():
    st.set_page_config(
        page_title="SolarGuard - Final Release",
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

    DOCUMENTATION_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    st.sidebar.title("SOLARGUARD")
    st.sidebar.caption("FINAL PROTOTYPE RELEASE")
    st.sidebar.divider()

    st.sidebar.info(
        "Day 70 | Final Release Validation"
    )

    st.title("FINAL SOLARGUARD PROTOTYPE RELEASE")

    st.caption(
        "Final project completeness, testing, and documentation review."
    )

    st.divider()

    if st.button(
        "RUN FINAL RELEASE CHECK",
        type="primary",
        use_container_width=True,
    ):
        with st.spinner("Checking final project status..."):
            results = run_release_checks()

            summary = calculate_release_status(
                results
            )

            RELEASE_CHECK_FILE.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            results_df = pd.DataFrame(results)

            results_df.to_csv(
                RELEASE_CHECK_FILE,
                index=False,
            )

            create_release_manifest(
                results,
                summary,
            )

            generate_final_report(
                results,
                summary,
            )

        st.session_state["day70_results"] = results_df
        st.session_state["day70_summary"] = summary

        st.success(
            "Final release checks completed."
        )

    if "day70_results" not in st.session_state:
        st.info(
            "Run the final release check to inspect project readiness."
        )
        return

    results_df = st.session_state["day70_results"]
    summary = st.session_state["day70_summary"]

    st.markdown("### FINAL RELEASE STATUS")

    status = summary["release_status"]

    if status == "READY_FOR_FINAL_REVIEW":
        st.success(status)
    elif status == "REQUIRES_REVIEW":
        st.warning(status)
    else:
        st.error(status)

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "TOTAL CHECKS",
        summary["total_checks"],
    )

    col2.metric(
        "BLOCKING ITEMS",
        summary["blocking_items"],
    )

    col3.metric(
        "ITEMS FOR REVIEW",
        summary["review_items"],
    )

    st.divider()

    st.markdown("### RELEASE CHECKLIST")

    st.dataframe(
        results_df,
        width="stretch",
        hide_index=True,
    )

    st.divider()

    st.markdown("### RELEASE OUTPUTS")

    st.write(f"- `{RELEASE_CHECK_FILE}`")
    st.write(f"- `{RELEASE_REPORT_FILE}`")
    st.write(f"- `{RELEASE_MANIFEST_FILE}`")

    st.divider()

    st.markdown("### FINAL SCIENTIFIC NOTICE")

    st.warning(
        "SolarGuard is a simulation-based research prototype. "
        "This release check does not establish operational readiness, "
        "validated forecasting performance, or real spacecraft protection."
    )

    st.caption(
        "SolarGuard Research Prototype | Final Release Validation"
    )


if __name__ == "__main__":
    main()