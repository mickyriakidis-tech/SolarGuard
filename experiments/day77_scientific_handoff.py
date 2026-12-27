import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

REPORT_FILES = {
    "Integration Audit": "day71_integration_audit_2.csv",
    "Physics Validation": "day72_physics_validation_2.csv",
    "Digital Twin Validation": "day73_twin_validation_2.csv",
    "Confidence Gate": "day74_gate_evaluation_2.csv",
    "Scientific Comparison": "day75_scientific_comparison_2.csv",
    "Sensitivity Analysis": "day76_sensitivity_summary_2.csv"
}


def load_reports():
    loaded = {}

    for name, filename in REPORT_FILES.items():
        path = OUTPUT_DIR / filename

        if not path.exists():
            loaded[name] = None
            continue

        try:
            loaded[name] = pd.read_csv(path)
        except Exception:
            loaded[name] = None

    return loaded


def summarize_reports(loaded):
    rows = []

    for name, df in loaded.items():
        if df is None:
            rows.append({
                "module": name,
                "available": False,
                "records": 0,
                "result": "MISSING_OR_UNREADABLE"
            })
            continue

        rows.append({
            "module": name,
            "available": True,
            "records": len(df),
            "result": "LOADED"
        })

    return pd.DataFrame(rows)

def main():
    loaded = load_reports()
    summary = summarize_reports(loaded)

    summary.to_csv(
        OUTPUT_DIR / "day77_scientific_handoff_2.csv",
        index=False
    )

    report_path = OUTPUT_DIR / "day77_scientific_handoff_2.txt"

    with open(report_path, "w", encoding="utf-8") as file:
        file.write("SOLARGUARD SCIENTIFIC HANDOFF\n")
        file.write("=" * 55 + "\n\n")

        file.write(summary.to_string(index=False))
        file.write("\n\n")

        file.write("AVAILABLE REPORT DETAILS\n")

        for name, df in loaded.items():
            file.write(f"\n{name}\n")
            file.write("-" * 40 + "\n")

            if df is None:
                file.write("Report unavailable.\n")
            else:
                file.write(
                    df.head(10).to_string(index=False)
                )
                file.write("\n")

        file.write(
            "\nSCIENTIFIC LIMITATIONS\n"
            "- Numerical checks do not prove physical accuracy.\n"
            "- Synthetic scenarios are not real spacecraft telemetry.\n"
            "- Confidence labels are not calibrated probabilities.\n"
            "- Comparative metrics require appropriate baselines.\n"
        )

    print(summary.to_string(index=False))
    print(f"\nHandoff report saved: {report_path}")


if __name__ == "__main__":
    main()
