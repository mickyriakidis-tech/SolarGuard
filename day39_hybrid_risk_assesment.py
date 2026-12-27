from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# DAY 39 - HYBRID RISK ASSESSMENT
# CORRECTED VERSION
# PART 1 OF 2
# Paste Part 2 directly after this section.
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DBM_FILE = OUTPUT_DIR / "day36_integrated_dbm_results_2.csv"
RESOURCE_FILE = OUTPUT_DIR / "day38_resource_simulation_2.csv"
QUALITY_FILE = OUTPUT_DIR / "day30_validation_summary_2.csv"

RESULTS_FILE = OUTPUT_DIR / "day39_hybrid_risk_results_2.csv"
COMPARISON_FILE = OUTPUT_DIR / "day39_risk_comparison_2.csv"
PLOT_FILE = OUTPUT_DIR / "day39_hybrid_risk_2.png"
REPORT_FILE = OUTPUT_DIR / "day39_risk_report_2.txt"


# ============================================================
# EXPERIMENTAL MODEL CONFIGURATION
# ============================================================

WEIGHTS = {
    "cme_context": 0.35,
    "energy_stress": 0.25,
    "memory_stress": 0.15,
    "radiation_stress": 0.25
}

CME_REFERENCE_SPEED_KM_S = 1500.0
SOLAR_WIND_REFERENCE_SPEED_KM_S = 400.0

MINIMUM_DATA_COMPLETENESS = 0.80
MINIMUM_DATA_FRESHNESS = 0.80

# Day30 defines recent_records using its own freshness rule.
# This threshold is an experimental decision-support setting,
# not an official NOAA data-quality standard.


# ============================================================
# GENERAL HELPERS
# ============================================================

def require_file(file_path):

    if not file_path.exists():
        raise FileNotFoundError(
            f"Required input file not found: {file_path}"
        )


def require_columns(dataframe, columns, file_name):

    missing = [
        column
        for column in columns
        if column not in dataframe.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns in {file_name}: {missing}. "
            f"Available columns: {dataframe.columns.tolist()}"
        )


def normalize_score(value, lower, upper):

    if not np.isfinite(value):
        return np.nan

    if upper <= lower:
        raise ValueError("Invalid normalization range.")

    normalized = (value - lower) / (upper - lower)

    return float(
        np.clip(normalized, 0.0, 1.0) * 100.0
    )


def weighted_score(scores):

    available = {
        name: float(score)
        for name, score in scores.items()
        if np.isfinite(score)
    }

    if not available:
        return np.nan

    available_weight = sum(
        WEIGHTS[name]
        for name in available
    )

    if available_weight <= 0:
        return np.nan

    return float(
        sum(
            score * WEIGHTS[name]
            for name, score in available.items()
        ) / available_weight
    )


def safe_float(value):

    try:
        result = float(value)

        if np.isfinite(result):
            return result

    except (TypeError, ValueError):
        pass

    return np.nan


# ============================================================
# LOAD DBM RESULTS
# ============================================================

def load_dbm_data():

    require_file(DBM_FILE)

    dbm = pd.read_csv(DBM_FILE)

    require_columns(
        dbm,
        [
            "time_hours",
            "velocity_km_s",
            "distance_km"
        ],
        DBM_FILE.name
    )

    for column in [
        "time_hours",
        "velocity_km_s",
        "distance_km"
    ]:

        dbm[column] = pd.to_numeric(
            dbm[column],
            errors="coerce"
        )

    dbm = dbm.replace(
        [np.inf, -np.inf],
        np.nan
    )

    dbm = dbm.dropna(
        subset=[
            "time_hours",
            "velocity_km_s",
            "distance_km"
        ]
    )

    if dbm.empty:
        raise ValueError(
            "No valid DBM records were found."
        )

    dbm = dbm.sort_values(
        "time_hours"
    ).reset_index(drop=True)

    return dbm


