import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# 1. Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
data_path = os.path.join(BASE_DIR, "data", "space_weather_2.csv")
output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

# 2. Load data
df = pd.read_csv(data_path)

required = ["timestamp", "speed", "bz"]

for column in required:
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

# 3. Add educational Kp values if missing
kp_is_synthetic = "kp" not in df.columns

if kp_is_synthetic:
    print("NOTICE: Kp values are synthetic.")
    df["kp"] = np.select(
        [
            (df["speed"] >= 600) & (df["bz"] <= -10),
            (df["speed"] >= 500) & (df["bz"] < 0),
            (df["speed"] >= 400) | (df["bz"] < 0)
        ],
        [7.0, 5.0, 3.0],
        default=1.0
    )
else:
    df["kp"] = pd.to_numeric(
        df["kp"], errors="coerce"
    )

# 4. Validate data
valid_mask = (
    df["timestamp"].notna()
    & df["speed"].between(0, 3000)
    & df["bz"].between(-100, 100)
    & df["kp"].between(0, 9)
)

valid_df = df.loc[valid_mask].copy()

if valid_df.empty:
    raise ValueError("No valid data available.")

# 5. NOAA G-scale classification
# Kp thresholds: G1 starts at Kp 5,
# G2 at 6, G3 at 7, G4 at 8, G5 at 9.

def classify_geomagnetic_level(kp):
    if kp >= 9:
        return "G5"
    elif kp >= 8:
        return "G4"
    elif kp >= 7:
        return "G3"
    elif kp >= 6:
        return "G2"
    elif kp >= 5:
        return "G1"
    else:
        return "Below G1"

valid_df["storm_category"] = valid_df["kp"].apply(
    classify_geomagnetic_level
)

# 6. Create numerical category for visualization
category_values = {
    "Below G1": 0,
    "G1": 1,
    "G2": 2,
    "G3": 3,
    "G4": 4,
    "G5": 5
}

valid_df["storm_level_number"] = (
    valid_df["storm_category"].map(category_values)
)

# 7. Print results
print("\nGEOMAGNETIC STORM ANALYSIS")
print("--------------------------")

print("Kp data synthetic:", kp_is_synthetic)

print("\nStorm category distribution:")
print(valid_df["storm_category"].value_counts())

print("\nAverage Kp:", round(valid_df["kp"].mean(), 2))

print(
    "Maximum storm level:",
    valid_df["storm_level_number"].max()
)

# 8. Save CSV
csv_path = os.path.join(
    output_dir,
    "day23_geomagnetic_storms_2.csv"
)

valid_df.to_csv(csv_path, index=False)

# 9. Plot
plt.figure(figsize=(12, 6))

plt.step(
    valid_df["timestamp"],
    valid_df["storm_level_number"],
    where="mid",
    label="Geomagnetic Category"
)

plt.yticks(
    [0, 1, 2, 3, 4, 5],
    ["Below G1", "G1", "G2", "G3", "G4", "G5"]
)

plt.title("SolarGuard - Geomagnetic Storm Categories")
plt.xlabel("Timestamp")
plt.ylabel("NOAA G-Scale Category")
plt.grid(True)
plt.legend()
plt.tight_layout()

graph_path = os.path.join(
    output_dir,
    "day23_geomagnetic_storms_2.png"
)

plt.savefig(graph_path)
plt.show()

print("\nFiles saved:")
print(csv_path)
print(graph_path)