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

# 3. Add Kp if it does not exist
kp_is_synthetic = "kp" not in df.columns

if kp_is_synthetic:
    print("NOTICE: Creating synthetic educational Kp values.")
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

# 4. Validate observations
valid_mask = (
    df["timestamp"].notna()
    & df["speed"].between(0, 3000)
    & df["bz"].between(-100, 100)
    & df["kp"].between(0, 9)
)

valid_df = df.loc[valid_mask].copy()

if valid_df.empty:
    raise ValueError("No valid observations available.")

# 5. Kp activity categories
def classify_kp(kp):
    if kp < 4:
        return "LOW"
    elif kp < 5:
        return "MODERATE"
    elif kp < 7:
        return "ACTIVE"
    else:
        return "HIGH"

valid_df["kp_category"] = valid_df["kp"].apply(
    classify_kp
)

# 6. Illustrative combined indicator
valid_df["speed_component"] = (
    valid_df["speed"] / 1000
).clip(0, 1) * 100

valid_df["bz_component"] = (
    -valid_df["bz"]
).clip(0, 20) / 20 * 100

valid_df["kp_component"] = (
    valid_df["kp"] / 9
) * 100

valid_df["combined_indicator"] = (
    0.30 * valid_df["speed_component"]
    + 0.30 * valid_df["bz_component"]
    + 0.40 * valid_df["kp_component"]
)

# 7. Results
print("\nSOLARGUARD - Kp ANALYSIS")
print("------------------------")
print("Kp data synthetic:", kp_is_synthetic)
print("Average Kp:", round(valid_df["kp"].mean(), 2))
print(
    "Maximum Kp:",
    round(valid_df["kp"].max(), 2)
)
print(
    "Average combined indicator:",
    round(valid_df["combined_indicator"].mean(), 2)
)

print("\nKp category distribution:")
print(valid_df["kp_category"].value_counts())

# 8. Save CSV
csv_path = os.path.join(
    output_dir,
    "day22_kp_analysis_2.csv"
)

valid_df.to_csv(csv_path, index=False)

# 9. Plot Kp
plt.figure(figsize=(12, 6))

plt.plot(
    valid_df["timestamp"],
    valid_df["kp"],
    marker="o",
    label="Kp Index"
)

plt.axhline(5, linestyle="--", label="Kp 5")
plt.axhline(7, linestyle="--", label="Kp 7")

plt.title("SolarGuard - Geomagnetic Activity")
plt.xlabel("Timestamp")
plt.ylabel("Kp Index")
plt.ylim(0, 9)
plt.grid(True)
plt.legend()
plt.tight_layout()

graph_path = os.path.join(
    output_dir,
    "day22_kp_analysis_2.png"
)

plt.savefig(graph_path)
plt.show()

print("\nSaved:")
print(csv_path)
print(graph_path)