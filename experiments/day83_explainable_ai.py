import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

# ============================================================
# DAY 83 — EXPLAINABLE AI INTEGRATION
# PART 1 OF 2
# Continue with Part 2 in the same Python file.
# ============================================================

from pathlib import Path
from datetime import datetime, timezone
import json

import pandas as pd


# ------------------------------------------------------------
# 1. Configuration
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

RISK_FILE = OUTPUT_DIR / "day39_hybrid_risk_results_2.csv"
GATE_FILE = OUTPUT_DIR / "day49_decision_gate_results_2.csv"
VALIDATION_FILE = OUTPUT_DIR / "day30_validation_results_2.csv"

EXPLANATION_FILE = OUTPUT_DIR / "day83_explanations_2.csv"
REPORT_FILE = OUTPUT_DIR / "day83_explainable_ai_report_2.txt"


# ------------------------------------------------------------
# 2. Safe data loading
# ------------------------------------------------------------

def load_csv(path):
    if not path.exists():
        return None

    try:
        return pd.read_csv(path)
    except Exception:
        return None


def find_column(dataframe, candidates):
    if dataframe is None:
        return None

    for candidate in candidates:
        if candidate in dataframe.columns:
            return candidate

    return None


# ------------------------------------------------------------
# 3. Data quality assessment
# ------------------------------------------------------------

def assess_data_quality(dataframe):
    if dataframe is None:
        return {
            "status": "UNAVAILABLE",
            "valid_percentage": None,
            "explanation": "Validation data is unavailable."
        }

    valid_column = find_column(
        dataframe,
        [
            "valid_record",
            "is_valid",
            "valid"
        ]
    )

    if valid_column is None:
        return {
            "status": "UNKNOWN",
            "valid_percentage": None,
            "explanation": (
                "No recognized validity column was found."
            )
        }

    values = dataframe[valid_column]

    if values.dtype == bool:
        valid_values = values
    else:
        normalized = values.astype(str).str.lower().str.strip()
        valid_values = normalized.isin(
            ["true", "1", "yes", "valid"]
        )

    if len(valid_values) == 0:
        return {
            "status": "UNKNOWN",
            "valid_percentage": None,
            "explanation": "The validation dataset is empty."
        }

    percentage = float(valid_values.mean() * 100)

    if percentage >= 95:
        status = "HIGH_COMPLETENESS"
    elif percentage >= 80:
        status = "MODERATE_COMPLETENESS"
    else:
        status = "LOW_COMPLETENESS"

    return {
        "status": status,
        "valid_percentage": percentage,
        "explanation": (
            f"{percentage:.2f}% of records passed the "
            "prototype validity checks."
        )
    }


# ------------------------------------------------------------
# 4. Risk component extraction
# ------------------------------------------------------------

RISK_COMPONENTS = {
    "CME Context": [
        "cme_context_score",
        "cme_score"
    ],
    "Energy Stress": [
        "energy_stress",
        "energy_stress_score"
    ],
    "Memory Stress": [
        "memory_stress",
        "memory_stress_score"
    ],
    "Radiation Stress": [
        "radiation_stress",
        "radiation_stress_score"
    ]
}


def extract_risk_components(dataframe):
    if dataframe is None or dataframe.empty:
        return {}

    result = {}

    for label, candidates in RISK_COMPONENTS.items():
        column = find_column(
            dataframe,
            candidates
        )

        if column is None:
            continue

        value = pd.to_numeric(
            dataframe[column],
            errors="coerce"
        ).dropna()

        if value.empty:
            continue

        result[label] = float(value.iloc[-1])

    return result


# ------------------------------------------------------------
# 5. Risk score extraction
# ------------------------------------------------------------

def extract_risk_score(dataframe):
    column = find_column(
        dataframe,
        [
            "risk_score",
            "hybrid_risk_score",
            "combined_risk_score"
        ]
    )

    if dataframe is None or column is None:
        return None

    values = pd.to_numeric(
        dataframe[column],
        errors="coerce"
    ).dropna()

    if values.empty:
        return None

    return float(values.iloc[-1])


# ============================================================
# END OF PART 1
# Paste Part 2 directly below this line.
# ============================================================

# ============================================================
# DAY 83 — EXPLAINABLE AI INTEGRATION
# PART 2 OF 2
# Continues directly after Part 1.
# ============================================================

# ------------------------------------------------------------
# 6. Confidence Gate explanation
# ------------------------------------------------------------

