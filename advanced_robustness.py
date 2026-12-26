import csv
import random
from pathlib import Path
from tests.test_integration import run_integrated_pipeline

OUT_DIR = Path("outputs")
DATA_DIR = Path("data")
OUT_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

def save_csv(path: Path, rows: list[dict]):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

def create_svg_bar(path: Path, title: str, data: dict):
    max_v = max(data.values()) or 1
    lines = [
        f'<svg xmlns="http://w3.org" width="560" height="250" style="background:#08111F;color:#E5EDF7;font-family:sans-serif">',
        f'<text x="20" y="30" fill="#22D3EE" font-size="15" font-weight="bold">{title}</text>'
    ]
    y = 65
    for k, v in data.items():
        w = int((v / max_v) * 260)
        lines.append(f'<text x="20" y="{y+18}" fill="#E5EDF7" font-size="12">{k}</text>')
        lines.append(f'<rect x="200" y="{y}" width="{w}" height="22" fill="#22D3EE" rx="3"/>')
        lines.append(f'<text x="{210+w}" y="{y+18}" fill="#22C55E" font-size="12">{v:.2f}</text>')
        y += 42
    lines.append('</svg>')
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

def run_day42_experiments():
    random.seed(42) # Σταθερό seed για 100% αναπαραγωγιμότητα

    # 1. Δημιουργία data/robustness_scenarios.csv
    scenarios = [
        {"scenario": "NORMAL", "solar_wind": 380.0, "imf_bz": -2.0, "uncertainty": 0.05, "energy": 85.0},
        {"scenario": "HIGH_SPEED", "solar_wind": 760.0, "imf_bz": -14.0, "uncertainty": 0.10, "energy": 85.0},
        {"scenario": "NEGATIVE_BZ", "solar_wind": 520.0, "imf_bz": -18.0, "uncertainty": 0.12, "energy": 85.0},
        {"scenario": "MISSING_DATA", "solar_wind": 500.0, "imf_bz": None, "uncertainty": 0.10, "energy": 85.0},
        {"scenario": "NOISY_DATA", "solar_wind": 610.0, "imf_bz": -9.5, "uncertainty": 0.38, "energy": 85.0},
        {"scenario": "HIGH_UNCERTAINTY", "solar_wind": 650.0, "imf_bz": -11.0, "uncertainty": 0.45, "energy": 85.0},
        {"scenario": "CONFLICTING_INPUTS", "solar_wind": 720.0, "imf_bz": 2.0, "uncertainty": 0.40, "energy": 85.0},
        {"scenario": "RESOURCE_CONSTRAINT", "solar_wind": 780.0, "imf_bz": -15.0, "uncertainty": 0.10, "energy": 12.0},
    ]
    save_csv(DATA_DIR / "robustness_scenarios.csv", scenarios)

    # 2. Missing Data Experiment (0%, 5%, 10%, 20%, 30%)
    missing_rows = []
    for rate in [0.00, 0.05, 0.10, 0.20, 0.30]:
        is_missing = rate >= 0.20
        inp = {"solar_wind": 540.0, "imf_bz": None if is_missing else -6.0, "uncertainty": 0.08 + rate}
        res = run_integrated_pipeline(inp)
        missing_rows.append({
            "scenario": f"missing_{int(rate*100)}",
            "missing_rate": f"{rate:.2f}",
            "available_pct": round((1.0 - rate) * 100, 1),
            "data_quality": res["data_quality"],
            "confidence": res["confidence"],
            "decision": res["decision"],
            "human_review": res["requires_human_review"],
            "valid": True
        })
    save_csv(OUT_DIR / "missing_data_results.csv", missing_rows)

    # 3. Noise Robustness Experiment (Clean, Low, Medium, High Noise - Seed 42)
    noise_rows = []
    base_res = run_integrated_pipeline({"solar_wind": 520.0, "imf_bz": -7.0, "uncertainty": 0.06})
    for level, n_wind, n_unc in [("Clean", 0.0, 0.06), ("Low_Noise", 18.0, 0.14), ("Medium_Noise", 55.0, 0.28), ("High_Noise", 120.0, 0.44)]:
        delta_w = random.uniform(-n_wind, n_wind)
        noisy_res = run_integrated_pipeline({"solar_wind": 520.0 + delta_w, "imf_bz": -7.0, "uncertainty": n_unc})
        noise_rows.append({
            "noise_level": level,
            "initial_risk": base_res["risk_score"],
            "noisy_risk": noisy_res["risk_score"],
            "risk_diff": round(abs(noisy_res["risk_score"] - base_res["risk_score"]), 2),
            "confidence": noisy_res["confidence"],
            "decision": noisy_res["decision"],
            "decision_changed": noisy_res["decision"] != base_res["decision"]
        })
    save_csv(OUT_DIR / "noise_experiments.csv", noise_rows)

    # 4. Decision Stability Experiment (500 - 540 km/s)
    stability_rows = []
    for wind_speed in range(500, 541, 10):
        res = run_integrated_pipeline({"solar_wind": float(wind_speed), "imf_bz": -6.0, "uncertainty": 0.08})
        stability_rows.append({
            "solar_wind_kms": wind_speed,
            "risk_score": res["risk_score"],
            "confidence": res["confidence"],
            "decision": res["decision"],
            "human_review": res["requires_human_review"]
        })
    save_csv(OUT_DIR / "decision_stability.csv", stability_rows)

    # 5. Digital Twin Robustness (Profiles A, B, C - υποθετικά προφίλ)
    dt_rows = []
    profiles = [("Profile_A_High_Energy", 90.0), ("Profile_B_Limited_Energy", 35.0), ("Profile_C_Critical_Energy", 12.0)]
    for prof_name, init_e in profiles:
        res = run_integrated_pipeline({"solar_wind": 760.0, "imf_bz": -14.0, "uncertainty": 0.10}, energy=init_e)
        dt_rows.append({
            "profile": prof_name,
            "initial_energy_sim": init_e,
            "decision": res["decision"],
            "human_review": res["requires_human_review"],
            "final_energy_sim": res.get("simulated_energy_after", init_e),
            "final_memory_sim": res.get("simulated_memory_after", 15.0)
        })
    save_csv(OUT_DIR / "digital_twin_robustness.csv", dt_rows)

    # 6. Baseline A vs Baseline B vs SolarGuard Full Framework
    comp_rows = []
    for sc in scenarios:
        w = sc["solar_wind"]
        bz = sc["imf_bz"]
        res_sg = run_integrated_pipeline({"solar_wind": w, "imf_bz": bz, "uncertainty": sc["uncertainty"]}, energy=sc["energy"])

        # Baseline A: Simple Rule-Based (Wind > 600 -> PROTECTIVE, χωρίς έλεγχο None/Uncertainty/Energy)
        dec_a = "PROTECTIVE" if (w is not None and w > 600) else "NORMAL"
        # Baseline B: Risk-Based (μόνο risk_score χωρίς Confidence Gate & Energy Constraint)
        dec_b = "PROTECTIVE" if res_sg["risk_score"] >= 70 else ("LIMITED" if res_sg["risk_score"] >= 35 else "NORMAL")

        comp_rows.append({
            "scenario": sc["scenario"],
            "baseline_a_decision": dec_a,
            "baseline_b_decision": dec_b,
            "solarguard_decision": res_sg["decision"],
            "solarguard_confidence": res_sg["confidence"],
            "human_review_triggered": res_sg["requires_human_review"],
            "valid": True
        })
    save_csv(OUT_DIR / "robustness_results.csv", comp_rows)

    # Γραφήματα Stability & Sensitivity
    create_svg_bar(OUT_DIR / "stability_chart.svg", "Decision Stability: Risk Score vs Solar Wind (500-540 km/s)",
                   {f"{r['solar_wind_kms']} km/s": r["risk_score"] for r in stability_rows})
    create_svg_bar(OUT_DIR / "sensitivity_chart.svg", "Noise Sensitivity: Risk Score Variation",
                   {r["noise_level"]: r["noisy_risk"] for r in noise_rows})

    print("Day 42 Robustness Experiments completed! Saved all CSVs and SVGs in outputs/.")

if __name__ == "__main__":
    run_day42_experiments()