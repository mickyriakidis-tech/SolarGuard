from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "outputs"

OUTPUT.mkdir(exist_ok=True)

PARAM_PATH = OUTPUT / "day31_dbm_parameters_2.json"

if not PARAM_PATH.exists():
    raise FileNotFoundError(PARAM_PATH)

with open(
    PARAM_PATH,
    "r",
    encoding="utf-8"
) as file:
    config = json.load(file)

params = config["parameters"]

v0 = float(params["initial_cme_speed_km_s"])
w = float(params["solar_wind_speed_km_s"])
gamma = float(params["drag_parameter_per_km"])

# Initial distance
distance0 = (
    float(params["initial_distance_solar_radii"])
    * 695700
)

# Simulation settings
dt = 60
duration_hours = 72

steps = int(
    duration_hours * 3600 / dt
)

time_values = []
velocity_values = []
distance_values = []

v = v0
distance = distance0

# --------------------------------------------------
# DBM EULER INTEGRATION
# --------------------------------------------------

for step in range(steps + 1):

    t = step * dt

    time_values.append(t / 3600)
    velocity_values.append(v)
    distance_values.append(distance / 695700)

    acceleration = (
        -gamma * (v - w) * abs(v - w)
    )

    # Euler update
    v_new = v + acceleration * dt

    # Prevent nonphysical negative velocity
    v_new = max(0, v_new)

    distance_new = (
        distance + v * dt
    )

    v = v_new
    distance = distance_new

# --------------------------------------------------
# DATAFRAME
# --------------------------------------------------

results = pd.DataFrame({
    "time_hours": time_values,
    "velocity_km_s": velocity_values,
    "distance_solar_radii": distance_values
})

# --------------------------------------------------
# EXPORT
# --------------------------------------------------

csv_path = OUTPUT / "day32_dbm_simulation_2.csv"
plot_path = OUTPUT / "day32_dbm_simulation_2.png"

results.to_csv(
    csv_path,
    index=False
)

# --------------------------------------------------
# PLOT
# --------------------------------------------------

fig, axes = plt.subplots(
    2,
    1,
    figsize=(10, 8)
)

axes[0].plot(
    results["time_hours"],
    results["velocity_km_s"]
)

axes[0].set_title("CME Velocity - DBM")
axes[0].set_ylabel("Velocity (km/s)")
axes[0].grid(alpha=0.3)

axes[1].plot(
    results["time_hours"],
    results["distance_solar_radii"]
)

axes[1].set_title("CME Distance - DBM")
axes[1].set_xlabel("Time (hours)")
axes[1].set_ylabel("Distance (Solar Radii)")
axes[1].grid(alpha=0.3)

plt.tight_layout()

plt.savefig(
    plot_path,
    dpi=150
)

plt.close()

print("DAY 32 COMPLETED")
print("Initial velocity:", v0)
print("Final velocity:", v)
print("Final distance:", distance / 695700)
print("CSV:", csv_path)
print("Plot:", plot_path)