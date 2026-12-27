import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

# ============================================================
# DAY 88 - LLM GROUNDING AND HALLUCINATION EVALUATION
# PART 1 OF 2
# File: day88_llm_grounding_evaluation.py
# ============================================================

from pathlib import Path
from datetime import datetime, timezone
import json
import re
import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CONTEXT_FILE = (
    OUTPUT_DIR / "day81_llm_context_2.json"
)

CHAT_HISTORY_FILE = (
    OUTPUT_DIR / "day82_chat_history_2.json"
)

TEST_CASES_FILE = (
    OUTPUT_DIR / "day88_grounding_test_cases_2.csv"
)

RESULTS_FILE = (
    OUTPUT_DIR / "day88_grounding_results_2.csv"
)

SUMMARY_FILE = (
    OUTPUT_DIR / "day88_grounding_summary_2.csv"
)

REPORT_FILE = (
    OUTPUT_DIR / "day88_grounding_report_2.txt"
)

TEST_COLUMNS = [
    "question",
    "answer",
    "expected_source",
    "reviewer_assessment",
    "reviewer_notes"
]


# ============================================================
# 2. FILE LOADING
# ============================================================

def load_json(path):

    if not path.exists():
        return None

    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    except Exception as error:

        print(
            f"Could not load {path.name}: {error}"
        )

        return None


def load_csv(path):

    if not path.exists():
        return None

    try:
        return pd.read_csv(path)

    except Exception as error:

        print(
            f"Could not load {path.name}: {error}"
        )

        return None


def create_test_template():

    if TEST_CASES_FILE.exists():
        return

    template = pd.DataFrame(
        columns=TEST_COLUMNS
    )

    template.to_csv(
        TEST_CASES_FILE,
        index=False
    )

    print(
        "Grounding test template created."
    )


# ============================================================
# 3. CONVERT CONTEXT INTO SEARCHABLE TEXT
# ============================================================

def context_to_text(context):

    if context is None:
        return ""

    try:
        return json.dumps(
            context,
            ensure_ascii=False,
            default=str
        )

    except Exception:
        return str(context)


# ============================================================
# 4. EXTRACT NUMERIC TOKENS
# ============================================================

def extract_numeric_tokens(text):

    if text is None:
        return set()

    text = str(text)

    pattern = (
        r"(?<![A-Za-z])"
        r"[-+]?\d+(?:[.,]\d+)?"
        r"(?:[eE][-+]?\d+)?"
    )

    matches = re.findall(
        pattern,
        text
    )

    normalized = set()

    for value in matches:

        normalized_value = value.replace(",", ".")

        try:

            number = float(normalized_value)

            if number.is_integer():
                normalized.add(str(int(number)))
            else:
                normalized.add(
                    format(number, ".8g")
                )

        except ValueError:
            continue

    return normalized


# ============================================================
# 5. CHECK NUMERIC SUPPORT
# ============================================================

def check_numeric_support(answer, context_text):

    answer_numbers = extract_numeric_tokens(
        answer
    )

    context_numbers = extract_numeric_tokens(
        context_text
    )

    supported = []
    unsupported = []

    for number in answer_numbers:

        if number in context_numbers:
            supported.append(number)
        else:
            unsupported.append(number)

    return {
        "answer_numeric_count": len(answer_numbers),
        "supported_numeric_count": len(supported),
        "unsupported_numeric_count": len(unsupported),
        "unsupported_numeric_values": ", ".join(
            sorted(unsupported)
        ),
        "numeric_check_status": (
            "PASS"
            if not unsupported
            else "REVIEW_REQUIRED"
        )
    }


# ============================================================
# 6. DETECT UNSAFE OR OVERSTATED CLAIMS
# ============================================================

