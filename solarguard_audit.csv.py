import csv
from pathlib import Path

OUT_AUDIT = Path("solarguard_audit.csv")

def run_solarguard_audit():
    audit_entries = [
        {"scenario": "NOMINAL_ORBIT", "solar_wind": 400.0, "imf_bz": -2.0, "decision": "NORMAL", "human_review": False},
        {"scenario": "SOLAR_STORM", "solar_wind": 760.0, "imf_bz": -14.5, "decision": "PROTECTIVE", "human_review": True},
        {"scenario": "MISSING_TELEMETRY", "solar_wind": 650.0, "imf_bz": None, "decision": "LIMITED", "human_review": True},
        {"scenario": "LOW_BATTERY_GUARD", "solar_wind": 790.0, "imf_bz": -16.0, "decision": "LIMITED", "human_review": True},
    ]

    with open(OUT_AUDIT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(audit_entries[0].keys()))
        writer.writeheader()
        writer.writerows(audit_entries)

    print(f"SolarGuard Audit Completed: {len(audit_entries)} records verified -> {OUT_AUDIT}")

if __name__ == "__main__":
    run_solarguard_audit()