# ============================================================
# LOAD RESOURCE SIMULATION
# ============================================================

def load_resource_data():

    require_file(RESOURCE_FILE)

    resources = pd.read_csv(RESOURCE_FILE)

    required = [
        "scenario",
        "time_hours",
        "battery_remaining_percent",
        "memory_usage_percent",
        "radiation_exposure_index"
    ]

    require_columns(
        resources,
        required,
        RESOURCE_FILE.name
    )

    numeric_columns = [
        "time_hours",
        "battery_remaining_percent",
        "memory_usage_percent",
        "radiation_exposure_index"
    ]

    for column in numeric_columns:

        resources[column] = pd.to_numeric(
            resources[column],
            errors="coerce"
        )

    resources = resources.replace(
        [np.inf, -np.inf],
        np.nan
    )

    resources = resources.dropna(
        subset=numeric_columns + ["scenario"]
    )

    if resources.empty:
        raise ValueError(
            "No valid resource simulation records were found."
        )

    resources["scenario"] = (
        resources["scenario"]
        .astype(str)
        .str.upper()
        .str.strip()
    )

    return resources


# ============================================================
# LOAD AND INTERPRET DAY30 DATA QUALITY SUMMARY
# ============================================================

def load_data_quality():

    if not QUALITY_FILE.exists():

        return {
            "available": False,
            "completeness": np.nan,
            "freshness": np.nan,
            "total_records": 0,
            "valid_records": 0,
            "invalid_records": 0,
            "recent_records": 0,
            "older_records": 0,
            "status": "NOT_AVAILABLE",
            "source_column": "NONE"
        }

    quality = pd.read_csv(QUALITY_FILE)

    if quality.empty:

        return {
            "available": False,
            "completeness": np.nan,
            "freshness": np.nan,
            "total_records": 0,
            "valid_records": 0,
            "invalid_records": 0,
            "recent_records": 0,
            "older_records": 0,
            "status": "EMPTY_FILE",
            "source_column": "NONE"
        }

    # Prefer the underlying record counts when available.
    # This avoids ambiguity about whether a percentage is
    # stored as a fraction or as a value from 0 to 100.

    count_columns = [
        "total_records",
        "valid_records",
        "invalid_records",
        "recent_records",
        "older_records"
    ]

    has_counts = all(
        column in quality.columns
        for column in [
            "total_records",
            "valid_records"
        ]
    )

    if has_counts:

        row = quality.iloc[-1]

        total_records = safe_float(
            row["total_records"]
        )

        valid_records = safe_float(
            row["valid_records"]
        )

        invalid_records = safe_float(
            row.get("invalid_records", np.nan)
        )

        recent_records = safe_float(
            row.get("recent_records", np.nan)
        )

        older_records = safe_float(
            row.get("older_records", np.nan)
        )

        if (
            not np.isfinite(total_records)
            or total_records <= 0
            or not np.isfinite(valid_records)
            or valid_records < 0
        ):

            return {
                "available": False,
                "completeness": np.nan,
                "freshness": np.nan,
                "total_records": 0,
                "valid_records": 0,
                "invalid_records": 0,
                "recent_records": 0,
                "older_records": 0,
                "status": "INVALID_RECORD_COUNTS",
                "source_column": "record_counts"
            }

        completeness = float(
            np.clip(
                valid_records / total_records,
                0.0,
                1.0
            )
        )

        if (
            np.isfinite(recent_records)
            and recent_records >= 0
        ):

            freshness = float(
                np.clip(
                    recent_records / total_records,
                    0.0,
                    1.0
                )
            )

        else:
            freshness = np.nan

        return {
            "available": True,
            "completeness": completeness,
            "freshness": freshness,
            "total_records": int(total_records),
            "valid_records": int(valid_records),
            "invalid_records": (
                int(invalid_records)
                if np.isfinite(invalid_records)
                else None
            ),
            "recent_records": (
                int(recent_records)
                if np.isfinite(recent_records)
                else None
            ),
            "older_records": (
                int(older_records)
                if np.isfinite(older_records)
                else None
            ),
            "status": "AVAILABLE_FROM_RECORD_COUNTS",
            "source_column": "valid_records/total_records"
        }

    # Fallback for older Day30 summary schemas.

    percentage_columns = [
        "validity_rate_percent",
        "valid_percentage",
        "valid_record_percentage",
        "valid_fraction"
    ]

    quality_column = next(
        (
            column
            for column in percentage_columns
            if column in quality.columns
        ),
        None
    )

    if quality_column is None:

        return {
            "available": False,
            "completeness": np.nan,
            "freshness": np.nan,
            "total_records": 0,
            "valid_records": 0,
            "invalid_records": 0,
            "recent_records": 0,
            "older_records": 0,
            "status": "UNRECOGNIZED_SCHEMA",
            "source_column": "NONE"
        }

    values = pd.to_numeric(
        quality[quality_column],
        errors="coerce"
    ).dropna()

    if values.empty:

        return {
            "available": False,
            "completeness": np.nan,
            "freshness": np.nan,
            "total_records": 0,
            "valid_records": 0,
            "invalid_records": 0,
            "recent_records": 0,
            "older_records": 0,
            "status": "INVALID_VALUE",
            "source_column": quality_column
        }

    completeness = float(values.iloc[-1])

    if completeness > 1:
        completeness /= 100.0

    completeness = float(
        np.clip(completeness, 0.0, 1.0)
    )

    return {
        "available": True,
        "completeness": completeness,
        "freshness": np.nan,
        "total_records": None,
        "valid_records": None,
        "invalid_records": None,
        "recent_records": None,
        "older_records": None,
        "status": "AVAILABLE_WITHOUT_FRESHNESS",
        "source_column": quality_column
    }

