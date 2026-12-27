import os
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

file_path = os.path.join(
    BASE_DIR, "data", "space_weather_2.csv"
)

df = pd.read_csv(file_path)

df["timestamp"] = pd.to_datetime(df["timestamp"])
df["speed"] = pd.to_numeric(df["speed"])
df["bz"] = pd.to_numeric(df["bz"])

print("SOLAR WIND AND IMF BZ ANALYSIS")
print("--------------------------------")

print("\nSolar Wind Speed:")
print("Mean:", df["speed"].mean())
print("Maximum:", df["speed"].max())
print("Minimum:", df["speed"].min())

print("\nIMF Bz:")
print("Mean:", df["bz"].mean())
print("Minimum:", df["bz"].min())
print("Maximum:", df["bz"].max())

correlation = df["speed"].corr(df["bz"])

print("\nCorrelation:")
print(f"Speed-Bz correlation: {correlation:.3f}")

fig, ax1 = plt.subplots(figsize=(12, 6))

ax1.plot(
    df["timestamp"],
    df["speed"],
    marker="o",
    label="Solar Wind Speed"
)

ax1.set_xlabel("Timestamp")
ax1.set_ylabel("Speed (km/s)")
ax1.tick_params(axis="x", rotation=45)

ax2 = ax1.twinx()

ax2.plot(
    df["timestamp"],
    df["bz"],
    marker="s",
    linestyle="--",
    label="IMF Bz"
)

ax2.axhline(0, linestyle=":", alpha=0.7)
ax2.set_ylabel("IMF Bz (nT)")

plt.title("Solar Wind Speed and IMF Bz")

lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()

ax1.legend(lines1 + lines2, labels1 + labels2)

plt.tight_layout()

output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

output_path = os.path.join(
    output_dir, "day9_comparison.png"
)

plt.savefig(output_path)
plt.show()

print("\nAnalysis completed!")
print("Graph saved:", output_path)