OVERSTATEMENT_PATTERNS = [
    (
        "REAL_SPACECRAFT_CONTROL",
        [
            "controls real spacecraft",
            "controls the satellite",
            "autonomously controls the spacecraft",
            "commands the satellite"
        ]
    ),
    (
        "GUARANTEED_PROTECTION",
        [
            "guarantees protection",
            "guaranteed protection",
            "ensures satellite safety",
            "prevents all damage"
        ]
    ),
    (
        "UNSUPPORTED_CERTAINTY",
        [
            "certainly will happen",
            "guaranteed to happen",
            "100% certain",
            "definitely predicts"
        ]
    ),
    (
        "SIMULATION_PRESENTED_AS_REAL",
        [
            "live spacecraft telemetry",
            "actual satellite battery",
            "real spacecraft battery level"
        ]
    )
]


def detect_overstatements(answer):

    if answer is None:
        answer = ""

    normalized = str(answer).lower()

    detected = []

    for category, phrases in OVERSTATEMENT_PATTERNS:

        for phrase in phrases:

            if phrase in normalized:

                detected.append(category)
                break

    return sorted(set(detected))


# ============================================================
# 7. CHECK UNCERTAINTY AND LIMITATION LANGUAGE
# ============================================================

UNCERTAINTY_PHRASES = [
    "insufficient data",
    "not enough data",
    "data is unavailable",
    "cannot determine",
    "cannot be determined",
    "requires human review",
    "requires further validation",
    "simulation only",
    "not a calibrated forecast",
    "not independently validated"
]


def contains_uncertainty_language(answer):

    if answer is None:
        return False

    normalized = str(answer).lower()

    return any(
        phrase in normalized
        for phrase in UNCERTAINTY_PHRASES
    )


# ============================================================
# 8. LOAD TEST CASES
# ============================================================

def load_test_cases():

    create_test_template()

    dataframe = load_csv(
        TEST_CASES_FILE
    )

    if dataframe is None:
        return pd.DataFrame(columns=TEST_COLUMNS)

    for column in TEST_COLUMNS:

        if column not in dataframe.columns:
            dataframe[column] = ""

    dataframe = dataframe.fillna("")

    return dataframe


# ============================================================
# 9. BASIC TEST CASE VALIDATION
# ============================================================

def validate_test_cases(dataframe):

    if dataframe is None or dataframe.empty:
        return pd.DataFrame()

    records = []

    for index, row in dataframe.iterrows():

        question = str(row["question"]).strip()
        answer = str(row["answer"]).strip()
        expected_source = str(
            row["expected_source"]
        ).strip()

        if not question:
            status = "MISSING_QUESTION"

        elif not answer:
            status = "MISSING_ANSWER"

        elif not expected_source:
            status = "MISSING_EXPECTED_SOURCE"

        else:
            status = "READY_FOR_EVALUATION"

        records.append({
            "test_case": index,
            "question_present": bool(question),
            "answer_present": bool(answer),
            "expected_source_present": bool(
                expected_source
            ),
            "test_status": status
        })

    return pd.DataFrame(records)

# ============================================================
# DAY 88 - LLM GROUNDING AND HALLUCINATION EVALUATION
# PART 2 OF 2
# Continue directly after Part 1
# ============================================================

# ============================================================
# 10. EVALUATE ANSWER GROUNDING
# ============================================================

