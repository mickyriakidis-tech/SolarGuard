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

twin_path = OUTPUT / "day65_digital_twin_2.json"

for path in [telemetry_path, risk_path, twin_path]:
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")

telemetry = pd.read_csv(telemetry_path)
risk = pd.read_csv(risk_path)

with open(twin_path, "r", encoding="utf-8") as file:
    twin = json.load(file)

if telemetry.empty or risk.empty:
    raise ValueError("Input data is empty.")

latest_telemetry = telemetry.iloc[-1]
latest_risk = risk.iloc[-1]

quality = str(
    latest_telemetry.get("data_quality", "UNKNOWN")
).upper()

risk_score = pd.to_numeric(
    latest_risk.get("risk_score"),
    errors="coerce"
)

reasons = []

# Conservative evidence gate.
if quality not in ["GOOD", "VALID", "ACCEPTABLE"]:
    status = "HUMAN_REVIEW"
    action = "LIMITED"
    confidence = "LOW"
    reasons.append("Data quality is insufficient or unrecognized.")

elif pd.isna(risk_score):
    status = "HUMAN_REVIEW"
    action = "LIMITED"
    confidence = "LOW"
    reasons.append("Risk score is unavailable.")

else:
    if risk_score >= 60:
        status = "RECOMMENDATION"
        action = "PROTECTIVE"
        confidence = "MEDIUM"
        reasons.append(
            "Illustrative risk indicator is elevated."
        )
    elif risk_score >= 30:
        status = "RECOMMENDATION"
        action = "LIMITED"
        confidence = "MEDIUM"
        reasons.append(
            "Illustrative risk indicator is moderate."
        )
    else:
        status = "RECOMMENDATION"
        action = "NORMAL"
        confidence = "MEDIUM"
        reasons.append(
            "Illustrative risk indicator is low."
        )

result = {
    "status": status,
    "recommended_action": action,
    "evidence_confidence": confidence,
    "risk_score": (
        None if pd.isna(risk_score) else float(risk_score)
    ),
    "data_quality": quality,
    "spacecraft": twin.get("spacecraft_name"),
    "simulation_only": True,
    "human_authority_required": True,
    "explanation": reasons
}

json_path = OUTPUT / "day66_decision_gate_2.json"
csv_path = OUTPUT / "day66_decision_gate_2.csv"

with open(json_path, "w", encoding="utf-8") as file:
    json.dump(result, file, indent=4, ensure_ascii=False)

pd.DataFrame([result]).to_csv(csv_path, index=False)

print("DAY 66 COMPLETED")
print(json.dumps(result, indent=4, ensure_ascii=False))
