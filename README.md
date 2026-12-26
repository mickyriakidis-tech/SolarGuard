# 🛰️ SolarGuard 2.0 — Space Weather Intelligence & Decision Support

[![Live Presentation](https://shields.io)](https://github.io)
[![Python](https://shields.io)](https://python.org)
[![Streamlit](https://shields.io)](https://streamlit.io)
[![Release](https://shields.io)]()

> **Secure Spacecraft Protection • Risk & Cost Reduction**  
> An uncertainty-aware, human-in-the-loop decision-support prototype designed to protect satellites from severe space weather while preventing costly false-alarm Safe Modes.

---

## 🎯 Executive Summary
Modern satellites face increasing threats from solar wind surges and southward interplanetary magnetic fields (**IMF Bz**). Traditional onboard protection systems rely on static, single-threshold triggers that overreact to temporary sensor noise or missing telemetry—forcing unnecessary **Safe Mode** shutdowns that waste reserve battery power and interrupt missions.

**SolarGuard 2.0** bridges external space weather telemetry with internal spacecraft resource limits across a **7-stage auditable pipeline**:
1. **Data Validation & Quality Scoring (`0–100%`):** Rejects corrupted readings, detects sensor spikes/stuck sensors, and flags missing packets.
2. **Physics-Informed Risk Assessment (`0–100`):** Evaluates solar wind speed, IMF Bz, dynamic pressure, and Newell magnetospheric coupling.
3. **Decision Confidence Gate:** Classifies evidence sufficiency (`HIGH`, `MEDIUM`, `LOW`, `INVALID`) and routes uncertain or incomplete inputs to mandatory **Human Review**.
4. **Resource-Aware Safety Contract:** Enforces hard battery constraints (e.g., blocking high-drain protective maneuvers when battery falls below **15%**).
5. **Closed-Loop Digital Twin (`[SIMULATED]`):** Simulates sequential energy and onboard memory trajectories across diverse spacecraft profiles (`CubeSat 3U`, `LEO`, `GEO`, `Deep Space`).
6. **Mission Control Cockpit (`dashboard/app.py`):** A read-only operational interface featuring 3D orbital visualization, real-time telemetry status, and auditable rule-based explanations.

---

## 📊 Key Experimental Findings
All experiments were conducted with fixed random seeds (`seed=42`, `50`, `53`, `56`, `57`) for 100% scientific reproducibility:

| Validation Suite | Scope | Key Result |
|---|---|---|
| **Multi-Baseline Benchmarking** | 24 scenarios × 3 strategies | **-41.3% mean operational cost** (`56.25` vs. `95.83`) with **0** safety violations |
| **Statistical Robustness** | 330 perturbation runs (`seed=42`) | **-45.6% lower cost** under sensor noise and missing data (`0%–30%`) |
| **Confidence Gate Experiment** | 80 runs across 4 quality tiers | **0.0% False Confidence** rate (vs. `75.0%` for fixed-threshold baselines) |
| **Adaptive Strategy Testing** | 6 edge-case scenarios | **0.0% false recommendations** when combining adaptive thresholds + gating |
| **Reproducibility Check** | 100 scenarios × 2 independent runs | **100 / 100 exact match** (`0` discrepancies) |
| **Multi-Spacecraft Fleet** | 4 orbital profiles (`CubeSat` to `GEO`) | **4 / 4 spacecraft survived** severe storm timeline without critical depletion |
| **Full System Verification** | Days 68–69 End-to-End & Edge Suites | **100% PASS** across all 9 subsystems and malformed-data stress tests |

---

## 📁 Repository Structure

```text
SolarGuard/
├── dashboard/ # Modular Mission Control UI (Streamlit + Plotly)
│ ├── app.py # Main 3-column aerospace cockpit interface
│ ├── globe_3d.py # 3D Earth, orbit track & coverage visualization [SIMULATED]
│ ├── dashboard_integration.py # Unified pipeline-to-UI connector
│ ├── data_loader.py # Safe CSV/JSON loader with graceful fallbacks
│ ├── filters.py # Interactive scenario & strategy filters
│ ├── metrics_cards.py # KPI cards & status indicators
│ ├── components.py # Explainability & Human Review banners
│ ├── space_weather_charts.py # Solar wind & IMF Bz timelines
│ ├── risk_heatmap.py # Multi-variable risk distribution
│ ├── digital_twin_charts.py # Energy & memory evolution plots [SIMULATED]
│ ├── spacecraft_visualization.py# Hypothetical profile comparisons [SIMULATED]
│ ├── research_charts.py # Benchmark, ablation & sensitivity charts
│ └── decision_history.py # Immutable audit trail viewer
├── experiments/ # Scientific validation & backend pipeline (Days 50–67)
│ ├── confidence_experiment.py # Day 50: Confidence & abstention study
│ ├── adaptive_decision_test.py # Day 51: Fixed vs. adaptive strategy evaluation
│ ├── uncertainty_validation.py # Day 52: Monotonic uncertainty verification
│ ├── multi_objective_analysis.py# Day 53: 5-objective trade-off analysis
│ ├── explainability_integrity.py# Day 54: Rule-based explanation & provenance audit
│ ├── reproducibility_test.py # Day 55: Deterministic seed verification
│ ├── space_weather_physics.py # Day 56: Newell coupling & dynamic pressure
│ ├── anomaly_detection.py # Day 57: Z-score & cross-sensor spike filtering
│ ├── multi_spacecraft_simulation.py # Day 58: 4-spacecraft fleet simulation
│ └── day59_... to day67_... # Unified schema, NOAA provider, backend & consistency tests
├── tests/ # Automated unit, integration & system test suites
│ ├── test_integration.py # Day 41: End-to-End pipeline validation tests
│ ├── test_robustness.py # Day 42: Perturbation & boundary stability tests
│ ├── test_dashboard.py # Day 49: Dashboard schema & reliability tests
│ ├── day68_integration_validation.py # Day 68: Final subsystem inventory & gate routing tests
│ └── day69_full_system_testing.py # Day 69: Full functional & malformed-input stress suite
├── outputs/ # Verified experimental CSV, JSON, TXT, SVG & PNG artifacts
├── data/ # Benchmark scenarios & experimental datasets
├── index.html # Live project showcase website (GitHub Pages)
├── FINAL_RELEASE_REPORT.md # Day 70: Final Prototype Release & Technical Specification
├── SOLARGUARD_FINAL_RESEARCH_REPORT.md # Full scientific research paper
└── requirements.txt # Python package dependencies
```

---

## 🚀 Quick Start Guide

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Final System Integration & Verification (Days 68–69)
```bash
python tests/day68_integration_validation.py
python tests/day69_full_system_testing.py
python -m unittest discover -s tests -v
```

### 3. Launch the Mission Control Dashboard
```bash
python -m streamlit run dashboard/app.py
```

---

## 👥 Research Team
* **Researcher A — Scientific & Analytical Lead:** Space weather physics, historical telemetry analysis, uncertainty quantification, and experimental design.
* **Researcher B — Technical & Software Lead:** Python architecture, decision engine & safety contracts, closed-loop Digital Twin, and Mission Control dashboard.

---

## ⚠️ Scientific Integrity & Scope Disclaimer
* **Research Prototype Only:** SolarGuard 2.0 is a read-only decision-support prototype and is **not** certified flight software. It does not issue live commands to operational spacecraft.
* **Simulated Parameters (`[SIMULATED]`):** Spacecraft orbital tracks, battery capacities, and resource consumption rates are hypothetical simulation parameters designed to validate system logic.
* **Operational Index:** The `Risk Score (0–100)` is a normalized prioritization index rather than a calibrated physical probability of hardware failure.