def explain_confidence_gate(dataframe):
    if dataframe is None or dataframe.empty:
        return {
            "confidence": "UNKNOWN",
            "action": "UNKNOWN",
            "explanation": (
                "No Confidence Gate records are available."
            )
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

    latest = dataframe.iloc[-1]

    confidence = (
        str(latest[confidence_column]).upper()
        if confidence_column
        else "UNKNOWN"
    )

    action = (
        str(latest[action_column]).upper()
        if action_column
        else "UNKNOWN"
    )

    explanations = {
        "HIGH": (
            "The available evidence passed the prototype "
            "sufficiency checks."
        ),
        "MEDIUM": (
            "The evidence is usable but retains limitations "
            "or uncertainty."
        ),
        "LOW": (
            "The available evidence is insufficient for a "
            "strong automated recommendation."
        ),
        "INVALID": (
            "The input evidence failed the required validity checks."
        )
    }

    explanation = explanations.get(
        confidence,
        "The confidence category could not be interpreted."
    )

    if confidence in ["LOW", "INVALID"]:
        explanation += " Human review should be required."

    return {
        "confidence": confidence,
        "action": action,
        "explanation": explanation
    }


# ------------------------------------------------------------
# 7. Generate explanations
# ------------------------------------------------------------

def generate_explanations():
    risk_data = load_csv(RISK_FILE)
    gate_data = load_csv(GATE_FILE)
    validation_data = load_csv(VALIDATION_FILE)

    quality = assess_data_quality(
        validation_data
    )

    components = extract_risk_components(
        risk_data
    )

    risk_score = extract_risk_score(
        risk_data
    )

    gate = explain_confidence_gate(
        gate_data
    )

    explanations = []

    explanations.append({
        "topic": "Data Quality",
        "status": quality["status"],
        "value": quality["valid_percentage"],
        "explanation": quality["explanation"]
    })

    for name, value in components.items():
        explanations.append({
            "topic": name,
            "status": "AVAILABLE",
            "value": value,
            "explanation": (
                f"The latest available value for {name} "
                f"is {value:.3f}. This is a prototype model component."
            )
        })

    explanations.append({
        "topic": "Overall Risk Score",
        "status": (
            "AVAILABLE"
            if risk_score is not None
            else "UNAVAILABLE"
        ),
        "value": risk_score,
        "explanation": (
            f"The latest available risk score is {risk_score:.3f}."
            if risk_score is not None
            else "No recognized risk score was found."
        )
    })

    explanations.append({
        "topic": "Confidence Gate",
        "status": gate["confidence"],
        "value": gate["action"],
        "explanation": gate["explanation"]
    })

    return explanations, quality, gate, components, risk_score


# ------------------------------------------------------------
# 8. Generate report
# ------------------------------------------------------------

def generate_report(
    explanations,
    quality,
    gate,
    components,
    risk_score
):
    lines = [
        "SOLARGUARD EXPLAINABLE AI REPORT",
        "=" * 55,
        f"Created UTC: {datetime.now(timezone.utc).isoformat()}",
        "",
        "DATA QUALITY",
        "-" * 55,
        quality["explanation"],
        "",
        "RISK COMPONENTS",
        "-" * 55
    ]

    if components:
        for name, value in components.items():
            lines.append(f"{name}: {value:.3f}")
    else:
        lines.append("No recognized risk components were available.")

    lines.extend([
        "",
        "OVERALL RISK",
        "-" * 55,
        (
            f"Risk score: {risk_score:.3f}"
            if risk_score is not None
            else "Risk score unavailable."
        ),
        "",
        "CONFIDENCE GATE",
        "-" * 55,
        f"Confidence: {gate['confidence']}",
        f"Action: {gate['action']}",
        gate["explanation"],
        "",
        "SCIENTIFIC LIMITATIONS",
        "-" * 55,
        "1. Component values are taken from existing prototype outputs.",
        "2. Risk scores are not calibrated event probabilities.",
        "3. Confidence labels describe evidence sufficiency.",
        "4. The digital twin represents a hypothetical spacecraft.",
        "5. The explanations do not establish causal relationships.",
        "6. The system does not control real spacecraft.",
        "",
        "EXPLANATION RECORDS",
        "-" * 55
    ])

    for item in explanations:
        lines.append(
            f"{item['topic']}: {item['explanation']}"
        )

    REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


# ------------------------------------------------------------
# 9. Main pipeline
# ------------------------------------------------------------

def main():
    print("Starting Day 83 explainable AI pipeline.")

    (
        explanations,
        quality,
        gate,
        components,
        risk_score
    ) = generate_explanations()

    explanation_dataframe = pd.DataFrame(
        explanations
    )

    explanation_dataframe.to_csv(
        EXPLANATION_FILE,
        index=False
    )

    generate_report(
        explanations,
        quality,
        gate,
        components,
        risk_score
    )

    print("\nDay 83 completed.")
    print(f"Explanations: {EXPLANATION_FILE}")
    print(f"Report: {REPORT_FILE}")


if __name__ == "__main__":
    main()


# ============================================================
# END OF DAY 83
# ============================================================

