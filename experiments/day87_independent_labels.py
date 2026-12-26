import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

# ============================================================
# DAY 87 - INDEPENDENT SPACE WEATHER LABELS
# PART 1 OF 2
# File: day87_independent_labels.py
# ============================================================

from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
import numpy as np


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

NOAA_FILE = (
    OUTPUT_DIR / "day29_noaa_unified_data_2.csv"
)

LABEL_INPUT_FILE = (
    OUTPUT_DIR / "day87_independent_labels_input_2.csv"
)

LABELED_DATA_FILE = (
    OUTPUT_DIR / "day87_independently_labeled_data_2.csv"
)

LABEL_AUDIT_FILE = (
    OUTPUT_DIR / "day87_label_audit_2.csv"
)

SUMMARY_FILE = (
    OUTPUT_DIR / "day87_label_summary_2.csv"
)

REPORT_FILE = (
    OUTPUT_DIR / "day87_independent_labels_report_2.txt"
)

VALID_CLASSES = {
    "QUIET",
    "MODERATE",
    "ELEVATED"
}

REQUIRED_LABEL_COLUMNS = [
    "start_time_utc",
    "end_time_utc",
    "label",
    "label_source",
    "label_reference",
    "reviewer"
]


# ============================================================
# 2. GENERAL HELPERS
# ============================================================

def load_csv(path):

    if not path.exists():
        return None

    try:
        return pd.read_csv(path)
    except Exception as error:
        print(f"Could not read {path.name}: {error}")
        return None


def write_empty_label_template():

    template = pd.DataFrame(
        columns=REQUIRED_LABEL_COLUMNS
    )

    template.to_csv(
        LABEL_INPUT_FILE,
        index=False
    )

    print(
        "An empty independent-label template was created."
    )

    print(
        f"Complete the template: {LABEL_INPUT_FILE}"
    )


def parse_utc(series):

    return pd.to_datetime(
        series,
        errors="coerce",
        utc=True
    )


def normalize_label(value):

    if pd.isna(value):
        return None

    normalized = str(value).strip().upper()

    if normalized in VALID_CLASSES:
        return normalized

    return None


# ============================================================
# 3. LOAD AND PREPARE NOAA OBSERVATIONS
# ============================================================

def prepare_noaa_data():

    dataframe = load_csv(NOAA_FILE)

    if dataframe is None:
        raise FileNotFoundError(
            f"Required NOAA file not found: {NOAA_FILE}"
        )

    required_columns = [
        "time_tag",
        "speed",
        "bz_gsm"
    ]

    missing = [
        column
        for column in required_columns
        if column not in dataframe.columns
    ]

    if missing:
        raise ValueError(
            f"NOAA file is missing columns: {missing}"
        )

    prepared = dataframe.copy()

    prepared["timestamp_utc"] = parse_utc(
        prepared["time_tag"]
    )

    prepared["speed"] = pd.to_numeric(
        prepared["speed"],
        errors="coerce"
    )

    prepared["bz_gsm"] = pd.to_numeric(
        prepared["bz_gsm"],
        errors="coerce"
    )

    prepared = prepared.dropna(
        subset=[
            "timestamp_utc",
            "speed",
            "bz_gsm"
        ]
    )

    prepared = prepared[
        prepared["speed"].between(0, 3000)
        & prepared["bz_gsm"].between(-100, 100)
    ]

    prepared = prepared.sort_values(
        "timestamp_utc"
    )

    prepared = prepared.drop_duplicates(
        subset=["timestamp_utc"]
    )

    prepared = prepared.reset_index(drop=True)

    if prepared.empty:
        raise ValueError(
            "No valid NOAA observations are available."
        )

    return prepared


# ============================================================
# 4. LOAD INDEPENDENT LABELS
# ============================================================

