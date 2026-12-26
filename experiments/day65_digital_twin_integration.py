import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs"
OUTPUT.mkdir(exist_ok=True)

telemetry_path = OUTPUT / "day62_telemetry_2.csv"
risk_path = OUTPUT / "day64_risk_analysis_2.csv"
profile_path = OUTPUT / "spacecraft_profile.json"

if not telemetry_path.exists():
    raise FileNotFoundError(f"Missing file: {telemetry_path}")

if not risk_path.exists():
    raise FileNotFoundError(f"Missing file: {risk_path}")

telemetry = pd.read_csv(telemetry_path)
risk = pd.read_csv(risk_path)

# Hypothetical spacecraft profile fallback.
# These values are for simulation only.
if profile_path.exists():
    with open(profile_path, "r", encoding="utf-8") as file:
        profile = json.load(file)
    profile_source = "existing_profile"
else:
    profile = {
        "name": "SolarGuard Demonstration Spacecraft",
        "energy_level": 85,
        "memory_usage": 40,
        "radiation_tolerance": "SIMULATED"
    }
    profile_source = "synthetic_demo_profile"

if telemetry.empty or risk.empty:
    raise ValueError("Input datasets are empty.")

latest_telemetry = telemetry.iloc[-1]
latest_risk = risk.iloc[-1]

def safe_value(value):
    if pd.isna(value):
        return None
    return value

result = {
    "spacecraft_name": profile.get("name", "Unknown"),
    "profile_source": profile_source,
    "simulation_only": True,
    "timestamp": safe_value(
        latest_telemetry.get("time_tag")
    ),
    "solar_wind_speed": safe_value(
        latest_telemetry.get("speed")
    ),
    "imf_bz": safe_value(
        latest_telemetry.get("bz_gsm")
    ),
    "risk_score": safe_value(
        latest_risk.get("risk_score")
    ),
    "risk_category": safe_value(
        latest_risk.get("risk_category")
    ),
    "spacecraft_resources": {
        "energy_level": profile.get("energy_level"),
        "memory_usage": profile.get("memory_usage"),
        "radiation_tolerance": profile.get(
            "radiation_tolerance"
        )
    }
}

json_path = OUTPUT / "day65_digital_twin_2.json"
csv_path = OUTPUT / "day65_digital_twin_2.csv"

with open(json_path, "w", encoding="utf-8") as file:
    json.dump(result, file, indent=4, ensure_ascii=False)

pd.DataFrame([result]).to_csv(csv_path, index=False)

print("DAY 65 COMPLETED")
print("Profile source:", profile_source)
print("JSON:", json_path)
print("CSV:", csv_path)
