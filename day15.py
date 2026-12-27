import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

file_path = os.path.join(
    BASE_DIR, "data", "space_weather_2.csv"
)

df = pd.read_csv(file_path)

# Validate required column
if "speed" not in df.columns:
    raise ValueError("Missing speed column")

df["speed"] = pd.to_numeric(
    df["speed"], errors="coerce"
)

speed = df["speed"].dropna()

if len(speed) < 2:
    raise ValueError(
        "At least two valid speed measurements are required"
    )

# Statistical analysis
mean_speed = speed.mean()
std_speed = speed.std()
variance = speed.var()
min_speed = speed.min()
max_speed = speed.max()
data_range = max_speed - min_speed

# Coefficient of Variation
if mean_speed != 0:
    cv = std_speed / abs(mean_speed) * 100
else:
    cv = np.nan

print("SOLARGUARD - UNCERTAINTY ASSESSMENT")
print("-----------------------------------")

print(f"Mean Speed: {mean_speed:.2f} km/s")
print(f"Standard Deviation: {std_speed:.2f} km/s")
print(f"Variance: {variance:.2f}")
print(f"Minimum: {min_speed:.2f} km/s")
print(f"Maximum: {max_speed:.2f} km/s")
print(f"Range: {data_range:.2f} km/s")
print(f"Coefficient of Variation: {cv:.2f}%")

# Visualize measurements and mean
plt.figure(figsize=(11, 6))

plt.plot(
    speed.reset_index(drop=True),
    marker="o",
    label="Solar Wind Speed"
)

plt.axhline(
    mean_speed,
    linestyle="--",
    label="Mean Speed"
)

plt.axhline(
    mean_speed + std_speed,
    linestyle=":",
    label="Mean + 1 SD"
)

plt.axhline(
    mean_speed - std_speed,
    linestyle=":",
    label="Mean - 1 SD"
)

plt.title("Solar Wind Speed - Variability Analysis")
plt.xlabel("Measurement Index")
plt.ylabel("Speed (km/s)")
plt.legend()
plt.grid(True)
plt.tight_layout()

output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

output_path = os.path.join(
    output_dir, "day15_uncertainty.png"
)

plt.savefig(output_path)
plt.show()

# Save numerical results
results = pd.DataFrame([{
    "mean_speed": mean_speed,
    "std_speed": std_speed,
    "variance": variance,
    "min_speed": min_speed,
    "max_speed": max_speed,
    "range": data_range,
    "coefficient_of_variation": cv
}])

csv_path = os.path.join(
    output_dir, "day15_uncertainty_results.csv"
)

results.to_csv(csv_path, index=False)

print("\nAnalysis completed!")
print("Graph saved:", output_path)
print("Results saved:", csv_path)