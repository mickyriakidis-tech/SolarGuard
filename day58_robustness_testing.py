# ============================================================
# DAY 58 - ROBUSTNESS TESTING
# PART 1/2
# Sections 1-5
# ============================================================

from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ------------------------------------------------------------
# 1. CONFIGURATION
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"

INPUT_FILE = OUTPUT_DIR / "day29_noaa_unified_data_2.csv"

RESULTS_FILE = OUTPUT_DIR / "day58_robustness_results_2.csv"
SUMMARY_FILE = OUTPUT_DIR / "day58_robustness_summary_2.csv"
PLOT_FILE = OUTPUT_DIR / "day58_robustness_plot_2.png"
REPORT_FILE = OUTPUT_DIR / "day58_robustness_report_2.txt"

REQUIRED_COLUMNS = ["speed", "bz_gsm"]

SPEED_MIN = 0
SPEED_MAX = 3000

BZ_MIN = -100
BZ_MAX = 100

MAX_TEST_ROWS = 3


# ------------------------------------------------------------
# 2. LOAD INPUT DATA
# ------------------------------------------------------------

def load_data():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    data = pd.read_csv(INPUT_FILE)

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if data.empty:
        raise ValueError("The input dataset is empty.")

    return data


# ------------------------------------------------------------
# 3. PREPARE NUMERIC DATA
# ------------------------------------------------------------

def prepare_numeric_data(data):
    prepared = data.copy()

    for column in REQUIRED_COLUMNS:
        prepared[column] = pd.to_numeric(
            prepared[column],
            errors="coerce"
        )

    return prepared


# ------------------------------------------------------------
# 4. BASIC QUALITY METRICS
# ------------------------------------------------------------

def calculate_quality_metrics(data):
    prepared = prepare_numeric_data(data)

    total_rows = len(prepared)

    if total_rows == 0:
        return {
            "total_rows": 0,
            "missing_speed": 0,
            "missing_bz_gsm": 0,
            "duplicate_rows": 0,
            "invalid_numeric_rows": 0,
            "extreme_speed_rows": 0,
            "extreme_bz_rows": 0
        }

    missing_speed = int(
        prepared["speed"].isna().sum()
    )

    missing_bz = int(
        prepared["bz_gsm"].isna().sum()
    )

    duplicate_rows = int(
        prepared.duplicated().sum()
    )

    invalid_numeric_rows = int(
        (
            prepared["speed"].isna()
            | prepared["bz_gsm"].isna()
        ).sum()
    )

    extreme_speed_rows = int(
        (
            (prepared["speed"] < SPEED_MIN)
            | (prepared["speed"] > SPEED_MAX)
        ).fillna(False).sum()
    )

    extreme_bz_rows = int(
        (
            (prepared["bz_gsm"] < BZ_MIN)
            | (prepared["bz_gsm"] > BZ_MAX)
        ).fillna(False).sum()
    )

    return {
        "total_rows": total_rows,
        "missing_speed": missing_speed,
        "missing_bz_gsm": missing_bz,
        "duplicate_rows": duplicate_rows,
        "invalid_numeric_rows": invalid_numeric_rows,
        "extreme_speed_rows": extreme_speed_rows,
        "extreme_bz_rows": extreme_bz_rows
    }


# ------------------------------------------------------------
# 5. CREATE ROBUSTNESS TEST CASES
# ------------------------------------------------------------

def create_test_cases(data):
    cases = {}

    # Baseline dataset
    cases["BASELINE"] = data.copy()

    # Missing value test
    missing_data = data.copy()

    if not missing_data.empty:
        missing_data.loc[
            missing_data.index[0],
            "speed"
        ] = np.nan

    cases["MISSING_VALUE"] = missing_data

    # Duplicate record test
    duplicate_data = data.copy()

    if not duplicate_data.empty:
        duplicate_data = pd.concat(
            [
                duplicate_data,
                duplicate_data.iloc[[0]]
            ],
            ignore_index=True
        )

    cases["DUPLICATE_RECORDS"] = duplicate_data

    # Non-numeric value test
    # FIX: Convert the column to object before inserting text.
    invalid_data = data.copy()

    if not invalid_data.empty:
        invalid_data["bz_gsm"] = (
            invalid_data["bz_gsm"].astype("object")
        )

        invalid_data.loc[
            invalid_data.index[0],
            "bz_gsm"
        ] = "INVALID_VALUE"

    cases["NON_NUMERIC_VALUE"] = invalid_data

    # Extreme values test
    extreme_data = data.copy()

    if not extreme_data.empty:
        extreme_data.loc[
            extreme_data.index[0],
            "speed"
        ] = 99999

        extreme_data.loc[
            extreme_data.index[0],
            "bz_gsm"
        ] = -999

    cases["EXTREME_VALUES"] = extreme_data

    # Shuffled records test
    shuffled_data = data.sample(
        frac=1,
        random_state=42
    ).reset_index(drop=True)

    cases["SHUFFLED_RECORDS"] = shuffled_data

    # Small dataset test
    small_data = data.head(
        min(MAX_TEST_ROWS, len(data))
    ).copy()

    cases["SMALL_DATASET"] = small_data

    return cases

