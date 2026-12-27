from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "outputs"

OUTPUT.mkdir(exist_ok=True)

# --------------------------------------------------
# DBM MODEL PARAMETERS
# --------------------------------------------------

parameters = {
    "model_name": "Drag-Based Model",
    "equation": "dv/dt = -gamma*(v-w)*abs(v-w)",
    "description": (
        "Simplified CME propagation model "
        "under a constant solar wind speed."
    ),
    "parameters": {
        "initial_cme_speed_km_s": 1000,
        "solar_wind_speed_km_s": 400,
        "drag_parameter_per_km": 0.0000002,
        "initial_distance_solar_radii": 20
    },
    "assumptions": [
        "Constant solar wind speed",
        "Constant drag parameter",
        "Radial CME propagation",
        "Simplified one-dimensional motion"
    ],
    "limitations": [
        "Does not represent full CME geometry",
        "Does not model changing solar wind conditions",
        "Parameters require scientific justification"
    ]
}

output_path = OUTPUT / "day31_dbm_parameters_2.json"

with open(
    output_path,
    "w",
    encoding="utf-8"
) as file:
    json.dump(
        parameters,
        file,
        indent=4,
        ensure_ascii=False
    )

print("DAY 31 COMPLETED")
print("DBM parameters saved:", output_path)