import csv
import math
import random
from pathlib import Path

DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUT_CSV = DATA_DIR / "space_weather_physics_2.csv"

def compute_physical_coupling(wind_kms: float, bz_nt: float, by_nt: float, density_cm3: float) -> dict:
    # 1. Δυναμική πίεση ηλιακού ανέμου (nPa): P_dyn ≈ 1.6726e-6 * n * v^2
    dynamic_pressure_npa = round(1.6726e-6 * density_cm3 * (wind_kms ** 2), 3)

    # 2. Εγκάρσιο μαγνητικό πεδίο B_T (nT) και γωνία ρολογιού theta_c (IMF clock angle)
    bt = math.sqrt(by_nt ** 2 + bz_nt ** 2)
    theta_c = math.atan2(abs(by_nt), bz_nt) if (bt > 0) else 0.0

    # 3. Συνάρτηση σύζευξης Newell (κανονικοποιημένη κλίμακα 0-100): v^(4/3) * B_T^(2/3) * sin^(8/3)(theta_c / 2)
    newell_raw = (wind_kms ** (4.0 / 3.0)) * (bt ** (2.0 / 3.0)) * (math.sin(theta_c / 2.0) ** (8.0 / 3.0))
    physics_index = round(min(100.0, newell_raw / 350.0), 2)

    # 4. Απλό γραμμικό μοντέλο (μόνο ταχύτητα + Bz) για σύγκριση
    linear_index = round(min(100.0, max(0.0, (wind_kms - 300.0) / 10.0) + max(0.0, abs(min(0.0, bz_nt)) * 2.5)), 2)

    return {
        "dynamic_pressure_npa": dynamic_pressure_npa,
        "bt_nt": round(bt, 2),
        "clock_angle_deg": round(math.degrees(theta_c), 1),
        "physics_coupling_index": physics_index,
        "simple_linear_index": linear_index,
        "index_difference": round(physics_index - linear_index, 2)
    }

def run_physics_experiment():
    random.seed(56)
    rows = []

    for i in range(1, 81):
        wind = round(random.uniform(320.0, 860.0), 1)
        bz = round(random.uniform(-20.0, 8.0), 1)
        by = round(random.uniform(-12.0, 12.0), 1)
        density = round(random.uniform(2.0, 28.0), 1)

        phys = compute_physical_coupling(wind, bz, by, density)
        dec_phys = "PROTECTIVE" if phys["physics_coupling_index"] >= 65.0 else ("LIMITED" if phys["physics_coupling_index"] >= 35.0 else "NORMAL")
        dec_lin = "PROTECTIVE" if phys["simple_linear_index"] >= 65.0 else ("LIMITED" if phys["simple_linear_index"] >= 35.0 else "NORMAL")

        rows.append({
            "scenario_id": f"PHYS_SYN_{i:03d}",
            "data_type": "SYNTHETIC",
            "solar_wind_kms": wind,
            "imf_bz_nt": bz,
            "imf_by_nt": by,
            "proton_density_cm3": density,
            **phys,
            "decision_physics": dec_phys,
            "decision_linear": dec_lin,
            "decision_shifted": dec_phys != dec_lin
        })

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    shifts = sum(1 for r in rows if r["decision_shifted"])
    print(f"Day 56 Physics Coupling Completed: {shifts}/80 scenarios showed refined decisions vs simple linear model. Saved to {OUT_CSV}")

if __name__ == "__main__":
    run_physics_experiment()