def load_independent_labels():

    if not LABEL_INPUT_FILE.exists():

        write_empty_label_template()

        return None

    labels = load_csv(LABEL_INPUT_FILE)

    if labels is None:
        raise ValueError(
            "The independent-label file could not be read."
        )

    missing = [
        column
        for column in REQUIRED_LABEL_COLUMNS
        if column not in labels.columns
    ]

    if missing:
        raise ValueError(
            f"Label file is missing columns: {missing}"
        )

    if labels.empty:
        print(
            "The independent-label template is empty."
        )
        return labels

    labels = labels.copy()

    labels["start_time_utc"] = parse_utc(
        labels["start_time_utc"]
    )

    labels["end_time_utc"] = parse_utc(
        labels["end_time_utc"]
    )

    labels["label"] = labels["label"].apply(
        normalize_label
    )

    for column in [
        "label_source",
        "label_reference",
        "reviewer"
    ]:

        labels[column] = (
            labels[column]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    return labels


# ============================================================
# 5. AUDIT LABEL RECORDS
# ============================================================

def audit_label_records(labels):

    if labels is None or labels.empty:

        return pd.DataFrame(
            columns=[
                "label_row",
                "valid_interval",
                "valid_class",
                "source_documented",
                "reference_documented",
                "reviewer_documented",
                "audit_status"
            ]
        )

    records = []

    for index, row in labels.iterrows():

        valid_interval = (
            pd.notna(row["start_time_utc"])
            and pd.notna(row["end_time_utc"])
            and row["start_time_utc"] < row["end_time_utc"]
        )

        valid_class = (
            row["label"] in VALID_CLASSES
        )

        source_documented = bool(
            row["label_source"]
        )

        reference_documented = bool(
            row["label_reference"]
        )

        reviewer_documented = bool(
            row["reviewer"]
        )

        checks = [
            valid_interval,
            valid_class,
            source_documented,
            reference_documented,
            reviewer_documented
        ]

        if all(checks):
            status = "VALID"
        else:
            status = "REQUIRES_REVIEW"

        records.append({
            "label_row": index,
            "valid_interval": valid_interval,
            "valid_class": valid_class,
            "source_documented": source_documented,
            "reference_documented": reference_documented,
            "reviewer_documented": reviewer_documented,
            "audit_status": status
        })

    return pd.DataFrame(records)


# ============================================================
# 6. DETECT OVERLAPPING LABEL INTERVALS
# ============================================================

def detect_overlapping_intervals(labels):

    if labels is None or labels.empty:
        return []

    valid = labels.dropna(
        subset=[
            "start_time_utc",
            "end_time_utc"
        ]
    ).sort_values(
        "start_time_utc"
    )

    overlaps = []

    previous_end = None
    previous_index = None

    for index, row in valid.iterrows():

        start = row["start_time_utc"]
        end = row["end_time_utc"]

        if previous_end is not None and start < previous_end:

            overlaps.append({
                "current_row": index,
                "previous_row": previous_index,
                "overlap_detected": True
            })

        if previous_end is None or end > previous_end:
            previous_end = end
            previous_index = index

    return overlaps


# ============================================================
# 7. PREPARE VALID LABEL INTERVALS
# ============================================================

def get_valid_labels(labels, audit):

    if labels is None or labels.empty:
        return pd.DataFrame()

    if audit.empty:
        return pd.DataFrame()

    valid_indices = audit.loc[
        audit["audit_status"] == "VALID",
        "label_row"
    ].tolist()

    valid_labels = labels.loc[
        valid_indices
    ].copy()

    return valid_labels.reset_index(drop=True)


# ============================================================
# 8. ASSIGN LABELS TO OBSERVATIONS
# ============================================================

def assign_independent_labels(noaa, labels):

    if labels is None or labels.empty:

        result = noaa.copy()
        result["independent_label"] = None
        result["label_reference"] = None
        result["label_source"] = None

        return result

    records = []

    for _, observation in noaa.iterrows():

        timestamp = observation["timestamp_utc"]

        matches = labels[
            (labels["start_time_utc"] <= timestamp)
            & (timestamp < labels["end_time_utc"])
        ]

        if len(matches) == 1:

            selected = matches.iloc[0]

            assigned_label = selected["label"]
            reference = selected["label_reference"]
            source = selected["label_source"]

        elif len(matches) > 1:

            assigned_label = None
            reference = None
            source = None

        else:

            assigned_label = None
            reference = None
            source = None

        record = observation.to_dict()

        record["independent_label"] = assigned_label
        record["label_reference"] = reference
        record["label_source"] = source

        records.append(record)

    return pd.DataFrame(records)

# ============================================================
# DAY 87 - INDEPENDENT SPACE WEATHER LABELS
# PART 2 OF 2
# Continue directly after Part 1
# ============================================================

# ============================================================
# 9. CREATE LABEL COVERAGE SUMMARY
# ============================================================

def create_label_summary(labeled_data):

    total_observations = len(labeled_data)

    labeled_observations = int(
        labeled_data["independent_label"].notna().sum()
    )

    if total_observations > 0:
        coverage_percentage = (
            labeled_observations
            / total_observations
            * 100
        )
    else:
        coverage_percentage = 0.0

    records = [
        {
            "metric": "total_observations",
            "value": total_observations
        },
        {
            "metric": "independently_labeled_observations",
            "value": labeled_observations
        },
        {
            "metric": "unlabeled_observations",
            "value": (
                total_observations
                - labeled_observations
            )
        },
        {
            "metric": "label_coverage_percentage",
            "value": coverage_percentage
        }
    ]

    for label in sorted(VALID_CLASSES):

        count = int(
            (
                labeled_data["independent_label"]
                == label
            ).sum()
        )

        records.append({
            "metric": f"class_count_{label.lower()}",
            "value": count
        })

    return pd.DataFrame(records)


# ============================================================
# 10. CREATE LABEL DISTRIBUTION
# ============================================================

def create_label_distribution(labeled_data):

    available = labeled_data[
        labeled_data["independent_label"].notna()
    ]

    if available.empty:

        return pd.DataFrame(
            columns=["label", "observation_count"]
        )

    distribution = (
        available["independent_label"]
        .value_counts()
        .rename_axis("label")
        .reset_index(name="observation_count")
    )

    return distribution


# ============================================================
# 11. GENERATE SCIENTIFIC REPORT
# ============================================================

def generate_report(
    noaa,
    labels,
    audit,
    overlaps,
    labeled_data,
    summary
):

    total_observations = len(noaa)

    labeled_count = int(
        labeled_data["independent_label"].notna().sum()
    )

    coverage = (
        labeled_count / total_observations * 100
        if total_observations > 0
        else 0.0
    )

    valid_label_count = (
        len(labels)
        if labels is not None
        else 0
    )

    valid_audit_count = (
        int(
            (audit["audit_status"] == "VALID").sum()
        )
        if not audit.empty
        else 0
    )

    lines = []

    lines.append("SOLARGUARD - INDEPENDENT SPACE WEATHER LABELS")
    lines.append("=" * 65)

    lines.append(
        f"Generated UTC: "
        f"{datetime.now(timezone.utc).isoformat()}"
    )

    lines.append("")

    lines.append("1. NOAA OBSERVATION DATA")
    lines.append("-" * 65)

    lines.append(
        f"Valid observations: {total_observations}"
    )

    if not noaa.empty:

        lines.append(
            f"First observation: "
            f"{noaa['timestamp_utc'].min()}"
        )

        lines.append(
            f"Last observation: "
            f"{noaa['timestamp_utc'].max()}"
        )

    lines.append("")
    lines.append("2. INDEPENDENT LABEL INPUT")
    lines.append("-" * 65)

    lines.append(
        f"Label records loaded: {valid_label_count}"
    )

    lines.append(
        f"Records passing basic audit: {valid_audit_count}"
    )

    lines.append(
        f"Overlapping intervals detected: {len(overlaps)}"
    )

    lines.append("")
    lines.append("3. LABEL COVERAGE")
    lines.append("-" * 65)

    lines.append(
        f"Labeled observations: {labeled_count}"
    )

    lines.append(
        f"Unlabeled observations: "
        f"{total_observations - labeled_count}"
    )

    lines.append(
        f"Independent label coverage: {coverage:.2f}%"
    )

    lines.append("")
    lines.append("4. CLASS DISTRIBUTION")
    lines.append("-" * 65)

    distribution = create_label_distribution(
        labeled_data
    )

    if distribution.empty:

        lines.append(
            "No independently labeled observations are available."
        )

    else:

        for _, row in distribution.iterrows():

            lines.append(
                f"{row['label']}: "
                f"{row['observation_count']}"
            )

    lines.append("")
    lines.append("5. SCIENTIFIC INTERPRETATION")
    lines.append("-" * 65)

    if labeled_count == 0:

        lines.append(
            "Independent evaluation is NOT AVAILABLE."
        )

        lines.append(
            "The label input template must be completed "
            "using documented independent sources."
        )

    elif coverage < 50:

        lines.append(
            "Independent labels cover less than half "
            "of the available observations."
        )

        lines.append(
            "Results should be treated as preliminary."
        )

    else:

        lines.append(
            "Independent labels are available for part "
            "of the observation dataset."
        )

        lines.append(
            "Coverage alone does not establish label quality."
        )

    lines.append("")
    lines.append("6. IMPORTANT LIMITATIONS")
    lines.append("-" * 65)

    limitations = [
        "Labels must come from documented independent sources.",
        "The label source and reference must be recorded.",
        "QUIET, MODERATE and ELEVATED are project classes.",
        "These class names are not automatically official NOAA categories.",
        "Overlapping intervals are not assigned to observations.",
        "Unlabeled observations must not be treated as QUIET.",
        "Independent labels do not automatically prove CNN accuracy.",
        "Training and test separation must remain chronological.",
        "Label quality requires scientific review."
    ]

    lines.extend(
        f"- {item}" for item in limitations
    )

    lines.append("")
    lines.append("END OF REPORT")

    with open(
        REPORT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        file.write("\n".join(lines))


# ============================================================
# 12. MAIN EXECUTION
# ============================================================

def main():

    print("=" * 65)
    print("SOLARGUARD - DAY 87")
    print("INDEPENDENT SPACE WEATHER LABELS")
    print("=" * 65)

    print("\nLoading NOAA observations...")

    noaa = prepare_noaa_data()

    print(
        f"Loaded {len(noaa)} valid observations."
    )

    print("\nLoading independent label records...")

    labels = load_independent_labels()

    if labels is None:
        labels = pd.DataFrame(
            columns=REQUIRED_LABEL_COLUMNS
        )

    print(
        f"Loaded {len(labels)} label records."
    )

    print("\nAuditing label records...")

    audit = audit_label_records(labels)

    overlaps = detect_overlapping_intervals(
        labels
    )

    valid_labels = get_valid_labels(
        labels,
        audit
    )

    print(
        f"Valid label records: {len(valid_labels)}"
    )

    print(
        f"Overlapping intervals: {len(overlaps)}"
    )

    print("\nAssigning independent labels...")

    labeled_data = assign_independent_labels(
        noaa,
        valid_labels
    )

    summary = create_label_summary(
        labeled_data
    )

    distribution = create_label_distribution(
        labeled_data
    )

    print("\nSaving outputs...")

    labeled_data.to_csv(
        LABELED_DATA_FILE,
        index=False
    )

    audit.to_csv(
        LABEL_AUDIT_FILE,
        index=False
    )

    summary.to_csv(
        SUMMARY_FILE,
        index=False
    )

    generate_report(
        noaa,
        valid_labels,
        audit,
        overlaps,
        labeled_data,
        summary
    )

    print("\nLABEL SUMMARY")
    print("-" * 65)

    print(
        summary.to_string(index=False)
    )

    print("\nLABEL DISTRIBUTION")
    print("-" * 65)

    if distribution.empty:
        print("No independent labels are currently available.")
    else:
        print(
            distribution.to_string(index=False)
        )

    print("\nOUTPUT FILES")
    print("-" * 65)

    print(LABEL_INPUT_FILE)
    print(LABELED_DATA_FILE)
    print(LABEL_AUDIT_FILE)
    print(SUMMARY_FILE)
    print(REPORT_FILE)

    print("\nDay 87 processing completed.")
    print("Review the independent-label report.")


if __name__ == "__main__":
    main()
