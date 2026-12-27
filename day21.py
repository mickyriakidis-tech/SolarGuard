import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# 1. File paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
data_path = os.path.join(BASE_DIR, "data", "space_weather_2.csv")
output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

# 2. Load dataset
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

# 3. Keep valid observations
valid_mask = (
    df["timestamp"].notna()
    & df["speed"].between(0, 3000)
    & df["bz"].between(-100, 100)
)

valid_df = df.loc[valid_mask].copy()

if valid_df.empty:
    raise ValueError("No valid observations found.")

# 4. Calculate descriptive indicators
valid_df["speed_normalized"] = (
    valid_df["speed"] / 1000
).clip(0, 1)

valid_df["bz_southward_indicator"] = (
    -valid_df["bz"]
).clip(lower=0, upper=20) / 20

# 5. Illustrative environmental indicator
valid_df["environmental_indicator"] = (
    0.5 * valid_df["speed_normalized"]
    + 0.5 * valid_df["bz_southward_indicator"]
) * 100

# 6. Illustrative categories
valid_df["indicator_level"] = pd.cut(
    valid_df["environmental_indicator"],
    bins=[-1, 30, 60, 101],
    labels=["LOW", "MEDIUM", "HIGH"]
)

# 7. Print results
print("\nSPACE WEATHER ANALYSIS")
print("----------------------")

print(
    "Average Solar Wind Speed:",
    round(valid_df["speed"].mean(), 2)
)

print(
    "Average IMF Bz:",
    round(valid_df["bz"].mean(), 2)
)

print(
    "Average Environmental Indicator:",
    round(valid_df["environmental_indicator"].mean(), 2)
)

print("\nIndicator distribution:")
print(valid_df["indicator_level"].value_counts())

# 8. Save CSV
csv_path = os.path.join(
    output_dir,
    "day21_space_weather_analysis_2.csv"
)

valid_df.to_csv(csv_path, index=False)

# 9. Create graph
plt.figure(figsize=(12, 6))

plt.plot(
    valid_df["timestamp"],
    valid_df["environmental_indicator"],
    marker="o",
    label="Environmental Indicator"
)

plt.axhline(30, linestyle="--", label="LOW/MEDIUM boundary")
plt.axhline(60, linestyle="--", label="MEDIUM/HIGH boundary")

plt.title("SolarGuard - Space Weather Indicator")
plt.xlabel("Timestamp")
plt.ylabel("Illustrative Indicator (0-100)")
plt.legend()
plt.grid(True)
plt.tight_layout()

graph_path = os.path.join(
    output_dir,
    "day21_space_weather_analysis_2.png"
)

plt.savefig(graph_path)
plt.show()

print("\nFiles saved successfully!")
print(csv_path)
print(graph_path)