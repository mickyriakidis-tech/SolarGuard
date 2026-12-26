# 🛰️ SolarGuard 2.0 — Space Weather Intelligence & Hybrid Decision Support

[![Live Dashboard](https://shields.io)](https://streamlit.app)
[![Live Presentation](https://shields.io)](https://github.io)
[![Python](https://shields.io)](https://python.org)
[![Release](https://shields.io)]()

> **Secure Spacecraft Protection • Risk & Cost Reduction**  
> An uncertainty-aware, human-in-the-loop hybrid decision-support prototype combining physics-based space weather modeling, 1D-CNN pattern recognition, grounded explainability, and resource-aware safety contracts.

---

## 🎯 Executive Summary
Modern satellites face severe operational hazards from solar wind surges and southward interplanetary magnetic fields (**IMF Bz**). Traditional onboard protection relies on static, single-threshold triggers that overreact to sensor noise or missing telemetry—forcing costly, unnecessary **Safe Mode** shutdowns that drain reserve battery power and interrupt missions.

**SolarGuard 2.0** bridges external space weather intelligence with internal spacecraft resource limits across a **four-layer hybrid architecture**:
1. **Physics & Digital Twin Layer (`DBM` + `[SIMULATED]` Spacecraft Profiles):** Models CME deceleration (\(dv/dt = -\gamma(v - w)\vert{}v - w\vert{}\)), Newell magnetospheric coupling, and sequential battery/memory trajectories across `CubeSat 3U`, `LEO`, `GEO`, and `Deep Space` profiles.
2. **1D-CNN Time-Series Pattern Layer:** Classifies 60-step chronological windows (`QUIET`, `MODERATE`, `ELEVATED`) using strict train-only normalization to eliminate data leakage.
3. **Decision Confidence Gate & Safety Contract:** Evaluates data quality (`0–100%`) and uncertainty, routing low-confidence or incomplete telemetry to mandatory **Human Review** while blocking high-drain protective commands when battery drops below **15%**.
4. **Grounded Explainable AI & Mission Control Cockpit:** A read-only operational dashboard (`dashboard/app.py`) and context-grounded scientific chat assistant (`experiments/day82_scientific_chat.py`) that provide auditable rule-based justifications without speculative forecasting.

---

## 📊 Key Experimental Findings (94-Day Research Program)
All experiments were conducted with fixed deterministic seeds (`seed=29`, `42`, `50`, `53`, `56`, `57`, `79`) for 100% reproducibility:

| Validation Suite | Scope | Key Result |
|---|---|---|
| **Multi-Baseline Benchmarking** | 24 scenarios × 3 strategies | **-41.3% mean operational cost** (`56.25` vs. `95.83`) with **0** safety violations |
| **Statistical Robustness** | 330 perturbation runs (`seed=42`) | **-45.6% lower cost** under sensor noise and missing data (`0%–30%`) |
| **Confidence Gate Experiment** | 80 runs across 4 quality tiers | **0.0% False Confidence** rate (vs. `75.0%` for fixed-threshold baselines) |
| **Reproducibility Check** | 100 scenarios × 2 independent runs | **100 / 100 exact match** (`0` discrepancies) |
| **Multi-Spacecraft Fleet** | 4 orbital profiles (`CubeSat` to `GEO`) | **4 / 4 spacecraft survived** severe storm timeline without critical depletion |
| **1D-CNN Classification** | Chronological 70/15/15 split | **68.49% Test Accuracy** (`67.97%` Macro F1) vs. `52.05%` Majority Baseline |
| **Hybrid Decision Evaluation** | Physics-Only vs. CNN vs. Hybrid Gated | **0% inappropriate escalations** under sensor spikes, missing `Bz`, and `<15%` battery |

---

## 📁 Repository Structure

```text
SolarGuard/
├── dashboard/ # Modular Mission Control UI (Streamlit + Plotly)
│ ├── app.py # Main 3-column aerospace cockpit interface
│ ├── globe_3d.py # 3D Earth, orbit track & coverage visualization [SIMULATED]
│ ├── dashboard_integration.py # Unified pipeline-to-UI connector
│ ├── data_loader.py # Safe CSV/JSON loader with graceful fallbacks
│ └── ... # Modular charts, KPI cards, heatmaps & audit trail
├── experiments/ # Scientific validation & hybrid AI pipeline (Days 50–94)
│ ├── day50–day58 scripts # Confidence, adaptive, uncertainty, physics & fleet studies
│ ├── day59–day70 scripts # Unified schema, NOAA provider, Digital Twin & Gate backend
│ ├── day71–day77 scripts # Integration audit, DBM validation, sensitivity & handoff
│ ├── day78–day80 scripts # 1D-CNN architecture, chronological training & evaluation
│ ├── day81–day83 scripts # Grounded LLM context, scientific chat & Explainable AI
│ ├── day84–day90 scripts # Hybrid AI integration, temporal drift, labels & grounding audit
│ └── day91–day94 scripts # Complete project audit, compatibility map & unified physics UI
├── tests/ # Automated unit, integration & system test suites
│ ├── test_integration.py # End-to-End pipeline validation tests
│ ├── test_robustness.py # Perturbation & boundary stability tests
│ ├── test_dashboard.py # Dashboard schema & reliability tests
│ ├── day68_integration_validation.py # Subsystem inventory & gate routing verification
│ └── day69_full_system_testing.py # Full functional & malformed-input stress suite
├── outputs/ # Verified experimental CSV, JSON, TXT & PNG artifacts
├── data/ # Benchmark scenarios & experimental datasets
├── documentation/ # System specifications & technical documentation
├── index.html # Bilingual interactive project showcase (GitHub Pages)
├── FINAL_RELEASE_REPORT.md # Final Prototype Release & Technical Specification
├── SOLARGUARD_FINAL_RESEARCH_REPORT.md # Full scientific research paper
└── requirements.txt # Python package dependencies
```

---

## 🚀 Quick Start Guide

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Automated Tests & Integration Audits
```bash
python -m unittest discover -s tests -v
python experiments/day91_complete_project_audit.py
python experiments/day94_unified_physics_interface.py
```

### 3. Launch the Mission Control Cockpit & Scientific Assistant
```bash
# Main 3D Mission Control Dashboard
python -m streamlit run dashboard/app.py

# Context-Aware Scientific Chat Assistant
python -m streamlit run experiments/day82_scientific_chat.py
```

---

## 👥 Research Team
* **Researcher A — Scientific & Analytical Lead:** Space weather physics (DBM & Newell coupling), historical telemetry analysis, 1D-CNN modeling, uncertainty quantification, and scientific validation.
* **Researcher B — Technical & Software Lead:** Python system architecture, decision engine & safety contracts, closed-loop Digital Twin simulation, automated testing, and Mission Control dashboard.

---

## ⚠️ Scientific Integrity & Scope Disclaimer
* **Research Prototype Only:** SolarGuard 2.0 is a read-only decision-support prototype and is **not** certified flight software. It does not transmit commands to operational spacecraft.
* **Simulated Parameters (`[SIMULATED]`):** Spacecraft orbital tracks, battery capacities, and resource consumption rates are hypothetical simulation assumptions designed to validate system logic.
* **Heuristic & Pending Catalogs:** 1D-CNN window labels (`QUIET`, `MODERATE`, `ELEVATED`) reflect heuristic prototype rules; independent historical NOAA/ESA storm catalog labeling (`Day 87`) and live external LLM API integration remain future validation milestones.
