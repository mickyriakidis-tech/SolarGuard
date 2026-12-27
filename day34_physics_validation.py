import json
from pathlib import Path
import pandas as pd

OUTPUT_DIR = Path("outputs")
PARAMETERS_FILE = OUTPUT_DIR / "day31_dbm_parameters_2.json"

OUTPUT_DIR.mkdir(exist_ok=True)

# --------------------------------------------------
# 1. LOAD PARAMETERS
# --------------------------------------------------

if not PARAMETERS_FILE.exists():
    raise FileNotFoundError(
        f"Δεν βρέθηκε το αρχείο: {PARAMETERS_FILE}"
    )

with open(PARAMETERS_FILE, "r", encoding="utf-8") as file:
    data = json.load(file)

if "parameters" not in data:
    raise KeyError(
        "Το JSON δεν περιέχει το πεδίο 'parameters'."
    )

parameters = data["parameters"]


# --------------------------------------------------
# 2. EXTRACT PHYSICAL PARAMETERS
# --------------------------------------------------

v0 = float(parameters["initial_cme_speed_km_s"])

solar_wind = float(
    parameters["solar_wind_speed_km_s"]
)

gamma = float(
    parameters["drag_parameter_per_km"]
)

initial_distance = float(
    parameters["initial_distance_solar_radii"]
)


# --------------------------------------------------
# 3. VALIDATION CHECKS
# --------------------------------------------------

checks = [
    {
        "parameter": "Initial CME speed",
        "value": v0,
        "unit": "km/s",
        "valid": v0 > 0,
        "explanation": "Initial CME speed must be positive."
    },
    {
        "parameter": "Solar wind speed",
        "value": solar_wind,
        "unit": "km/s",
        "valid": solar_wind > 0,
        "explanation": "Solar wind speed must be positive."
    },
    {
        "parameter": "Drag parameter gamma",
        "value": gamma,
        "unit": "1/km",
        "valid": gamma > 0,
        "explanation": "Drag parameter must be positive."
    },
    {
        "parameter": "Initial distance",
        "value": initial_distance,
        "unit": "Solar radii",
        "valid": initial_distance > 0,
        "explanation": "Initial distance must be positive."
    }
]

results = pd.DataFrame(checks)

results["status"] = results["valid"].map({
    True: "PASS",
    False: "FAIL"
})

print("\nPHYSICS PARAMETER VALIDATION")
print(results.to_string(index=False))


# --------------------------------------------------
# 4. SAVE VALIDATION RESULTS
# --------------------------------------------------

results.to_csv(
    OUTPUT_DIR / "day34_physics_validation_2.csv",
    index=False
)


# --------------------------------------------------
# 5. SAVE REPORT
# --------------------------------------------------

all_valid = bool(results["valid"].all())

report_lines = [
    "SOLARGUARD - DAY 34 PHYSICS VALIDATION",
    "",
    f"Model: {data.get('model_name', 'Unknown')}",
    f"Initial CME speed: {v0} km/s",
    f"Solar wind speed: {solar_wind} km/s",
    f"Drag parameter: {gamma} 1/km",
    f"Initial distance: {initial_distance} solar radii",
    "",
    f"Overall result: {'PASS' if all_valid else 'FAIL'}",
    "",
    "MODEL EQUATION:",
    data.get("equation", "Not specified"),
    "",
    "ASSUMPTIONS:"
]

for assumption in data.get("assumptions", []):
    report_lines.append(f"- {assumption}")

report_lines.extend([
    "",
    "LIMITATIONS:"
])

for limitation in data.get("limitations", []):
    report_lines.append(f"- {limitation}")

report_lines.extend([
    "",
    "SCIENTIFIC NOTE:",
    "Passing parameter checks does not prove physical accuracy.",
    "Parameter calibration and numerical validation are separate tasks."
])

with open(
    OUTPUT_DIR / "day34_physics_validation_report_2.txt",
    "w",
    encoding="utf-8"
) as file:
    file.write("\n".join(report_lines))


# --------------------------------------------------
# 6. FINAL STATUS
# --------------------------------------------------

if not all_valid:
    raise ValueError(
        "Physics validation failed. Check the CSV report."
    )

print("\nDAY 33 COMPLETED.")