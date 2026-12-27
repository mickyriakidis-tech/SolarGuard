import os
from os.path import exists

import pandas as pd
import matplotlib.pyplot as plt


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

file_path = os.path.join(
    BASE_DIR,
    "data",
    "space_weather.csv"
)

print("Looking for:", file_path)
print("File exists:",
os.path.exists(file_path))
df = pd.read_csv(file_path)

print("CSV loaded successfully!")
print(df.head())

df["timestamp"] = pd.to_datetime(df["timestamp"])

plt.figure(figsize=(10, 5))

plt.plot(
    df["timestamp"],
    df["speed"],
    marker="o",
    label="Solar Wind Speed"
)

plt.title("Solar Wind Speed Over Time")
plt.xlabel("Timestamp")
plt.ylabel("Speed (km/s)")
plt.grid(True)
plt.legend()
plt.xticks(rotation=45)
plt.tight_layout()

output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

plt.savefig(os.path.join(output_dir, "day7_graph.png"))

plt.show()

print("Graph saved successfully!")