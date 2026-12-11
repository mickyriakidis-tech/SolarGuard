import unittest
from tests.test_integration import run_integrated_pipeline

class TestRobustnessSuite(unittest.TestCase):

    def test_01_missing_imf_bz_triggers_invalid_and_review(self):
        res = run_integrated_pipeline({"solar_wind": 500.0, "imf_bz": None, "uncertainty": 0.10})
        self.assertEqual(res["confidence"], "INVALID")
        self.assertTrue(res["requires_human_review"])

    def test_02_high_uncertainty_avoids_overconfident_protective(self):
        res = run_integrated_pipeline({"solar_wind": 750.0, "imf_bz": -14.0, "uncertainty": 0.45})
        self.assertEqual(res["confidence"], "LOW")
        self.assertEqual(res["decision"], "LIMITED")
        self.assertTrue(res["requires_human_review"])

    def test_03_decision_stability_smooth_risk_progression(self):
        scores = [run_integrated_pipeline({"solar_wind": float(w), "imf_bz": -6.0})["risk_score"] for w in range(500, 541, 10)]
        self.assertEqual(scores, sorted(scores))

    def test_04_digital_twin_profile_resource_constraint(self):
        res_high = run_integrated_pipeline({"solar_wind": 760.0, "imf_bz": -14.0}, energy=90.0)
        res_low = run_integrated_pipeline({"solar_wind": 760.0, "imf_bz": -14.0}, energy=12.0)
        self.assertEqual(res_high["decision"], "PROTECTIVE")
        self.assertEqual(res_low["decision"], "LIMITED")

if __name__ == "__main__":
    unittest.main(verbosity=2)