# ============================================================
# DAY 58 - ROBUSTNESS TESTING
# PART 2/2
# Sections 6-10
# ============================================================


# ------------------------------------------------------------
# 6. EVALUATE ONE TEST CASE
# ------------------------------------------------------------

def evaluate_case(case_name, data):
    prepared = prepare_numeric_data(data)

    total_rows = len(prepared)

    if total_rows == 0:
        return {
            "test_case": case_name,
            "rows": 0,
            "missing_fraction": 0.0,
            "duplicate_rows": 0,
            "invalid_numeric_fraction": 0.0,
            "extreme_speed_fraction": 0.0,
            "extreme_bz_fraction": 0.0,
            "mean_speed": np.nan,
            "mean_bz_gsm": np.nan,
            "status": "EMPTY_DATASET"
        }

    missing_fraction = float(
        (
            prepared["speed"].isna()
            | prepared["bz_gsm"].isna()
        ).mean()
    )

    duplicate_rows = int(
        prepared.duplicated().sum()
    )

    invalid_numeric_fraction = float(
        (
            prepared["speed"].isna()
            | prepared["bz_gsm"].isna()
        ).mean()
    )

    extreme_speed_fraction = float(
        (
            (
                (prepared["speed"] < SPEED_MIN)
                | (prepared["speed"] > SPEED_MAX)
            ).fillna(False)
        ).mean()
    )

    extreme_bz_fraction = float(
        (
            (
                (prepared["bz_gsm"] < BZ_MIN)
                | (prepared["bz_gsm"] > BZ_MAX)
            ).fillna(False)
        ).mean()
    )

    mean_speed = prepared["speed"].mean()
    mean_bz = prepared["bz_gsm"].mean()

    if invalid_numeric_fraction > 0:
        status = "INVALID_NUMERIC_DATA"
    elif (
        extreme_speed_fraction > 0
        or extreme_bz_fraction > 0
    ):
        status = "EXTREME_VALUES_DETECTED"
    elif duplicate_rows > 0:
        status = "DUPLICATES_DETECTED"
    else:
        status = "PROCESSED"

    return {
        "test_case": case_name,
        "rows": total_rows,
        "missing_fraction": missing_fraction,
        "duplicate_rows": duplicate_rows,
        "invalid_numeric_fraction": invalid_numeric_fraction,
        "extreme_speed_fraction": extreme_speed_fraction,
        "extreme_bz_fraction": extreme_bz_fraction,
        "mean_speed": mean_speed,
        "mean_bz_gsm": mean_bz,
        "status": status
    }


# ------------------------------------------------------------
# 7. BUILD RESULTS AND SUMMARY
# ------------------------------------------------------------

def build_results(cases):
    results = []

    for case_name, case_data in cases.items():
        result = evaluate_case(
            case_name,
            case_data
        )

        results.append(result)

    results_df = pd.DataFrame(results)

    baseline_rows = results_df[
        results_df["test_case"] == "BASELINE"
    ]

    if not baseline_rows.empty:
        baseline = baseline_rows.iloc[0]

        results_df["mean_speed_difference_from_baseline"] = (
            results_df["mean_speed"]
            - baseline["mean_speed"]
        )

        results_df["mean_bz_difference_from_baseline"] = (
            results_df["mean_bz_gsm"]
            - baseline["mean_bz_gsm"]
        )
    else:
        results_df[
            "mean_speed_difference_from_baseline"
        ] = np.nan

        results_df[
            "mean_bz_difference_from_baseline"
        ] = np.nan

    summary_rows = []

    for _, row in results_df.iterrows():
        summary_rows.append({
            "test_case": row["test_case"],
            "status": row["status"],
            "rows": row["rows"],
            "missing_fraction": row["missing_fraction"],
            "invalid_numeric_fraction": (
                row["invalid_numeric_fraction"]
            ),
            "duplicate_rows": row["duplicate_rows"],
            "extreme_speed_fraction": (
                row["extreme_speed_fraction"]
            ),
            "extreme_bz_fraction": (
                row["extreme_bz_fraction"]
            )
        })

    summary_df = pd.DataFrame(summary_rows)

    return results_df, summary_df


# ------------------------------------------------------------
# 8. CREATE ROBUSTNESS PLOT
# ------------------------------------------------------------

