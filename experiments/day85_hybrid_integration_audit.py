import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

# ============================================================
# DAY 85 — HYBRID AI INTEGRATION AUDIT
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

AUDIT_FILE = OUTPUT_DIR / "day85_hybrid_audit_2.csv"
REPORT_FILE = OUTPUT_DIR / "day85_hybrid_audit_report_2.txt"

FILES = {
    "physics": OUTPUT_DIR / "day36_integrated_dbm_results_2.csv",
    "cnn_model": OUTPUT_DIR / "day79_cnn_model_2.keras",
    "cnn_metadata": OUTPUT_DIR / "day79_cnn_metadata_2.json",
    "cnn_metrics": OUTPUT_DIR / "day80_cnn_evaluation_metrics_2.csv",
    "llm_context": OUTPUT_DIR / "day81_llm_context_2.json",
    "chat_history": OUTPUT_DIR / "day82_chat_history_2.json",
    "explanations": OUTPUT_DIR / "day83_explanations_2.csv",
    "hybrid_report": OUTPUT_DIR / "day84_hybrid_integration_report_2.txt"
}


# ------------------------------------------------------------
# 2. File inspection
# ------------------------------------------------------------

def inspect_file(name, path):
    result = {
        "module": name,
        "filename": path.name,
        "exists": path.exists(),
        "readable": False,
        "records": 0,
        "status": "MISSING",
        "details": ""
    }

    if not path.exists():
        result["details"] = "File does not exist."
        return result

    suffix = path.suffix.lower()

    try:
        if suffix == ".csv":
            dataframe = pd.read_csv(path)
            result["records"] = len(dataframe)
            result["readable"] = True
            result["details"] = (
                f"Columns: {list(dataframe.columns)}"
            )

        elif suffix == ".json":
            with open(
                path,
                "r",
                encoding="utf-8"
            ) as file:
                content = json.load(file)

            result["readable"] = isinstance(
                content,
                (dict, list)
            )

            result["records"] = (
                len(content)
                if isinstance(content, (dict, list))
                else 0
            )

            result["details"] = "JSON structure loaded."

        elif suffix == ".keras":
            result["readable"] = path.stat().st_size > 0
            result["details"] = (
                f"Model file size: {path.stat().st_size} bytes."
            )

        elif suffix == ".txt":
            content = path.read_text(
                encoding="utf-8"
            )
            result["readable"] = len(content) > 0
            result["details"] = (
                f"Text length: {len(content)} characters."
            )

        result["status"] = (
            "READABLE"
            if result["readable"]
            else "UNREADABLE"
        )

    except Exception as exc:
        result["status"] = "ERROR"
        result["details"] = str(exc)

    return result


# ------------------------------------------------------------
# 3. Module dependency checks
# ------------------------------------------------------------

DEPENDENCIES = {
    "Physics": ["physics"],
    "CNN": [
        "cnn_model",
        "cnn_metadata",
        "cnn_metrics"
    ],
    "LLM": [
        "llm_context",
        "chat_history"
    ],
    "Explainable AI": ["explanations"],
    "Hybrid Integration": ["hybrid_report"]
}


def evaluate_dependencies(results):
    lookup = {
        item["module"]: item
        for item in results
    }

    module_results = []

    for module, dependencies in DEPENDENCIES.items():
        missing = []
        unreadable = []

        for dependency in dependencies:
            item = lookup[dependency]

            if not item["exists"]:
                missing.append(dependency)
            elif not item["readable"]:
                unreadable.append(dependency)

        if missing:
            status = "INCOMPLETE"
        elif unreadable:
            status = "REQUIRES_REVIEW"
        else:
            status = "FILES_AVAILABLE"

        module_results.append({
            "module": module,
            "status": status,
            "missing_dependencies": ", ".join(missing),
            "unreadable_dependencies": ", ".join(unreadable)
        })

    return module_results


# ============================================================
# END OF PART 1
# Paste Part 2 directly below this line.
# ============================================================

# ============================================================
# DAY 85 — HYBRID AI INTEGRATION AUDIT
# PART 2 OF 2
# Continues directly after Part 1.
# ============================================================

# ------------------------------------------------------------
# 4. CNN metadata validation
# ------------------------------------------------------------

def validate_cnn_metadata():
    path = FILES["cnn_metadata"]

    if not path.exists():
        return "MISSING_METADATA"

    with open(
        path,
        "r",
        encoding="utf-8"
    ) as file:
        metadata = json.load(file)

    required_fields = [
        "model_name",
        "features",
        "class_names",
        "window_size",
        "feature_mean",
        "feature_std"
    ]

    missing = [
        field for field in required_fields
        if field not in metadata
    ]

    if missing:
        return "MISSING_FIELDS: " + ", ".join(missing)

    return "METADATA_VALID"


# ------------------------------------------------------------
# 5. LLM context validation
# ------------------------------------------------------------

def validate_llm_context():
    path = FILES["llm_context"]

    if not path.exists():
        return "MISSING_CONTEXT"

    with open(
        path,
        "r",
        encoding="utf-8"
    ) as file:
        context = json.load(file)

    required_fields = [
        "system",
        "created_utc",
        "sources",
        "limitations"
    ]

    missing = [
        field for field in required_fields
        if field not in context
    ]

    if missing:
        return "MISSING_FIELDS: " + ", ".join(missing)

    return "CONTEXT_VALID"


# ------------------------------------------------------------
# 6. Main audit
# ------------------------------------------------------------

def main():
    print("Starting Day 85 hybrid integration audit.")

    results = []

    for name, path in FILES.items():
        results.append(
            inspect_file(name, path)
        )

    module_results = evaluate_dependencies(
        results
    )

    metadata_status = validate_cnn_metadata()
    context_status = validate_llm_context()

    audit_dataframe = pd.DataFrame(results)
    audit_dataframe.to_csv(
        AUDIT_FILE,
        index=False
    )

    module_dataframe = pd.DataFrame(module_results)

    lines = [
        "SOLARGUARD HYBRID AI INTEGRATION AUDIT",
        "=" * 55,
        f"Created UTC: {datetime.now(timezone.utc).isoformat()}",
        "",
        "FILE AUDIT",
        "-" * 55,
        audit_dataframe.to_string(index=False),
        "",
        "MODULE DEPENDENCIES",
        "-" * 55,
        module_dataframe.to_string(index=False),
        "",
        "ADDITIONAL VALIDATION",
        "-" * 55,
        f"CNN metadata: {metadata_status}",
        f"LLM context: {context_status}",
        "",
        "IMPORTANT LIMITATIONS",
        "-" * 55,
        "File availability does not establish scientific validity.",
        "A readable model file does not establish model performance.",
        "A chat history file does not establish LLM integration.",
        "A hybrid report does not establish a working hybrid pipeline.",
        "Each module requires separate functional and scientific testing."
    ]

    REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    print("\nDay 85 completed.")
    print(f"Audit: {AUDIT_FILE}")
    print(f"Report: {REPORT_FILE}")


if __name__ == "__main__":
    main()


# ============================================================
# END OF DAY 85
# ============================================================
