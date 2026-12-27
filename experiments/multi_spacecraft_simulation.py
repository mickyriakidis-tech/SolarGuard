import csv
from pathlib import Path

DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUT_CSV = DATA_DIR / "multi_spacecraft_results_2.csv"
OUT_CHART = Path("MULTI_SPACECRAFT_FLEET.svg")

FLEET_PROFILES = [
    {"id": "SC1_CubeSat_3U", "orbit": "LEO", "init_energy": 32.0, "sensitivity": 1.25, "protective_drain": 7.5},
    {"id": "SC2_LEO_EarthObs", "orbit": "LEO", "init_energy": 78.0, "sensitivity": 1.00, "protective_drain": 5.5},
    {"id": "SC3_GEO_Comms", "orbit": "GEO", "init_energy": 88.0, "sensitivity": 1.15, "protective_drain": 6.0},
    {"id": "SC4_DeepSpace_Probe", "orbit": "Heliocentric", "init_energy": 55.0, "sensitivity": 1.35, "protective_drain": 8.0},
]

def run_fleet_simulation():
    # 12 διαδοχικά βήματα μιας εξελισσόμενης ηλιακής καταιγίδας [SIMULATED]
    storm_timeline = [
        (390.0, -2.0, 0.96, 0.05),
        (440.0, -4.5, 0.95, 0.08),
        (560.0, -8.0, 0.93, 0.12),
        (650.0, -11.0, 0.52, 0.42), # Θόρυβος αισθητήρων κατά την άνοδο
        (760.0, -15.0, 0.91, 0.12), # Κορύφωση καταιγίδας
        (820.0, -17.5, 0.90, 0.14), # Ακραία καταιγίδα
        (790.0, -16.0, 0.91, 0.13),
        (680.0, -12.0, 0.92, 0.11),
        (590.0, -8.5, 0.58, 0.38), # Δευτερογενής αβεβαιότητα
        (480.0, -5.0, 0.94, 0.08),
        (410.0, -3.0, 0.96, 0.06),
        (380.0, -2.0, 0.97, 0.05),
    ]

    rows = []
    final_energies = {}

    for sc in FLEET_PROFILES:
        energy = sc["init_energy"]
        violations = 0

        for step_idx, (wind, bz, qual, unc) in enumerate(storm_timeline, start=1):
            base_risk = min(100.0, max(0.0, (wind - 300.0) / 10.0) + max(0.0, abs(min(0.0, bz)) * 2.5))
            adjusted_risk = round(min(100.0, base_risk * sc["sensitivity"]), 2)

            # Απόφαση SolarGuard προσαρμοσμένη στο προφίλ του σκάφους
            human_review = False
            if energy < 15.0:
                decision = "LIMITED"
                human_review = True
            elif qual < 0.60 or unc > 0.35:
                decision = "LIMITED"
                human_review = True
            elif adjusted_risk >= 70.0 and energy >= 25.0:
                decision = "PROTECTIVE"
                human_review = True
            elif adjusted_risk >= 40.0:
                decision = "LIMITED"
            else:
                decision = "NORMAL"

            # Ενημέρωση ενέργειας (Closed-Loop)
            if decision == "PROTECTIVE":
                energy = max(0.0, energy - sc["protective_drain"])
            elif decision == "LIMITED":
                energy = max(0.0, min(100.0, energy - 2.2 + 1.2))
            else:
                energy = max(0.0, min(100.0, energy - 3.5 + 1.8))

            if energy < 10.0:
                violations += 1

            rows.append({
                "spacecraft_id": sc["id"],
                "orbit_regime": sc["orbit"],
                "step": step_idx,
                "solar_wind_kms": wind,
                "imf_bz_nt": bz,
                "data_quality": qual,
                "uncertainty": unc,
                "adjusted_risk": adjusted_risk,
                "decision": decision,
                "human_review": human_review,
                "remaining_energy_pct": round(energy, 1),
                "critical_violation": energy < 10.0
            })

        final_energies[sc["id"]] = round(energy, 1)

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # Δημιουργία συγκριτικού SVG γραφήματος στόλου
    lines = [
        '<svg xmlns="http://w3.org" width="600" height="270" style="background:#08111F;color:#E5EDF7;font-family:sans-serif">',
        '<text x="20" y="30" fill="#22D3EE" font-size="15" font-weight="bold">Multi-Spacecraft Fleet Simulation: Final Remaining Energy (%)</text>'
    ]
    y = 70
    for sc_id, rem_e in final_energies.items():
        w = max(10, int((rem_e / 100.0) * 280))
        col = "#22C55E" if rem_e >= 30.0 else "#F59E0B"
        lines.append(f'<text x="20" y="{y+18}" fill="#E5EDF7" font-size="12">{sc_id}</text>')
        lines.append(f'<rect x="210" y="{y}" width="{w}" height="22" fill="{col}" rx="3"/>')
        lines.append(f'<text x="{220+w}" y="{y+18}" fill="{col}" font-size="12">{rem_e:.1f}%</text>')
        y += 45
    lines.append('</svg>')
    with open(OUT_CHART, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"Day 58 Multi-Spacecraft Fleet Simulation Completed! Final Energies: {final_energies} | Saved to {OUT_CSV}")

if __name__ == "__main__":
    run_fleet_simulation()
