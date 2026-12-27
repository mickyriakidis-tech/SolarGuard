from pathlib import Path
import pandas as pd

OUTPUT_DIR = Path(__file__).resolve().parent / "outputs"

FILES = [
    "day30_validation_summary_2.csv",
    "day49_decision_gate_results_2.csv",
    "day64_hybrid_decision_results_2.csv",
]

for filename in FILES:

    path = OUTPUT_DIR / filename

    print("\n" + "=" * 65)
    print(f"FILE: {filename}")
    print("=" * 65)

    if not path.exists():
        print("FILE NOT FOUND")
        continue

    try:
        data = pd.read_csv(path)

        print(f"Rows: {len(data)}")
        print(f"Columns: {list(data.columns)}")

        print("\nFirst 5 records:")
        print(data.head().to_string(index=False))

        print("\nData types:")
        print(data.dtypes.to_string())

    except Exception as exc:
        print(f"ERROR: {exc}")

print("\nInspection completed.")
