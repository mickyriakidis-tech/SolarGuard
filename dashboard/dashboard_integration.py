import sys
from pathlib import Path

CURR_DIR = Path(__file__).resolve().parent
ROOT_DIR = CURR_DIR.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from dashboard.data_loader import load_csv
from tests.test_integration import run_integrated_pipeline

def get_integrated_dashboard_state(solar_wind: float, imf_bz: float | None, uncertainty: float, energy: float) -> dict:
    """Εκτελεί το ενοποιημένο pipeline και επιστρέφει επαληθευμένα δεδομένα για όλες τις ενότητες."""
    pipeline_out = run_integrated_pipeline(
        {"solar_wind": solar_wind, "imf_bz": imf_bz, "uncertainty": uncertainty},
        energy=energy
    )
    return {
        "pipeline": pipeline_out,
        "robustness_df": load_csv("robustness_results.csv", "outputs"),
        "stability_df": load_csv("decision_stability.csv", "outputs"),
        "noise_df": load_csv("noise_experiments.csv", "outputs"),
        "digital_twin_df": load_csv("digital_twin_robustness.csv", "outputs"),
        "benchmark_df": load_csv("benchmark_results.csv", "data"),
        "ablation_df": load_csv("ablation_results.csv", "data"),
        "audit_df": load_csv("solarguard_audit.csv", "data")
    }