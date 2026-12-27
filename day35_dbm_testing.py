import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

OUTPUT_DIR = Path("outputs")
PARAMETERS_FILE = OUTPUT_DIR / "day31_dbm_parameters_2.json"

OUTPUT_DIR.mkdir(exist_ok=True)

# --------------------------------------------------
# 1. LOAD PARAMETERS
# --------------------------------------------------

if not PARAMETERS_FILE.exists():
    raise FileNotFoundError(f"Missing file: {PARAMETERS_FILE}")

with open(PARAMETERS_FILE, "r", encoding="utf-8") as file:
    data = json.load(file)

parameters = data.get("parameters")

if not isinstance(parameters, dict):
    raise ValueError("Το JSON δεν περιέχει έγκυρο 'parameters'.")

required = [
    "initial_cme_speed_km_s",
    "solar_wind_speed_km_s",
    "drag_parameter_per_km",
    "initial_distance_solar_radii"
]

missing = [key for key in required if key not in parameters]

if missing:
    raise KeyError(f"Missing parameters: {missing}")

v0 = float(parameters["initial_cme_speed_km_s"])
w = float(parameters["solar_wind_speed_km_s"])
gamma = float(parameters["drag_parameter_per_km"])
initial_distance_rsun = float(
    parameters["initial_distance_solar_radii"]
)

if v0 <= 0 or w <= 0 or gamma <= 0 or initial_distance_rsun <= 0:
    raise ValueError("Οι φυσικές παράμετροι πρέπει να είναι θετικές.")

RSUN_KM = 695700.0
initial_distance_km = initial_distance_rsun * RSUN_KM

DURATION_HOURS = 72
TIME_STEPS = [120, 60, 30]


# --------------------------------------------------
# 2. DBM SIMULATION
# --------------------------------------------------

def simulate_dbm(dt_seconds):
    total_seconds = DURATION_HOURS * 3600

    if total_seconds % dt_seconds != 0:
        raise ValueError("Το χρονικό βήμα δεν διαιρεί ακριβώς τη διάρκεια.")

    steps = total_seconds // dt_seconds

    time_seconds = np.arange(steps + 1) * dt_seconds
    velocity = np.zeros(steps + 1)
    distance = np.zeros(steps + 1)

    velocity[0] = v0
    distance[0] = initial_distance_km

    for i in range(steps):
        relative_speed = velocity[i] - w

        acceleration = (
            -gamma
            * relative_speed
            * abs(relative_speed)
        )

        velocity_next = (
            velocity[i] + acceleration * dt_seconds
        )

        # The drag model approaches the solar wind speed.
        # This guard prevents numerical overshoot below w.
        if v0 >= w:
            velocity_next = max(velocity_next, w)
        else:
            velocity_next = min(velocity_next, w)

        distance[i + 1] = (
            distance[i] + velocity[i] * dt_seconds
        )

        velocity[i + 1] = velocity_next

    return pd.DataFrame({
        "time_hours": time_seconds / 3600,
        "velocity_km_s": velocity,
        "distance_km": distance,
        "distance_solar_radii": distance / RSUN_KM
    })


# --------------------------------------------------
# 3. RUN DIFFERENT TIME STEPS
# --------------------------------------------------

simulation_frames = []
summary_rows = []

for dt in TIME_STEPS:
    simulation = simulate_dbm(dt)
    simulation["time_step_seconds"] = dt

    simulation_frames.append(simulation)

    final = simulation.iloc[-1]

    summary_rows.append({
        "model": "DBM",
        "time_step_seconds": dt,
        "final_velocity_km_s": final["velocity_km_s"],
        "final_distance_km": final["distance_km"],
        "final_distance_solar_radii":
            final["distance_solar_radii"]
    })

all_simulations = pd.concat(
    simulation_frames,
    ignore_index=True
)


# --------------------------------------------------
# 4. CONSTANT-SPEED BASELINE
# --------------------------------------------------

total_seconds = DURATION_HOURS * 3600

baseline_distance = (
    initial_distance_km + v0 * total_seconds
)

summary_rows.append({
    "model": "Constant Speed",
    "time_step_seconds": np.nan,
    "final_velocity_km_s": v0,
    "final_distance_km": baseline_distance,
    "final_distance_solar_radii":
        baseline_distance / RSUN_KM
})

summary = pd.DataFrame(summary_rows)


# --------------------------------------------------
# 5. NUMERICAL DIFFERENCE ANALYSIS
# --------------------------------------------------

reference = summary.loc[
    summary["time_step_seconds"] == 30,
    "final_distance_km"
].iloc[0]

summary["distance_difference_from_30s_km"] = (
    summary["final_distance_km"] - reference
)

summary["distance_difference_percent"] = (
    summary["distance_difference_from_30s_km"].abs()
    / abs(reference)
    * 100
)

summary.to_csv(
    OUTPUT_DIR / "day35_dbm_testing_summary_2.csv",
    index=False
)

all_simulations.to_csv(
    OUTPUT_DIR / "day35_dbm_testing_curves_2.csv",
    index=False
)


# --------------------------------------------------
# 6. PLOT VELOCITY
# --------------------------------------------------

plt.figure(figsize=(10, 6))

for dt in TIME_STEPS:
    subset = all_simulations[
        all_simulations["time_step_seconds"] == dt
    ]

    plt.plot(
        subset["time_hours"],
        subset["velocity_km_s"],
        label=f"DBM dt={dt}s"
    )

plt.axhline(
    v0,
    linestyle="--",
    label="Constant-speed baseline"
)

plt.xlabel("Time (hours)")
plt.ylabel("Velocity (km/s)")
plt.title("DBM Numerical Time-Step Comparison")
plt.grid(True)
plt.legend()
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "day35_dbm_velocity_comparison_2.png",
    dpi=150
)

plt.close()


# --------------------------------------------------
# 7. PLOT DISTANCE
# --------------------------------------------------

plt.figure(figsize=(10, 6))

for dt in TIME_STEPS:
    subset = all_simulations[
        all_simulations["time_step_seconds"] == dt
    ]

    plt.plot(
        subset["time_hours"],
        subset["distance_solar_radii"],
        label=f"DBM dt={dt}s"
    )

plt.xlabel("Time (hours)")
plt.ylabel("Distance (Solar radii)")
plt.title("DBM Propagation Distance")
plt.grid(True)
plt.legend()
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "day35_dbm_distance_comparison_2.png",
    dpi=150
)

plt.close()


# --------------------------------------------------
# 8. REPORT
# --------------------------------------------------

report = [
    "SOLARGUARD - DAY 35 DBM TESTING",
    "",
    f"Initial CME speed: {v0} km/s",
    f"Solar wind speed: {w} km/s",
    f"Drag parameter: {gamma} 1/km",
    f"Simulation duration: {DURATION_HOURS} hours",
    "",
    "RESULTS:",
    summary.to_string(index=False),
    "",
    "NOTES:",
    "- The 30-second simulation is used as a numerical reference.",
    "- Differences between time steps indicate numerical sensitivity.",
    "- The constant-speed model is a simple baseline.",
    "- Numerical convergence does not establish physical accuracy.",
    "- No real CME arrival prediction is produced."
]

with open(
    OUTPUT_DIR / "day35_dbm_testing_report_2.txt",
    "w",
    encoding="utf-8"
) as file:
    file.write("\n".join(report))

print("\nDAY 35 SUMMARY")
print(summary.to_string(index=False))
print("\nDAY 35 COMPLETED.")