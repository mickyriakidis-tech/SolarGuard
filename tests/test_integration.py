import unittest
from digital_twin import SpacecraftDigitalTwin

def run_integrated_pipeline(raw_input: dict, energy: float = 80.0, memory: float = 15.0) -> dict:
    """Ενιαίο pipeline από 01 (Space Weather Data) έως 06 (Digital Twin)."""
    explanations = []

    # 01 & 02: Data Processing & Validation
    if not isinstance(raw_input, dict) or "solar_wind" not in raw_input or "imf_bz" not in raw_input:
        return {
            "risk_score": 0.0,
            "risk_level": "UNKNOWN",
            "confidence": "INVALID",
            "decision": "LIMITED",
            "data_quality": 0.0,
            "requires_human_review": True,
            "explanation": ["Invalid or corrupted input schema", "System status: Decision deferred. Human review required."]
        }

    wind = raw_input.get("solar_wind")
    bz = raw_input.get("imf_bz")
    uncertainty = float(raw_input.get("uncertainty", 0.05))

    if wind is None or bz is None or not isinstance(wind, (int, float)) or not isinstance(bz, (int, float)):
        return {
            "risk_score": 0.0,
            "risk_level": "UNKNOWN",
            "confidence": "INVALID",
            "decision": "LIMITED",
            "data_quality": 0.30,
            "requires_human_review": True,
            "explanation": [
                "Data quality below required threshold",
                "IMF Bz or Solar Wind measurement unavailable",
                "Confidence level: INVALID",
                "System status: Decision deferred. Human review required."
            ]
        }

    if wind < 0 or wind > 3000:
        return {
            "risk_score": 0.0,
            "risk_level": "UNKNOWN",
            "confidence": "INVALID",
            "decision": "LIMITED",
            "data_quality": 0.0,
            "requires_human_review": True,
            "explanation": ["Out-of-bounds physical telemetry rejected", "Human review required."]
        }

    data_quality = 0.95
    explanations.append("Input data passed validation")

    # 03: Risk Assessment Engine (Κλίμακα 0 έως 100)
    wind_factor = max(0.0, min(50.0, (wind - 300.0) / 10.0))
    bz_factor = max(0.0, min(50.0, abs(min(0.0, bz)) * 2.5))
    risk_score = round(min(100.0, wind_factor + bz_factor), 2)

    if risk_score >= 70.0:
        risk_level = "HIGH"
    elif risk_score >= 35.0:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    # 04: Decision Confidence Gate (Επάρκεια στοιχείων)
    if uncertainty > 0.35:
        confidence = "LOW"
        explanations.append("High measurement uncertainty detected")
    elif uncertainty > 0.20:
        confidence = "MEDIUM"
        explanations.append("Moderate measurement uncertainty")
    else:
        confidence = "HIGH"
        explanations.append("Confidence requirements satisfied")

    # 05: Decision Engine & Hard Constraints
    requires_human_review = False
    if energy < 15.0:
        decision = "LIMITED"
        requires_human_review = True
        explanations.append("BLOCKED: Protective mode prevented due to critical battery (<15%)")
    elif confidence == "LOW":
        decision = "LIMITED"
        requires_human_review = True
        explanations.append("Decision deferred to LIMITED mode due to low evidence sufficiency")
    elif risk_score >= 70.0:
        decision = "PROTECTIVE"
        requires_human_review = True
        explanations.append("High solar risk score requires protective spacecraft configuration")
    elif risk_score >= 35.0:
        decision = "LIMITED"
        explanations.append("Elevated solar wind/Bz — operating in conservative LIMITED mode")
    else:
        decision = "NORMAL"
        explanations.append("Nominal space weather conditions")

    # 06: Digital Twin Step Execution
    twin = SpacecraftDigitalTwin("INTEGRATION_TEST_SAT", energy=energy, memory_used=memory)
    twin.simulate_time_step(decision)

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "confidence": confidence,
        "decision": decision,
        "data_quality": data_quality,
        "requires_human_review": requires_human_review,
        "simulated_energy_after": twin.energy,
        "simulated_memory_after": twin.memory_used,
        "explanation": explanations
    }

def validate_result(result: dict):
    required_keys = [
        "risk_score", "risk_level", "confidence", "decision",
        "data_quality", "requires_human_review", "explanation"
    ]
    for key in required_keys:
        assert key in result, f"Missing key: {key}"
    assert isinstance(result["risk_score"], (int, float))
    assert 0 <= result["risk_score"] <= 100
    assert result["confidence"] in ["HIGH", "MEDIUM", "LOW", "INVALID"]
    assert result["decision"] in ["NORMAL", "PROTECTIVE", "LIMITED"]
    assert isinstance(result["requires_human_review"], bool)
    assert isinstance(result["explanation"], list) and len(result["explanation"]) > 0

class TestEndToEndIntegration(unittest.TestCase):

    def test_01_normal_data_pipeline_completion(self):
        res = run_integrated_pipeline({"solar_wind": 380.0, "imf_bz": -2.0, "uncertainty": 0.05})
        validate_result(res)
        self.assertEqual(res["decision"], "NORMAL")
        self.assertFalse(res["requires_human_review"])

    def test_02_elevated_solar_wind_speed(self):
        res = run_integrated_pipeline({"solar_wind": 750.0, "imf_bz": -14.0, "uncertainty": 0.10})
        validate_result(res)
        self.assertGreaterEqual(res["risk_score"], 70.0)
        self.assertEqual(res["decision"], "PROTECTIVE")
        self.assertTrue(res["requires_human_review"])

    def test_03_missing_imf_bz_detection(self):
        res = run_integrated_pipeline({"solar_wind": 450.0, "imf_bz": None, "uncertainty": 0.10})
        validate_result(res)
        self.assertEqual(res["confidence"], "INVALID")
        self.assertTrue(res["requires_human_review"])

    def test_04_high_uncertainty_handling(self):
        res = run_integrated_pipeline({"solar_wind": 680.0, "imf_bz": -10.0, "uncertainty": 0.45})
        validate_result(res)
        self.assertEqual(res["confidence"], "LOW")
        self.assertEqual(res["decision"], "LIMITED")
        self.assertTrue(res["requires_human_review"])

    def test_05_invalid_data_safe_rejection(self):
        res = run_integrated_pipeline({"solar_wind": -999, "imf_bz": "CORRUPTED"})
        validate_result(res)
        self.assertEqual(res["confidence"], "INVALID")
        self.assertEqual(res["decision"], "LIMITED")
        self.assertTrue(res["requires_human_review"])

if __name__ == "__main__":
    unittest.main(verbosity=2)