# ============================================================
# DAY 39 - HYBRID RISK ASSESSMENT
# CORRECTED VERSION
# PART 2 OF 2
# ============================================================


# ============================================================
# CALCULATE CME CONTEXT SCORE
# ============================================================

def calculate_cme_context(dbm):

    mean_velocity = float(
        dbm["velocity_km_s"].mean()
    )

    maximum_velocity = float(
        dbm["velocity_km_s"].max()
    )

    mean_score = normalize_score(
        mean_velocity,
        SOLAR_WIND_REFERENCE_SPEED_KM_S,
        CME_REFERENCE_SPEED_KM_S
    )

    maximum_score = normalize_score(
        maximum_velocity,
        SOLAR_WIND_REFERENCE_SPEED_KM_S,
        CME_REFERENCE_SPEED_KM_S
    )

    score = (
        0.5 * mean_score
        + 0.5 * maximum_score
    )

    return {
        "mean_cme_velocity_km_s": mean_velocity,
        "maximum_cme_velocity_km_s": maximum_velocity,
        "cme_context_score": score
    }


# ============================================================
# CALCULATE RESOURCE STRESS SCORES
# ============================================================

def calculate_resource_scores(resources):

    results = []

    for scenario_name, group in resources.groupby(
        "scenario",
        sort=False
    ):

        group = group.sort_values(
            "time_hours"
        )

        final_row = group.iloc[-1]

        minimum_energy = float(
            group["battery_remaining_percent"].min()
        )

        maximum_memory = float(
            group["memory_usage_percent"].max()
        )

        maximum_radiation = float(
            group["radiation_exposure_index"].max()
        )

        energy_stress = 100.0 - float(
            np.clip(minimum_energy, 0, 100)
        )

        memory_stress = float(
            np.clip(maximum_memory, 0, 100)
        )

        radiation_stress = float(
            np.clip(maximum_radiation, 0, 1)
        ) * 100.0

        results.append({
            "scenario": scenario_name,
            "minimum_energy_percent": minimum_energy,
            "maximum_memory_percent": maximum_memory,
            "maximum_radiation_index": maximum_radiation,
            "energy_stress_score": energy_stress,
            "memory_stress_score": memory_stress,
            "radiation_stress_score": radiation_stress,
            "final_energy_status": final_row.get(
                "energy_status",
                "UNKNOWN"
            ),
            "final_memory_status": final_row.get(
                "memory_status",
                "UNKNOWN"
            ),
            "final_radiation_status": final_row.get(
                "radiation_status",
                "UNKNOWN"
            )
        })

    return pd.DataFrame(results)


