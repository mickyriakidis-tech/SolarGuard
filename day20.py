import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# =====================================
# 1. PATHS
# =====================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

data_path = os.path.join(
    BASE_DIR, "data", "space_weather_2.csv"
)

output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

# =====================================
# 2. LOAD DATA
# =====================================

df = pd.read_csv(data_path)

required_columns = ["timestamp", "speed", "bz"]

for column in required_columns:
    if column not in df.columns:
        raise ValueError(f"Missing column: {column}")

df["timestamp"] = pd.to_datetime(
    df["timestamp"], errors="coerce"
)

df["speed"] = pd.to_numeric(
    df["speed"], errors="coerce"
)

df["bz"] = pd.to_numeric(
    df["bz"], errors="coerce"
)

original_rows = len(df)

# =====================================
# 3. DATA QUALITY
# =====================================

valid_mask = (
    df["timestamp"].notna()
    & df["speed"].notna()
    & df["bz"].notna()
    & df["speed"].between(0, 3000)
    & df["bz"].between(-100, 100)
)

valid_df = df.loc[valid_mask].copy()

if valid_df.empty:
    raise ValueError("No valid data available.")

data_quality = len(valid_df) / max(1, original_rows)

# =====================================
# 4. ENVIRONMENTAL RISK
# =====================================

def calculate_speed_score(speed):

    if speed < 400:
        return 10
    elif speed < 500:
        return 25
    elif speed < 600:
        return 50
    else:
        return 75


def calculate_bz_score(bz):

    if bz >= 0:
        return 10
    elif bz > -5:
        return 35
    elif bz > -10:
        return 65
    else:
        return 85


valid_df["speed_score"] = (
    valid_df["speed"].apply(calculate_speed_score)
)

valid_df["bz_score"] = (
    valid_df["bz"].apply(calculate_bz_score)
)

valid_df["environmental_risk"] = (
    0.5 * valid_df["speed_score"]
    + 0.5 * valid_df["bz_score"]
)

# =====================================
# 5. VARIABILITY ANALYSIS
# =====================================

speed_mean = valid_df["speed"].mean()
speed_std = valid_df["speed"].std()

if pd.notna(speed_std) and speed_mean != 0:
    speed_variability = speed_std / abs(speed_mean)
else:
    speed_variability = 0

variability_indicator = min(speed_variability, 1)

# =====================================
# 6. COMBINED INDICATOR
# =====================================

quality_uncertainty = 1 - data_quality

combined_indicator = (
    0.5 * quality_uncertainty
    + 0.5 * variability_indicator
)

valid_df["data_quality"] = data_quality
valid_df["combined_indicator"] = combined_indicator

# =====================================
# 7. CONFIDENCE CLASSIFICATION
# =====================================

if data_quality < 0.75:
    confidence = "LOW"
elif combined_indicator > 0.30:
    confidence = "MEDIUM"
else:
    confidence = "HIGH"

valid_df["confidence"] = confidence

valid_df["requires_human_review"] = (
    confidence != "HIGH"
)

# =====================================
# 8. FINAL RESULTS
# =====================================

valid_df["risk_level"] = pd.cut(
    valid_df["environmental_risk"],
    bins=[-1, 30, 60, 101],
    labels=["LOW", "MEDIUM", "HIGH"]
)

print("\n--- DAY 20 RESULTS ---")

print("Data Quality:", data_quality)
print("Speed Variability:", speed_variability)
print("Combined Indicator:", combined_indicator)
print("Confidence:", confidence)

print("\nRisk Distribution:")
print(valid_df["risk_level"].value_counts())

# =====================================
# 9. SAVE CSV
# =====================================

csv_path = os.path.join(
    output_dir,
    "day20_risk_results_2.csv"
)

valid_df.to_csv(csv_path, index=False)

# =====================================
# 10. SAVE GRAPH
# =====================================

plt.figure(figsize=(11, 5))

plt.plot(
    valid_df["timestamp"],
    valid_df["environmental_risk"],
    label="Environmental Risk"
)

plt.title("SolarGuard - Risk Assessment")
plt.xlabel("Timestamp")
plt.ylabel("Illustrative Risk Score")
plt.legend()
plt.grid(True)
plt.tight_layout()

graph_path = os.path.join(
    output_dir,
    "day20_risk_assessment_2.png"
)

plt.savefig(graph_path)
plt.show()

print("\nFiles saved successfully!")
print(csv_path)
print(graph_path)