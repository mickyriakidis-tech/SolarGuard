import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# 1. Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

# 2. Educational CME scenarios
# These are hypothetical examples, NOT real CME observations.

cme_data = {
    "scenario": [
        "CME_A",
        "CME_B",
        "CME_C",
        "CME_D",
        "CME_E"
    ],
    "speed_km_s": [
        400,
        600,
        900,
        1200,
        1500
    ],
    "distance_million_km": [
        100,
        100,
        100,
        100,
        100
    ]
}

df = pd.DataFrame(cme_data)

# 3. Estimate travel time
# Simplified constant-speed calculation.
# Real CME propagation is more complicated.

df["travel_time_hours"] = (
    df["distance_million_km"] * 1_000_000
    / df["speed_km_s"]
    / 3600
)

# 4. Classify speed for educational analysis
def classify_cme_speed(speed):
    if speed < 500:
        return "SLOW"
    elif speed < 1000:
        return "MODERATE"
    else:
        return "FAST"

df["speed_category"] = df["speed_km_s"].apply(
    classify_cme_speed
)

# 5. Display results
print("\nSOLARGUARD CME ANALYSIS")
print("-----------------------")

print(df.to_string(index=False))

print("\nAverage hypothetical travel time:")
print(
    round(df["travel_time_hours"].mean(), 2),
    "hours"
)

# 6. Save CSV
csv_path = os.path.join(
    output_dir,
    "day24_cme_analysis_2.csv"
)

df.to_csv(csv_path, index=False)

# 7. Plot travel time
plt.figure(figsize=(10, 6))

plt.bar(
    df["scenario"],
    df["travel_time_hours"]
)

plt.title("SolarGuard - Hypothetical CME Travel Time")
plt.xlabel("CME Scenario")
plt.ylabel("Simplified Travel Time (hours)")
plt.grid(axis="y")
plt.tight_layout()

graph_path = os.path.join(
    output_dir,
    "day24_cme_analysis_2.png"
)

plt.savefig(graph_path)
plt.show()

print("\nFiles saved successfully!")
print(csv_path)
print(graph_path)