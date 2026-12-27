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

valid_rows = (
    df["timestamp"].notna()
    & df["speed"].between(0, 3000)
    & df["bz"].between(-100, 100)
)

total_rows = len(df)

if total_rows == 0:
    raise ValueError("Dataset is empty")

quality_score = valid_rows.sum() / total_rows

# --------------------------------
# 3. VARIABILITY
# --------------------------------

valid_speed = df.loc[
    valid_rows, "speed"
]

if len(valid_speed) < 2:
    raise ValueError(
        "Not enough valid measurements"
    )

mean_speed = valid_speed.mean()
std_speed = valid_speed.std()

if mean_speed != 0:
    variability = std_speed / abs(mean_speed)
else:
    variability = np.nan

# --------------------------------
# 4. UNCERTAINTY INDICATOR
# --------------------------------

if pd.isna(variability):
    uncertainty_indicator = "UNKNOWN"
elif variability < 0.10:
    uncertainty_indicator = "LOW"
elif variability < 0.25:
    uncertainty_indicator = "MEDIUM"
else:
    uncertainty_indicator = "HIGH"

# --------------------------------
# 5. CONFIDENCE GATE
# --------------------------------

if quality_score < 0.50:
    confidence = "INVALID"

elif quality_score < 0.75:
    confidence = "LOW"

elif quality_score < 0.95:
    confidence = "MEDIUM"

elif uncertainty_indicator in ["HIGH", "UNKNOWN"]:
    confidence = "LOW"

elif uncertainty_indicator == "MEDIUM":
    confidence = "MEDIUM"

else:
    confidence = "HIGH"

human_review = confidence != "HIGH"

# --------------------------------
# 6. DISPLAY RESULTS
# --------------------------------

print("\nSOLARGUARD - UNCERTAINTY-AWARE GATE")
print("-----------------------------------")

print(f"Total rows: {total_rows}")
print(f"Valid rows: {int(valid_rows.sum())}")

print(f"Data Quality: {quality_score:.2%}")
print(f"Mean Speed: {mean_speed:.2f} km/s")
print(f"Standard Deviation: {std_speed:.2f} km/s")

print("Variability:", variability)
print("Uncertainty Indicator:", uncertainty_indicator)

print("\nCONFIDENCE GATE")
print("----------------")
print("Confidence:", confidence)
print("Human Review Required:", human_review)

# --------------------------------
# 7. SAVE RESULTS
# --------------------------------

output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

results = pd.DataFrame([{
    "total_rows": total_rows,
    "valid_rows": int(valid_rows.sum()),
    "data_quality": quality_score,
    "mean_speed": mean_speed,
    "standard_deviation": std_speed,
    "variability": variability,
    "uncertainty_indicator": uncertainty_indicator,
    "confidence": confidence,
    "human_review": human_review
}])

output_path = os.path.join(
    output_dir, "day16_confidence_results.csv"
)

results.to_csv(output_path, index=False)

print("\nResults saved:", output_path)