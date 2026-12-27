import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

# ============================================================
# DAY 81 — LLM ASSISTANT ARCHITECTURE
# PART 1 OF 2
# Continue with Part 2 in the same Python file.
# ============================================================

from pathlib import Path
from datetime import datetime, timezone
import json
import re

import pandas as pd


# ------------------------------------------------------------
# 1. Configuration
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

CONTEXT_FILE = OUTPUT_DIR / "day81_llm_context_2.json"
STATUS_FILE = OUTPUT_DIR / "day81_llm_source_status_2.csv"
REPORT_FILE = OUTPUT_DIR / "day81_llm_architecture_report_2.txt"

SOURCE_FILES = {
    "space_weather": OUTPUT_DIR / "day29_noaa_unified_data_2.csv",
    "validation": OUTPUT_DIR / "day30_validation_results_2.csv",
    "cme": OUTPUT_DIR / "day36_integrated_dbm_results_2.csv",
    "digital_twin": OUTPUT_DIR / "day38_resource_simulation_2.csv",
    "risk": OUTPUT_DIR / "day39_hybrid_risk_results_2.csv",
    "confidence": OUTPUT_DIR / "day49_decision_gate_results_2.csv",
    "history": OUTPUT_DIR / "day49_decision_history_2.csv"
}

MAX_CONTEXT_ROWS = 30


# ------------------------------------------------------------
# 2. Source loading
# ------------------------------------------------------------

def load_source(name, path):
    result = {
        "source": name,
        "file": path.name,
        "available": False,
        "readable": False,
        "row_count": 0,
        "columns": [],
        "data": None,
        "error": None
    }

    if not path.exists():
        result["error"] = "File not found."
        return result

    result["available"] = True

    try:
        dataframe = pd.read_csv(path)

        result["readable"] = True
        result["row_count"] = len(dataframe)
        result["columns"] = list(dataframe.columns)
        result["data"] = dataframe.tail(
            MAX_CONTEXT_ROWS
        ).copy()

    except Exception as exc:
        result["error"] = str(exc)

    return result


# ------------------------------------------------------------
# 3. Source inventory
# ------------------------------------------------------------

def inspect_sources():
    sources = {}

    for name, path in SOURCE_FILES.items():
        sources[name] = load_source(name, path)

    return sources


# ------------------------------------------------------------
# 4. Safe dataframe serialization
# ------------------------------------------------------------

def dataframe_to_records(dataframe):
    if dataframe is None:
        return []

    safe_dataframe = dataframe.copy()

    safe_dataframe = safe_dataframe.replace(
        [float("inf"), float("-inf")],
        None
    )

    safe_dataframe = safe_dataframe.astype(object)
    safe_dataframe = safe_dataframe.where(
        pd.notna(safe_dataframe),
        None
    )

    return safe_dataframe.to_dict(orient="records")


# ------------------------------------------------------------
# 5. Domain detection
# ------------------------------------------------------------

DOMAIN_KEYWORDS = {
    "space_weather": [
        "solar wind",
        "solar wind speed",
        "imf",
        "bz",
        "space weather",
        "kp"
    ],
    "cme": [
        "cme",
        "coronal mass ejection",
        "drag-based model",
        "propagation",
        "velocity"
    ],
    "digital_twin": [
        "digital twin",
        "spacecraft",
        "battery",
        "energy",
        "memory",
        "radiation",
        "thermal"
    ],
    "risk": [
        "risk",
        "risk score",
        "hybrid risk",
        "scenario"
    ],
    "confidence": [
        "confidence gate",
        "confidence",
        "decision",
        "recommendation",
        "human review"
    ],
    "general": [
        "solarguard",
        "system",
        "model",
        "experiment",
        "results"
    ]
}


def detect_domains(question):
    normalized = question.lower()
    detected = []

    for domain, keywords in DOMAIN_KEYWORDS.items():
        if any(keyword in normalized for keyword in keywords):
            detected.append(domain)

    if not detected:
        detected.append("general")

    return detected


# ------------------------------------------------------------
# 6. Numeric summary helper
# ------------------------------------------------------------

def numeric_summary(dataframe):
    if dataframe is None or dataframe.empty:
        return {}

    numeric = dataframe.select_dtypes(
        include="number"
    )

    if numeric.empty:
        return {}

    summary = {}

    for column in numeric.columns:
        series = numeric[column].dropna()

        if series.empty:
            continue

        summary[column] = {
            "mean": float(series.mean()),
            "minimum": float(series.min()),
            "maximum": float(series.max()),
            "latest": float(series.iloc[-1])
        }

    return summary


# ============================================================
# END OF PART 1
# Paste Part 2 directly below this line.
# ============================================================

# ============================================================
# DAY 81 — LLM ASSISTANT ARCHITECTURE
# PART 2 OF 2
# Continues directly after Part 1.
# ============================================================

# ------------------------------------------------------------
# 7. Build scientific context
# ------------------------------------------------------------