# ============================================================
# CLASSIFY DATA QUALITY AND CONFIDENCE
# ============================================================

def classify_data_confidence(data_quality):

    if not data_quality["available"]:

        return {
            "confidence_status": "INVALID",
            "decision_status": "HUMAN_REVIEW_REQUIRED",
            "quality_review_reason": (
                "Data quality summary is unavailable or invalid."
            )
        }

    completeness = data_quality["completeness"]
    freshness = data_quality["freshness"]

    if (
        not np.isfinite(completeness)
        or completeness < MINIMUM_DATA_COMPLETENESS
    ):

        return {
            "confidence_status": "LOW",
            "decision_status": "HUMAN_REVIEW_REQUIRED",
            "quality_review_reason": (
                "Data completeness is below the experimental threshold."
            )
        }

    if not np.isfinite(freshness):

        return {
            "confidence_status": "LOW",
            "decision_status": "HUMAN_REVIEW_REQUIRED",
            "quality_review_reason": (
                "Data freshness could not be established."
            )
        }

    if freshness < MINIMUM_DATA_FRESHNESS:

        return {
            "confidence_status": "LOW",
            "decision_status": "HUMAN_REVIEW_REQUIRED",
            "quality_review_reason": (
                "The fraction of recent records is below the experimental threshold."
            )
        }

    return {
        "confidence_status": "MEDIUM",
        "decision_status": "RESEARCH_SCORE_AVAILABLE",
        "quality_review_reason": (
            "Completeness and freshness satisfy experimental thresholds. "
            "Human review remains part of the decision process."
        )
    }


# ============================================================
# BUILD HYBRID RISK RESULTS
# ============================================================

def build_hybrid_results(
    resource_scores,
    cme_context,
    data_quality
):

    records = []

    confidence = classify_data_confidence(
        data_quality
    )

    for _, row in resource_scores.iterrows():

        scores = {
            "cme_context": cme_context[
                "cme_context_score"
            ],
            "energy_stress": row[
                "energy_stress_score"
            ],
            "memory_stress": row[
                "memory_stress_score"
            ],
            "radiation_stress": row[
                "radiation_stress_score"
            ]
        }

        risk_score = weighted_score(
            scores
        )

        confidence_status = confidence[
            "confidence_status"
        ]

        decision_status = confidence[
            "decision_status"
        ]

        if not np.isfinite(risk_score):

            risk_category = "INVALID"
            confidence_status = "INVALID"
            decision_status = "HUMAN_REVIEW_REQUIRED"

        elif risk_score < 30:

            risk_category = "LOW"

        elif risk_score < 60:

            risk_category = "MODERATE"

        elif risk_score < 80:

            risk_category = "HIGH"

        else:

            risk_category = "VERY_HIGH"

        records.append({
            "scenario": row["scenario"],

            "mean_cme_velocity_km_s":
                cme_context["mean_cme_velocity_km_s"],

            "maximum_cme_velocity_km_s":
                cme_context["maximum_cme_velocity_km_s"],

            "cme_context_score":
                scores["cme_context"],

            "energy_stress_score":
                scores["energy_stress"],

            "memory_stress_score":
                scores["memory_stress"],

            "radiation_stress_score":
                scores["radiation_stress"],

            "hybrid_risk_score":
                risk_score,

            "risk_category":
                risk_category,

            "data_completeness":
                data_quality["completeness"],

            "data_freshness":
                data_quality["freshness"],

            "total_records":
                data_quality["total_records"],

            "valid_records":
                data_quality["valid_records"],

            "recent_records":
                data_quality["recent_records"],

            "older_records":
                data_quality["older_records"],

            "data_quality_status":
                data_quality["status"],

            "confidence_status":
                confidence_status,

            "decision_status":
                decision_status,

            "quality_review_reason":
                confidence["quality_review_reason"],

            "final_energy_status":
                row["final_energy_status"],

            "final_memory_status":
                row["final_memory_status"],

            "final_radiation_status":
                row["final_radiation_status"]
        })

    return pd.DataFrame(records)


