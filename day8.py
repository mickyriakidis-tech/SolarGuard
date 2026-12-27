import os
import pandas as pd
import matplotlib.pyplot as plt

# Find project directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load CSV
file_path = os.path.join(
    BASE_DIR,
    "data",
    "space_weather.csv"
)

df = pd.read_csv(file_path)

df["timestamp"] = pd.to_datetime(df["timestamp"])
df["speed"] = pd.to_numeric(df["speed"])

# Statistical calculations
average_speed = df["speed"].mean()
maximum_speed = df["speed"].max()
minimum_speed = df["speed"].min()
standard_deviation = df["speed"].std()
median_speed = df["speed"].median()

# Display results
print("SOLAR WIND STATISTICAL ANALYSIS")
print("--------------------------------")

print(f"Mean: {average_speed:.2f} km/s")
print(f"Maximum: {maximum_speed:.2f} km/s")
print(f"Minimum: {minimum_speed:.2f} km/s")
print(f"Median: {median_speed:.2f} km/s")
print(f"Standard deviation: {standard_deviation:.2f} km/s")

# Create visualization
plt.figure(figsize=(11, 6))

plt.plot(
    df["timestamp"],
    df["speed"],
    marker="o",
    linewidth=2,
    label="Solar Wind Speed"
)

plt.axhline(
    average_speed,
    linestyle="--",
    label="Average Speed"
)

plt.title("Solar Wind Statistical Analysis")
plt.xlabel("Timestamp")
plt.ylabel("Speed (km/s)")

plt.legend()
plt.grid(True)
plt.xticks(rotation=45)
plt.tight_layout()

# Save graph
output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

output_path = os.path.join(
    output_dir,
    "day8_analysis.png"
)

plt.savefig(output_path)
plt.show()

print("\nAnalysis completed!")
print("Graph saved:", output_path)