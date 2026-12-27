import os
import pandas as pd
import numpy as np

# --------------------------------
# 1. LOAD DATA
# --------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

file_path = os.path.join(
    BASE_DIR, "data", "space_weather_2.csv"
)

if not os.path.exists(file_path):
    raise FileNotFoundError(
        f"Dataset not found: {file_path}"
    )

df = pd.read_csv(file_path)

required_columns = ["timestamp", "speed", "bz"]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing columns: {missing_columns}"
    )

df["timestamp"] = pd.to_datetime(
    df["timestamp"], errors="coerce"
)

df["speed"] = pd.to_numeric(
    df["speed"], errors="coerce"
)

df["bz"] = pd.to_numeric(
    df["bz"], errors="coerce"
)

# --------------------------------
# 2. DATA QUALITY
# --------------------------------

total_rows = len(df)

if total_rows == 0:
    raise ValueError("Dataset is empty")

valid_rows = (
    df["timestamp"].notna()
    & df["speed"].between(0, 3000)
    & df["bz"].between(-100, 100)
)

quality_score = valid_rows.sum() / total_rows

valid_speed = df.loc[valid_rows, "speed"]

if len(valid_speed) < 2:
    raise ValueError("Not enough valid speed measurements")

mean_speed = valid_speed.mean()
std_speed = valid_speed.std()

variability = (
    std_speed / abs(mean_speed)
    if mean_speed != 0
    else np.nan
)

# --------------------------------
# 3. FIXED THRESHOLDS
# --------------------------------

if quality_score >= 0.95:
    fixed_confidence = "HIGH"
elif quality_score >= 0.75:
    fixed_confidence = "MEDIUM"
else:
    fixed_confidence = "LOW"

# --------------------------------
# 4. ADAPTIVE THRESHOLDS
# --------------------------------

if quality_score < 0.50:
    adaptive_confidence = "INVALID"

elif quality_score < 0.75:
    adaptive_confidence = "LOW"

elif pd.isna(variability):
    adaptive_confidence = "LOW"

elif variability >= 0.25:
    adaptive_confidence = "LOW"

elif variability >= 0.10:
    adaptive_confidence = "MEDIUM"

elif quality_score < 0.95:
    adaptive_confidence = "MEDIUM"

else:
    adaptive_confidence = "HIGH"

# --------------------------------
# 5. HUMAN REVIEW
# --------------------------------

fixed_review = fixed_confidence != "HIGH"

adaptive_review = adaptive_confidence != "HIGH"

# --------------------------------
# 6. DISPLAY RESULTS
# --------------------------------

print("\nSOLARGUARD - ADAPTIVE CONFIDENCE")
print("--------------------------------")

print(f"Data Quality: {quality_score:.2%}")
print(f"Mean Speed: {mean_speed:.2f} km/s")
print(f"Standard Deviation: {std_speed:.2f}")

print(f"Variability: {variability:.4f}")

print("\nFIXED THRESHOLD")
print("Confidence:", fixed_confidence)
print("Human Review:", fixed_review)

print("\nADAPTIVE THRESHOLD")
print("Confidence:", adaptive_confidence)
print("Human Review:", adaptive_review)

# --------------------------------
# 7. SAVE COMPARISON
# --------------------------------

output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

results = pd.DataFrame([{
    "data_quality": quality_score,
    "mean_speed": mean_speed,
    "standard_deviation": std_speed,
    "variability": variability,
    "fixed_confidence": fixed_confidence,
    "adaptive_confidence": adaptive_confidence,
    "fixed_human_review": fixed_review,
    "adaptive_human_review": adaptive_review
}])

output_path = os.path.join(
    output_dir, "day17_adaptive_results.csv"
)

results.to_csv(output_path, index=False)

print("\nResults saved:", output_path)