import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# =====================================
# 1. PATHS
# =====================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

file_path = os.path.join(
    BASE_DIR, "data", "space_weather_2.csv"
)

output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

# =====================================
# 2. LOAD DATA
# =====================================

df = pd.read_csv(file_path)

print("Dataset loaded successfully!")

required_columns = ["timestamp", "speed", "bz"]

for column in required_columns:
    if column not in df.columns:
        raise ValueError(f"Missing column: {column}")

# =====================================
# 3. DATA VALIDATION
# =====================================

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

valid_df = df.dropna(
    subset=["timestamp", "speed", "bz"]
).copy()

if valid_df.empty:
    raise ValueError("No valid rows available.")

quality_ratio = len(valid_df) / original_rows

# =====================================
# 4. MULTI-VARIABLE ANALYSIS
# =====================================

speed_mean = valid_df["speed"].mean()
speed_std = valid_df["speed"].std()

if speed_mean != 0:
    speed_variability = speed_std / abs(speed_mean)
else:
    speed_variability = np.nan

bz_mean = valid_df["bz"].mean()
bz_std = valid_df["bz"].std()

# =====================================
# 5. UNCERTAINTY INDICATORS
# =====================================

quality_uncertainty = 1 - quality_ratio

if pd.notna(speed_variability):
    variability_uncertainty = min(
        speed_variability, 1
    )
else:
    variability_uncertainty = 1

combined_indicator = (
    0.5 * quality_uncertainty
    + 0.5 * variability_uncertainty
)

# =====================================
# 6. PRINT RESULTS
# =====================================

print("\n--- DAY 19 RESULTS ---")

print("Original rows:", original_rows)
print("Valid rows:", len(valid_df))
print("Data Quality:", quality_ratio)

print("Speed Mean:", speed_mean)
print("Speed Standard Deviation:", speed_std)
print("Speed Variability:", speed_variability)

print("Bz Mean:", bz_mean)
print("Bz Standard Deviation:", bz_std)

print("Quality Uncertainty:", quality_uncertainty)
print("Variability Uncertainty:", variability_uncertainty)

print("Combined Indicator:", combined_indicator)

# =====================================
# 7. SAVE GRAPH
# =====================================

plt.figure(figsize=(10, 5))

plt.plot(
    valid_df["timestamp"],
    valid_df["speed"],
    label="Solar Wind Speed"
)

plt.title("Solar Wind Variability")
plt.xlabel("Timestamp")
plt.ylabel("Speed (km/s)")
plt.legend()
plt.grid(True)
plt.tight_layout()

graph_path = os.path.join(
    output_dir, "day19_variability.png"
)

plt.savefig(graph_path)
plt.show()

# =====================================
# 8. SAVE RESULTS
# =====================================

results = pd.DataFrame([{
    "speed_mean": speed_mean,
    "speed_std": speed_std,
    "speed_variability": speed_variability,
    "bz_mean": bz_mean,
    "bz_std": bz_std,
    "data_quality": quality_ratio,
    "quality_uncertainty": quality_uncertainty,
    "variability_uncertainty": variability_uncertainty,
    "combined_indicator": combined_indicator
}])

results_path = os.path.join(
    output_dir, "day19_uncertainty_results.csv"
)

results.to_csv(results_path, index=False)

print("\nFiles saved successfully!")
print(graph_path)
print(results_path)