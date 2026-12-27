import os
import pandas as pd

# Project directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Dataset path
file_path = os.path.join(
    BASE_DIR, "data", "space_weather_2.csv"
)

# Load dataset
df = pd.read_csv(file_path)

print("SOLARGUARD - DATA QUALITY CHECK")
print("--------------------------------")

# Required columns
required_columns = ["timestamp", "speed", "bz"]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    print("INVALID: Missing columns:", missing_columns)
    raise SystemExit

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

# Validate values
valid_timestamp = df["timestamp"].notna()

valid_speed = (
    df["speed"].notna()
    & df["speed"].between(0, 3000)
)

valid_bz = (
    df["bz"].notna()
    & df["bz"].between(-100, 100)
)

valid_rows = (
    valid_timestamp
    & valid_speed
    & valid_bz
)

total_rows = len(df)
valid_count = int(valid_rows.sum())

if total_rows == 0:
    quality_score = 0
else:
    quality_score = valid_count / total_rows

print("Total rows:", total_rows)
print("Valid rows:", valid_count)
print("Invalid rows:", total_rows - valid_count)
print(f"Data quality: {quality_score:.2%}")

# Confidence classification
if total_rows == 0 or valid_count == 0:
    confidence = "INVALID"
elif quality_score >= 0.95:
    confidence = "HIGH"
elif quality_score >= 0.75:
    confidence = "MEDIUM"
else:
    confidence = "LOW"

# Human review requirement
human_review = confidence != "HIGH"

print("\nDECISION CONFIDENCE GATE")
print("------------------------")
print("Confidence:", confidence)
print("Human review required:", human_review)