import csv
import unittest
from pathlib import Path
from dashboard.data_loader import load_csv
from dashboard.dashboard_integration import get_integrated_dashboard_state

OUT_CSV = Path("outputs/dashboard_test_results.csv")

class TestFinalDashboard(unittest.TestCase):
    results_log = []

    @classmethod
    def tearDownClass(cls):
        OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
        with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["category", "test_name", "status", "details"])
            writer.writeheader()
            writer.writerows(cls.results_log)

    def record(self, cat, name, ok, details):
        self.results_log.append({"category": cat, "test_name": name, "status": "PASS" if ok else "FAIL", "details": details})

    def test_01_data_loading_and_schema(self):
        df = load_csv("robustness_results.csv", "outputs")
        expected = {"scenario", "baseline_a_decision", "solarguard_decision", "solarguard_confidence"}
        ok = (not df.empty) and expected.issubset(set(df.columns))
        self.record("A. Data Tests", "Load robustness_results.csv & verify columns", ok, f"Rows: {len(df)}")
        self.assertTrue(ok)

    def test_02_missing_file_graceful_handling(self):
        df = load_csv("non_existent_file.csv", "outputs")
        ok = df.empty
        self.record("A. Data Tests", "Missing file returns empty DataFrame without crash", ok, "Handled safely")
        self.assertTrue(ok)

    def test_03_decision_and_confidence_display(self):
        state = get_integrated_dashboard_state(760.0, -14.0, 0.10, 85.0)
        pipe = state["pipeline"]
        ok = (pipe["risk_score"] >= 70.0) and (pipe["confidence"] == "HIGH") and (len(pipe["explanation"]) > 0)
        self.record("C. Decision Tests", "Risk Score, Confidence & Explanation populated", ok, f"Decision: {pipe['decision']}")
        self.assertTrue(ok)

    def test_04_insufficient_data_human_review(self):
        state = get_integrated_dashboard_state(500.0, None, 0.10, 85.0)
        pipe = state["pipeline"]
        ok = (pipe["confidence"] == "INVALID") and (pipe["requires_human_review"] is True)
        self.record("D. Scientific Reliability", "Missing data triggers INVALID & Human Review", ok, "Prevented unjustified action")
        self.assertTrue(ok)

if __name__ == "__main__":
    unittest.main(verbosity=2)