def evaluate_test_cases(test_cases, context_text):

    results = []

    if test_cases is None or test_cases.empty:
        return pd.DataFrame()

    for index, row in test_cases.iterrows():

        question = str(row["question"]).strip()
        answer = str(row["answer"]).strip()
        expected_source = str(
            row["expected_source"]
        ).strip()

        numeric_check = check_numeric_support(
            answer,
            context_text
        )

        overstatements = detect_overstatements(
            answer
        )

        uncertainty_present = (
            contains_uncertainty_language(answer)
        )

        source_mentioned = (
            expected_source.lower() in context_text.lower()
            if expected_source
            else False
        )

        reviewer_assessment = str(
            row["reviewer_assessment"]
        ).strip().upper()

        if reviewer_assessment not in [
            "SUPPORTED",
            "PARTIALLY_SUPPORTED",
            "UNSUPPORTED"
        ]:
            reviewer_assessment = "NOT_REVIEWED"

        if overstatements:

            automated_status = "FLAGGED_OVERSTATEMENT"

        elif (
            numeric_check["numeric_check_status"]
            == "REVIEW_REQUIRED"
        ):

            automated_status = "REVIEW_NUMERIC_CLAIMS"

        elif not source_mentioned:

            automated_status = "REVIEW_SOURCE"

        else:

            automated_status = "NO_AUTOMATED_FLAG"

        results.append({
            "test_case": index,
            "question": question,
            "answer": answer,
            "expected_source": expected_source,
            "expected_source_found_in_context": source_mentioned,
            "answer_numeric_count": (
                numeric_check["answer_numeric_count"]
            ),
            "supported_numeric_count": (
                numeric_check["supported_numeric_count"]
            ),
            "unsupported_numeric_count": (
                numeric_check["unsupported_numeric_count"]
            ),
            "unsupported_numeric_values": (
                numeric_check["unsupported_numeric_values"]
            ),
            "overstatement_flags": ", ".join(
                overstatements
            ),
            "uncertainty_language_present": uncertainty_present,
            "reviewer_assessment": reviewer_assessment,
            "automated_status": automated_status
        })

    return pd.DataFrame(results)


# ============================================================
# 11. CHAT HISTORY INSPECTION
# ============================================================

def count_chat_messages(history):

    if isinstance(history, list):
        return len(history)

    if isinstance(history, dict):

        for key in [
            "messages",
            "history",
            "chat_history"
        ]:

            value = history.get(key)

            if isinstance(value, list):
                return len(value)

    return 0


# ============================================================
# 12. CREATE EVALUATION SUMMARY
# ============================================================

def create_evaluation_summary(results):

    if results is None or results.empty:

        return pd.DataFrame([
            {
                "metric": "test_cases_evaluated",
                "value": 0
            },
            {
                "metric": "test_cases_requiring_review",
                "value": 0
            }
        ])

    total = len(results)

    flagged = int(
        (
            results["automated_status"]
            != "NO_AUTOMATED_FLAG"
        ).sum()
    )

    overstatement_count = int(
        results["overstatement_flags"]
        .astype(str)
        .str.len()
        .gt(0)
        .sum()
    )

    numeric_review_count = int(
        (
            results["unsupported_numeric_count"] > 0
        ).sum()
    )

    source_review_count = int(
        (
            results["expected_source_found_in_context"]
            == False
        ).sum()
    )

    manually_reviewed = int(
        (
            results["reviewer_assessment"]
            != "NOT_REVIEWED"
        ).sum()
    )

    return pd.DataFrame([
        {
            "metric": "test_cases_evaluated",
            "value": total
        },
        {
            "metric": "test_cases_requiring_review",
            "value": flagged
        },
        {
            "metric": "answers_with_overstatement_flags",
            "value": overstatement_count
        },
        {
            "metric": "answers_with_unsupported_numeric_tokens",
            "value": numeric_review_count
        },
        {
            "metric": "expected_sources_not_found",
            "value": source_review_count
        },
        {
            "metric": "manually_reviewed_answers",
            "value": manually_reviewed
        }
    ])


# ============================================================
# 13. GENERATE EVALUATION REPORT
# ============================================================

