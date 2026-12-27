import os
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

file_path = os.path.join(
    BASE_DIR, "data", "space_weather_2.csv"
)

df = pd.read_csv(file_path)

print("SOLARGUARD - ADVANCED DATA QUALITY MONITOR")
print("------------------------------------------")

required_columns = ["timestamp", "speed", "bz"]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

# Convert data types
df["timestamp"] = pd.to_datetime(
    df["timestamp"], errors="coerce"
)

df["speed"] = pd.to_numeric(
    df["speed"], errors="coerce"
)

df["bz"] = pd.to_numeric(
    df["bz"], errors="coerce"
)

total_rows = len(df)

if total_rows == 0:
    raise ValueError("Dataset is empty!")

# 1. Missing values
print("\n1. MISSING VALUES")

for column in required_columns:
    missing = int(df[column].isna().sum())
    percentage = missing / total_rows * 100

    print(
        f"{column}: {missing} missing "
        f"({percentage:.2f}%)"
    )

# 2. Invalid values
print("\n2. INVALID VALUES")

invalid_speed = (
    df["speed"].notna()
    & ~df["speed"].between(0, 3000)
)

invalid_bz = (
    df["bz"].notna()
    & ~df["bz"].between(-100, 100)
)

print("Invalid speed:", int(invalid_speed.sum()))
print("Invalid Bz:", int(invalid_bz.sum()))

# 3. Duplicate timestamps
print("\n3. DUPLICATE TIMESTAMPS")

duplicates = int(
    df["timestamp"].duplicated().sum()
)

print("Duplicate timestamps:", duplicates)

# 4. Time gaps
print("\n4. TIME GAPS")

valid_timestamps = (
    df["timestamp"].dropna().sort_values()
)

time_differences = valid_timestamps.diff()

large_gaps = time_differences[
    time_differences > pd.Timedelta(hours=1)
]

print("Gaps greater than 1 hour:", len(large_gaps))

# 5. Statistical anomalies using IQR
print("\n5. POSSIBLE STATISTICAL ANOMALIES")

for column in ["speed", "bz"]:
    values = df[column].dropna()

    if len(values) < 4:
        print(f"{column}: Not enough data for IQR analysis")
        continue

    q1 = values.quantile(0.25)
    q3 = values.quantile(0.75)

    iqr = q3 - q1

    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr

    anomalies = (
        (values < lower_bound)
        | (values > upper_bound)
    )

    print(
        f"{column}: {int(anomalies.sum())} "
        "possible statistical anomalies"
    )

# 6. Overall quality summary
missing_total = int(
    df[required_columns].isna().sum().sum()
)

invalid_total = int(
    invalid_speed.sum() + invalid_bz.sum()
)

duplicate_total = duplicates
gap_total = len(large_gaps)

print("\n6. QUALITY SUMMARY")
print("------------------")
print("Total rows:", total_rows)
print("Missing values:", missing_total)
print("Invalid measurements:", invalid_total)
print("Duplicate timestamps:", duplicate_total)
print("Large time gaps:", gap_total)

# Save report
output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

report_path = os.path.join(
    output_dir, "day14_quality_report.txt"
)

with open(report_path, "w", encoding="utf-8") as file:
    file.write("SOLARGUARD DATA QUALITY REPORT\n")
    file.write(f"Total rows: {total_rows}\n")
    file.write(f"Missing values: {missing_total}\n")
    file.write(f"Invalid measurements: {invalid_total}\n")
    file.write(f"Duplicate timestamps: {duplicate_total}\n")
    file.write(f"Large time gaps: {gap_total}\n")

print("\nReport saved:", report_path)