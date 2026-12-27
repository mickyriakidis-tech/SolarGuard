from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "outputs"

OUTPUT.mkdir(exist_ok=True)

# --------------------------------------------------
# SIMULATION FUNCTION
# --------------------------------------------------

def simulate_dbm(
    initial_speed,
    solar_wind_speed,
    gamma,
    duration_hours=72,
    dt=60
):

    steps = int(
        duration_hours * 3600 / dt
    )

    velocity = float(initial_speed)

    time_values = []
    velocity_values = []

    for step in range(steps + 1):

        time_values.append(
            step * dt / 3600
        )

        velocity_values.append(
            velocity
        )

        acceleration = (
            -gamma
            * (velocity - solar_wind_speed)
            * abs(velocity - solar_wind_speed)
        )

        velocity = max(
            0,
            velocity + acceleration * dt
        )

    return pd.DataFrame({
        "time_hours": time_values,
        "velocity_km_s": velocity_values
    })


# --------------------------------------------------
# SCENARIOS
# --------------------------------------------------

scenarios = [
    {
        "name": "Slow Solar Wind",
        "initial_speed": 1000,
        "wind_speed": 300,
        "gamma": 2e-7
    },
    {
        "name": "Moderate Solar Wind",
        "initial_speed": 1000,
        "wind_speed": 400,
        "gamma": 2e-7
    },
    {
        "name": "Fast Solar Wind",
        "initial_speed": 1000,
        "wind_speed": 600,
        "gamma": 2e-7
    }
]

all_results = []

# --------------------------------------------------
# RUN SCENARIOS
# --------------------------------------------------

for scenario in scenarios:

    result = simulate_dbm(
        initial_speed=scenario["initial_speed"],
        solar_wind_speed=scenario["wind_speed"],
        gamma=scenario["gamma"]
    )

    result["scenario"] = scenario["name"]

    all_results.append(result)

combined = pd.concat(
    all_results,
    ignore_index=True
)

# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

summary = (
    combined.groupby("scenario")
    .agg(
        initial_velocity=("velocity_km_s", "first"),
        final_velocity=("velocity_km_s", "last"),
        mean_velocity=("velocity_km_s", "mean")
    )
    .reset_index()
)

# --------------------------------------------------
# EXPORT
# --------------------------------------------------

csv_path = OUTPUT / "day33_cme_scenarios_2.csv"
summary_path = OUTPUT / "day33_cme_summary_2.csv"
plot_path = OUTPUT / "day33_cme_scenarios_2.png"

combined.to_csv(
    csv_path,
    index=False
)

summary.to_csv(
    summary_path,
    index=False
)

# --------------------------------------------------
# VISUALIZATION
# --------------------------------------------------

plt.figure(figsize=(10, 6))

for scenario_name in combined["scenario"].unique():

    subset = combined[
        combined["scenario"] == scenario_name
    ]

    plt.plot(
        subset["time_hours"],
        subset["velocity_km_s"],
        label=scenario_name
    )

plt.title("CME Velocity Under Different Solar Wind Scenarios")
plt.xlabel("Time (hours)")
plt.ylabel("Velocity (km/s)")
plt.legend()
plt.grid(alpha=0.3)

plt.tight_layout()

plt.savefig(
    plot_path,
    dpi=150
)

plt.close()

print("DAY 33 COMPLETED")
print(summary.to_string(index=False))
print("CSV:", csv_path)
print("Summary:", summary_path)
print("Plot:", plot_path)