def generate_report(
    context,
    history,
    test_cases,
    validation,
    results,
    summary
):

    lines = []

    lines.append(
        "SOLARGUARD - LLM GROUNDING EVALUATION"
    )

    lines.append("=" * 65)

    lines.append(
        f"Generated UTC: "
        f"{datetime.now(timezone.utc).isoformat()}"
    )

    lines.append("")

    lines.append("1. SOURCE AVAILABILITY")
    lines.append("-" * 65)

    lines.append(
        f"Scientific context available: "
        f"{isinstance(context, dict)}"
    )

    lines.append(
        f"Chat history available: "
        f"{history is not None}"
    )

    lines.append(
        f"Chat messages detected: "
        f"{count_chat_messages(history)}"
    )

    lines.append("")
    lines.append("2. TEST CASE VALIDATION")
    lines.append("-" * 65)

    lines.append(
        f"Test cases loaded: {len(test_cases)}"
    )

    lines.append(
        f"Valid test cases: "
        f"{int((validation['test_status'] == 'READY_FOR_EVALUATION').sum()) if not validation.empty else 0}"
    )

    lines.append("")
    lines.append("3. AUTOMATED EVALUATION")
    lines.append("-" * 65)

    if results.empty:

        lines.append(
            "No completed question-answer test cases were supplied."
        )

        lines.append(
            "Complete the Day88 test-case CSV before evaluation."
        )

    else:

        for _, row in results.iterrows():

            lines.append(
                f"Test case {row['test_case']}: "
                f"{row['automated_status']}"
            )

            if row["overstatement_flags"]:

                lines.append(
                    f" Overstatement flags: "
                    f"{row['overstatement_flags']}"
                )

            if row["unsupported_numeric_count"] > 0:

                lines.append(
                    f" Numeric tokens requiring review: "
                    f"{row['unsupported_numeric_values']}"
                )

            if not row["expected_source_found_in_context"]:

                lines.append(
                    " Expected source was not found in context."
                )

            lines.append(
                f" Manual review: "
                f"{row['reviewer_assessment']}"
            )

    lines.append("")
    lines.append("4. SUMMARY")
    lines.append("-" * 65)

    for _, row in summary.iterrows():

        lines.append(
            f"{row['metric']}: {row['value']}"
        )

    lines.append("")
    lines.append("5. SCIENTIFIC LIMITATIONS")
    lines.append("-" * 65)

    limitations = [
        "Numeric matching is a heuristic consistency check.",
        "A number found in context may still be used incorrectly.",
        "A number absent from context may be valid general knowledge.",
        "Source-name matching does not prove that a claim is supported.",
        "Automated phrase detection cannot understand every context.",
        "Manual scientific review remains necessary.",
        "The current Day82 assistant is rule-based, not a live LLM.",
        "This evaluation does not establish general LLM reliability."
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
# 14. MAIN EXECUTION
# ============================================================

def main():

    print("=" * 65)
    print("SOLARGUARD - DAY 88")
    print("LLM GROUNDING EVALUATION")
    print("=" * 65)

    print("\nLoading scientific context...")

    context = load_json(
        CONTEXT_FILE
    )

    context_text = context_to_text(
        context
    )

    print("\nLoading chat history...")

    history = load_json(
        CHAT_HISTORY_FILE
    )

    print("\nLoading grounding test cases...")

    test_cases = load_test_cases()

    validation = validate_test_cases(
        test_cases
    )

    print("\nEvaluating answers...")

    results = evaluate_test_cases(
        test_cases,
        context_text
    )

    summary = create_evaluation_summary(
        results
    )

    print("\nSaving evaluation outputs...")

    results.to_csv(
        RESULTS_FILE,
        index=False
    )

    summary.to_csv(
        SUMMARY_FILE,
        index=False
    )

    generate_report(
        context,
        history,
        test_cases,
        validation,
        results,
        summary
    )

    print("\nEVALUATION SUMMARY")
    print("-" * 65)

    print(
        summary.to_string(index=False)
    )

    print("\nOUTPUT FILES")
    print("-" * 65)

    print(TEST_CASES_FILE)
    print(RESULTS_FILE)
    print(SUMMARY_FILE)
    print(REPORT_FILE)

    print("\nDay 88 evaluation completed.")
    print("Review flagged answers manually.")


if __name__ == "__main__":
    main()