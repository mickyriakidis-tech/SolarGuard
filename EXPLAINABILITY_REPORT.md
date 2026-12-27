# Day 54 — Explainability & Auditable Decision Report

## 1. Σύνοψη Αποτελεσμάτων (`data/explainability_integrity_2.csv`)
Κάθε απόφαση του SolarGuard συνοδεύεται από μια **ελέγξιμη αιτιολόγηση (`explanation`)** που καταγράφει ρητά τους κανόνες που ενεργοποιήθηκαν (`RULE_...`), την πηγή δεδομένων, την ποιότητα και το επίπεδο αβεβαιότητας—χωρίς αυθαίρετα παραγόμενο κείμενο.

| Scenario ID | Πηγή Δεδομένων | Confidence | Απόφαση | Human Review | Ενεργοποιημένοι Κανόνες |
|---|---|---|---|---|---|
| `EXP54_01_NOMINAL` | `SYNTHETIC_BENCHMARK_V1` | `HIGH` | `NORMAL` | `False` | `RULE_NOMINAL_PASS` |
| `EXP54_02_STORM` | `SYNTHETIC_BENCHMARK_V1` | `HIGH` | `PROTECTIVE` | `True` | `RULE_HIGH_SOLAR_RISK_PROTECTIVE` |
| `EXP54_03_MISSING_BZ` | `SYNTHETIC_BENCHMARK_V1` | `INVALID` | `LIMITED` | `True` | `RULE_MISSING_DATA`, `RULE_CONFIDENCE_INVALID_DEFER` |
| `EXP54_04_HIGH_UNC` | `SYNTHETIC_BENCHMARK_V1` | `LOW` | `LIMITED` | `True` | `RULE_HIGH_UNCERTAINTY_GATE` |
| `EXP54_05_UNKNOWN_SRC` | `UNKNOWN` | `INVALID` | `LIMITED` | `True` | `RULE_PROVENANCE_FAIL`, `RULE_CONFIDENCE_INVALID_DEFER` |
| `EXP54_06_CORRUPT_VAL` | `SYNTHETIC_BENCHMARK_V1` | `INVALID` | `LIMITED` | `True` | `RULE_INVALID_VALUE`, `RULE_CONFIDENCE_INVALID_DEFER` |