def create_plot(results_df):
    if results_df.empty:
        warnings.warn(
            "No results available for plotting."
        )
        return

    plot_data = results_df.copy()

    metrics = [
        "missing_fraction",
        "invalid_numeric_fraction",
        "extreme_speed_fraction",
        "extreme_bz_fraction"
    ]

    fig, ax = plt.subplots(
        figsize=(12, 6)
    )

    x = np.arange(len(plot_data))
    width = 0.18

    for index, metric in enumerate(metrics):
        values = (
            plot_data[metric]
            .fillna(0)
            .to_numpy()
        )

        ax.bar(
            x + index * width,
            values,
            width,
            label=metric.replace("_", " ").title()
        )

    ax.set_title(
        "SolarGuard - Day 58 Robustness Testing"
    )

    ax.set_xlabel("Test Case")
    ax.set_ylabel("Fraction of Records")

    ax.set_xticks(
        x + width * 1.5
    )

    ax.set_xticklabels(
        plot_data["test_case"],
        rotation=30,
        ha="right"
    )

    ax.set_ylim(0, 1.05)
    ax.grid(
        axis="y",
        alpha=0.25
    )

    ax.legend()
    fig.tight_layout()

    fig.savefig(
        PLOT_FILE,
        dpi=200,
        bbox_inches="tight"
    )

    plt.close(fig)


# ------------------------------------------------------------
# 9. GENERATE REPORT
# ------------------------------------------------------------

def generate_report(
    original_data,
    results_df,
    summary_df
):
    original_metrics = calculate_quality_metrics(
        original_data
    )

    lines = []

    lines.append(
        "SOLARGUARD - DAY 58 ROBUSTNESS TESTING REPORT"
    )

    lines.append("=" * 60)
    lines.append("")

    lines.append("1. ORIGINAL DATASET")
    lines.append("-" * 60)

    for key, value in original_metrics.items():
        lines.append(
            f"{key}: {value}"
        )

    lines.append("")
    lines.append("2. ROBUSTNESS TEST RESULTS")
    lines.append("-" * 60)

    for _, row in results_df.iterrows():
        lines.append(
            f"{row['test_case']}: {row['status']}"
        )

        lines.append(
            f"Rows: {row['rows']}"
        )

        lines.append(
            f"Missing fraction: "
            f"{row['missing_fraction']:.4f}"
        )

        lines.append(
            f"Invalid numeric fraction: "
            f"{row['invalid_numeric_fraction']:.4f}"
        )

        lines.append(
            f"Duplicate rows: {row['duplicate_rows']}"
        )

        lines.append("")

    lines.append("3. INTERPRETATION")
    lines.append("-" * 60)

    lines.append(
        "The tests evaluate how simple data-quality checks "
        "respond to modified copies of the input dataset."
    )

    lines.append(
        "The original NOAA input file is not modified."
    )

    lines.append(
        "The screening bounds are prototype checks and "
        "are not official NOAA validity standards."
    )

    lines.append(
        "The tests do not establish operational reliability "
        "or forecast accuracy."
    )

    lines.append("")
    lines.append("4. LIMITATIONS")
    lines.append("-" * 60)

    lines.append(
        "Synthetic test cases do not cover every possible "
        "data failure."
    )

    lines.append(
        "A shuffled dataset should not change order-independent "
        "statistics such as the mean."
    )

    lines.append(
        "A small dataset may not represent the full range "
        "of space-weather conditions."
    )

    lines.append(
        "Automated checks cannot replace scientific review "
        "of unusual measurements."
    )

    lines.append("")

    REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


# ------------------------------------------------------------
# 10. MAIN EXECUTION
# ------------------------------------------------------------

def run():
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("Starting Day 58 Robustness Testing...")

    original_data = load_data()

    print(
        f"Loaded {len(original_data)} original records."
    )

    cases = create_test_cases(
        original_data
    )

    results_df, summary_df = build_results(
        cases
    )

    results_df.to_csv(
        RESULTS_FILE,
        index=False
    )

    summary_df.to_csv(
        SUMMARY_FILE,
        index=False
    )

    create_plot(
        results_df
    )

    generate_report(
        original_data,
        results_df,
        summary_df
    )

    print("")
    print("Day 58 completed successfully.")
    print(f"Results: {RESULTS_FILE}")
    print(f"Summary: {SUMMARY_FILE}")
    print(f"Plot: {PLOT_FILE}")
    print(f"Report: {REPORT_FILE}")

    print("")
    print("Test cases:")

    for _, row in results_df.iterrows():
        print(
            f"{row['test_case']}: {row['status']}"
        )


if __name__ == "__main__":
    run()