# ============================================================
# GENERATE RISK COMPARISON
# ============================================================

def create_comparison(results):

    comparison = results[
        [
            "scenario",
            "hybrid_risk_score",
            "risk_category",
            "data_completeness",
            "data_freshness",
            "confidence_status",
            "decision_status"
        ]
    ].copy()

    comparison = comparison.sort_values(
        "hybrid_risk_score",
        ascending=False,
        na_position="last"
    )

    return comparison


# ============================================================
# GENERATE PLOT
# ============================================================

def create_plot(results):

    score_columns = [
        "cme_context_score",
        "energy_stress_score",
        "memory_stress_score",
        "radiation_stress_score"
    ]

    figure, axes = plt.subplots(
        1,
        2,
        figsize=(14, 6)
    )

    scenarios = results["scenario"].tolist()

    axes[0].bar(
        scenarios,
        results["hybrid_risk_score"]
    )

    axes[0].set_title(
        "Hybrid Risk Score by Scenario"
    )

    axes[0].set_ylabel(
        "Experimental Risk Score (0-100)"
    )

    axes[0].set_ylim(0, 100)

    axes[0].grid(
        axis="y",
        alpha=0.3
    )

    component_data = results[
        score_columns
    ].copy()

    component_data.index = scenarios

    component_data.plot(
        kind="bar",
        ax=axes[1]
    )

    axes[1].set_title(
        "Risk Component Comparison"
    )

    axes[1].set_ylabel(
        "Component Score (0-100)"
    )

    axes[1].set_ylim(0, 100)

    axes[1].set_xlabel(
        "Scenario"
    )

    axes[1].tick_params(
        axis="x",
        rotation=0
    )

    axes[1].legend(
        [
            "CME Context",
            "Energy Stress",
            "Memory Stress",
            "Radiation Stress"
        ],
        fontsize=8
    )

    axes[1].grid(
        axis="y",
        alpha=0.3
    )

    figure.suptitle(
        "SolarGuard - Day 39 Hybrid Risk Assessment",
        fontsize=14
    )

    figure.tight_layout()

    figure.savefig(
        PLOT_FILE,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(figure)


# ============================================================
# GENERATE SCIENTIFIC REPORT
# ============================================================

def generate_report(
    dbm,
    results,
    data_quality
):

    with open(
        REPORT_FILE,
        "w",
        encoding="utf-8"
    ) as report:

        report.write(
            "SOLARGUARD - DAY 39\n"
        )

        report.write(
            "HYBRID RISK ASSESSMENT\n"
        )

        report.write(
            "=" * 65 + "\n\n"
        )

        report.write("DBM CONTEXT\n")
        report.write("-" * 40 + "\n")

        report.write(
            f"DBM records: {len(dbm)}\n"
        )

        report.write(
            f"Mean CME velocity: "
            f"{dbm['velocity_km_s'].mean():.2f} km/s\n"
        )

        report.write(
            f"Maximum CME velocity: "
            f"{dbm['velocity_km_s'].max():.2f} km/s\n\n"
        )

        report.write("DATA QUALITY\n")
        report.write("-" * 40 + "\n")

        report.write(
            f"Quality source status: {data_quality['status']}\n"
        )

        report.write(
            f"Completeness: {data_quality['completeness']}\n"
        )

        report.write(
            f"Freshness: {data_quality['freshness']}\n"
        )

        report.write(
            f"Total records: {data_quality['total_records']}\n"
        )

        report.write(
            f"Valid records: {data_quality['valid_records']}\n"
        )

        report.write(
            f"Recent records: {data_quality['recent_records']}\n"
        )

        report.write(
            f"Older records: {data_quality['older_records']}\n"
        )

        report.write(
            f"Minimum completeness threshold: "
            f"{MINIMUM_DATA_COMPLETENESS:.2f}\n"
        )

        report.write(
            f"Minimum freshness threshold: "
            f"{MINIMUM_DATA_FRESHNESS:.2f}\n\n"
        )

        report.write("SCENARIO RESULTS\n")
        report.write("-" * 40 + "\n")

        for _, row in results.iterrows():

            report.write(
                f"\nScenario: {row['scenario']}\n"
            )

            report.write(
                f"Hybrid risk score: "
                f"{row['hybrid_risk_score']:.2f}\n"
            )

            report.write(
                f"Risk category: {row['risk_category']}\n"
            )

            report.write(
                f"Data completeness: "
                f"{row['data_completeness']}\n"
            )

            report.write(
                f"Data freshness: "
                f"{row['data_freshness']}\n"
            )

            report.write(
                f"Confidence status: "
                f"{row['confidence_status']}\n"
            )

            report.write(
                f"Decision status: "
                f"{row['decision_status']}\n"
            )

            report.write(
                f"Review reason: "
                f"{row['quality_review_reason']}\n"
            )

        report.write("\nMODEL WEIGHTS\n")
        report.write("-" * 40 + "\n")

        for name, weight in WEIGHTS.items():

            report.write(
                f"{name}: {weight:.2f}\n"
            )

        report.write("\nSCIENTIFIC LIMITATIONS\n")
        report.write("-" * 40 + "\n")

        report.write(
            "1. Risk weights are experimental assumptions.\n"
        )

        report.write(
            "2. The risk score is not a calibrated probability.\n"
        )

        report.write(
            "3. The CME context score uses a simplified velocity reference scale.\n"
        )

        report.write(
            "4. DBM and resource scenarios are not assumed to describe "
            "the same observed real-world event.\n"
        )

        report.write(
            "5. Data completeness and data freshness are separate measures.\n"
        )

        report.write(
            "6. Low data freshness requires human review.\n"
        )

        report.write(
            "7. The system does not autonomously control a real spacecraft.\n"
        )


# ============================================================
# MAIN EXECUTION
# ============================================================

def main():

    print("Starting Day 39 Hybrid Risk Assessment...")

    dbm = load_dbm_data()

    resources = load_resource_data()

    data_quality = load_data_quality()

    cme_context = calculate_cme_context(
        dbm
    )

    resource_scores = calculate_resource_scores(
        resources
    )

    results = build_hybrid_results(
        resource_scores,
        cme_context,
        data_quality
    )

    comparison = create_comparison(
        results
    )

    results.to_csv(
        RESULTS_FILE,
        index=False
    )

    comparison.to_csv(
        COMPARISON_FILE,
        index=False
    )

    create_plot(
        results
    )

    generate_report(
        dbm,
        results,
        data_quality
    )

    print("\nDay 39 completed successfully.")

    print("\nData quality assessment:")

    print(
        f"Completeness: {data_quality['completeness']}"
    )

    print(
        f"Freshness: {data_quality['freshness']}"
    )

    print(
        f"Quality status: {data_quality['status']}"
    )

    print("\nHybrid Risk Results:")

    print(
        results.to_string(index=False)
    )

    print("\nGenerated files:")

    print(RESULTS_FILE)
    print(COMPARISON_FILE)
    print(PLOT_FILE)
    print(REPORT_FILE)


if __name__ == "__main__":
    main()