def build_scientific_context(sources):
    context = {
        "system": "SolarGuard",
        "created_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "prototype_status": "Research prototype",
        "operational_control": False,
        "sources": {},
        "limitations": [
            "The spacecraft profile is hypothetical.",
            "The digital twin is simulation-based.",
            "DBM outputs depend on simplified assumptions.",
            "Risk scores are prototype metrics.",
            "Confidence labels represent evidence sufficiency.",
            "No real spacecraft control is performed.",
            "Unavailable measurements must not be invented."
        ]
    }

    for name, source in sources.items():
        if not source["readable"]:
            context["sources"][name] = {
                "available": source["available"],
                "readable": False,
                "error": source["error"]
            }
            continue

        dataframe = source["data"]

        context["sources"][name] = {
            "available": True,
            "readable": True,
            "row_count": source["row_count"],
            "columns": source["columns"],
            "recent_records": dataframe_to_records(
                dataframe
            ),
            "numeric_summary": numeric_summary(
                dataframe
            )
        }

    return context


# ------------------------------------------------------------
# 8. Context selection
# ------------------------------------------------------------

def select_context(context, domains):
    selected = {
        "system": context["system"],
        "created_utc": context["created_utc"],
        "prototype_status": context["prototype_status"],
        "operational_control": False,
        "sources": {},
        "limitations": context["limitations"]
    }

    for domain in domains:
        if domain in context["sources"]:
            selected["sources"][domain] = (
                context["sources"][domain]
            )

    if "general" in domains:
        selected["sources"] = context["sources"]

    return selected


# ------------------------------------------------------------
# 9. Question validation
# ------------------------------------------------------------

def validate_question(question):
    if not isinstance(question, str):
        return False, "Question must be text."

    cleaned = question.strip()

    if not cleaned:
        return False, "Question is empty."

    if len(cleaned) > 2000:
        return False, "Question exceeds the 2000-character limit."

    return True, cleaned


# ------------------------------------------------------------
# 10. Create assistant request package
# ------------------------------------------------------------

def create_assistant_package(question, context):
    valid, result = validate_question(question)

    if not valid:
        return {
            "status": "INVALID_QUESTION",
            "message": result
        }

    domains = detect_domains(result)
    selected_context = select_context(
        context,
        domains
    )

    return {
        "status": "READY_FOR_LLM",
        "question": result,
        "detected_domains": domains,
        "system_instructions": [
            "Answer using only supplied SolarGuard context.",
            "Never invent measurements or timestamps.",
            "Identify missing or unavailable data.",
            "Distinguish observations from simulations.",
            "Explain uncertainty and model limitations.",
            "Do not change Confidence Gate decisions.",
            "Do not issue spacecraft control commands.",
            "State when human review is required."
        ],
        "context": selected_context
    }


# ------------------------------------------------------------
# 11. Main architecture pipeline
# ------------------------------------------------------------

def main():
    print("Starting Day 81 LLM architecture preparation.")

    sources = inspect_sources()

    status_rows = []

    for name, source in sources.items():
        status_rows.append({
            "source": name,
            "file": source["file"],
            "available": source["available"],
            "readable": source["readable"],
            "row_count": source["row_count"],
            "error": source["error"]
        })

    status_dataframe = pd.DataFrame(status_rows)

    status_dataframe.to_csv(
        STATUS_FILE,
        index=False
    )

    context = build_scientific_context(sources)

    with open(
        CONTEXT_FILE,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            context,
            file,
            indent=4,
            ensure_ascii=False
        )

    example_questions = [
        "What do the latest Solar Wind measurements show?",
        "Why did the Confidence Gate return LOW?",
        "Explain the Digital Twin battery status.",
        "What does the CME simulation show?"
    ]

    packages = []

    for question in example_questions:
        packages.append(
            create_assistant_package(
                question,
                context
            )
        )

    report_lines = [
        "SOLARGUARD LLM ARCHITECTURE REPORT",
        "=" * 50,
        "",
        f"Created UTC: {context['created_utc']}",
        f"Available sources: {sum(item['available'] for item in sources.values())}",
        f"Readable sources: {sum(item['readable'] for item in sources.values())}",
        "",
        "SOURCE STATUS",
        "-" * 50,
        status_dataframe.to_string(index=False),
        "",
        "ARCHITECTURE COMPONENTS",
        "-" * 50,
        "1. Question validation",
        "2. Domain detection",
        "3. Structured data retrieval",
        "4. Scientific context construction",
        "5. LLM request preparation",
        "6. Grounded response generation",
        "7. Uncertainty and limitation disclosure",
        "",
        "EXAMPLE REQUEST PACKAGES",
        "-" * 50,
        json.dumps(
            packages,
            indent=2,
            ensure_ascii=False
        ),
        "",
        "LIMITATIONS",
        "-" * 50,
        "This day prepares context and request structures.",
        "No external LLM API is called.",
        "No model response is generated.",
        "The assistant must not invent unavailable measurements."
    ]

    REPORT_FILE.write_text(
        "\n".join(report_lines),
        encoding="utf-8"
    )

    print("\nDay 81 completed.")
    print(f"Context: {CONTEXT_FILE}")
    print(f"Source status: {STATUS_FILE}")
    print(f"Report: {REPORT_FILE}")


if __name__ == "__main__":
    main()


# ============================================================
# END OF DAY 81
# ============================================================