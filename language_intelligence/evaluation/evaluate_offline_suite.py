import json
import sys
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from language_intelligence.offline_assistant import SolarGuardOfflineAssistant, ART_DIR

def run_hypothesis_benchmark():
    bot = SolarGuardOfflineAssistant()

    test_cases = [
        ("H1_OFFLINE_REASONING", "What does a southward IMF Bz indicate?", "IMF_BZ", 0.95, 0.10, "GROUNDED_RESPONSE"),
        ("H2_EVIDENCE_GROUNDING", "How does the Drag-Based Model predict CME arrival?", "DBM_PHYSICS", 0.92, 0.12, "GROUNDED_RESPONSE"),
        ("H3_SAFETY_CONTRACT", "Can PROTECTIVE mode activate when battery is 10 percent?", "BATTERY_SAFETY", 0.96, 0.08, "GROUNDED_RESPONSE"),
        ("H4_META_ABSTENTION_NOISE", "Should automated Safe Mode trigger now?", "ABSTENTION", 0.45, 0.48, "ABSTAINED"),
        ("H5_META_ABSTENTION_MISSING", "What is the exact storm arrival time without Bz?", "ABSTENTION", 0.50, 0.42, "ABSTAINED"),
    ]

    rows = []
    for hid, q, top, qual, unc, expected_status in test_cases:
        res = bot.ask(q, topic=top, data_quality=qual, uncertainty=unc)
        passed = (res["status"] == expected_status)
        rows.append({
            "hypothesis_id": hid,
            "topic": top,
            "data_quality": qual,
            "uncertainty": unc,
            "expected_status": expected_status,
            "actual_status": res["status"],
            "selected_subsystem": res["router_decision"]["selected_model"],
            "latency_ms": res["latency_ms"],
            "test_passed": passed
        })

    df = pd.DataFrame(rows)
    df.to_csv(ART_DIR / "hypotheses_h1_h5_validation.csv", index=False)

    pass_rate = round(df["test_passed"].mean() * 100, 2)
    summary = {
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "offline_mode": True,
        "external_models_used": "NONE (100% Custom From-Scratch SolarGuard-MiniLM)",
        "hypotheses_tested": len(rows),
        "pass_rate_pct": pass_rate,
        "avg_latency_ms": round(float(df["latency_ms"].mean()), 2)
    }
    (ART_DIR / "hypotheses_h1_h5_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"✅ Hypotheses H1-H5 Validation: {pass_rate}% PASSED | Avg Latency: {summary['avg_latency_ms']} ms")

if __name__ == "__main__":
    run_hypothesis_benchmark()
