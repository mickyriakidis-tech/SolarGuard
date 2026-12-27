from pathlib import Path
import pandas as pd

file_path = (
    Path(__file__).resolve().parent
    / "outputs"
    / "day39_hybrid_risk_results_2.csv"
)

print("\nSOLARGUARD - DAY39 RISK FILE INSPECTION")
print("=" * 55)

if not file_path.exists():
    print("ERROR: Day39 risk file was not found.")
    raise SystemExit(1)

data = pd.read_csv(file_path)

print("\nFile:", file_path.name)
print("Rows:", len(data))
print("Columns:", list(data.columns))

print("\nCOLUMN DATA TYPES")
print(data.dtypes.to_string())

print("\nFIRST 10 RECORDS")
print(data.head(10).to_string(index=False))

print("\nNUMERIC COLUMN SUMMARY")

for column in data.columns:
    converted = pd.to_numeric(
        data[column],
        errors="coerce"
    )

    numeric_count = int(converted.notna().sum())

    if numeric_count > 0:
        print(f"\nColumn: {column}")
        print("Numeric values:", numeric_count)
        print("Minimum:", converted.min())
        print("Maximum:", converted.max())
        print("Mean:", converted.mean())

print("\nRISK-RELATED COLUMN NAMES")

for column in data.columns:
    if "risk" in column.lower() or "score" in column.lower():
        print(f"\n{column}")
        print(data[column].head(10).to_string(index=False))

print("\nInspection completed.")