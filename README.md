# 🛰️ SolarGuard 2.0 — Hybrid Space Weather Intelligence & Offline AI Decision Support

[![Live Dashboard](https://shields.io)](https://streamlit.app)
[![Live Presentation](https://shields.io)](https://github.io)
[![Python](https://shields.io)](https://python.org)
[![Offline LLM](https://shields.io)]()

> **Secure Spacecraft Protection • Risk & Cost Reduction • 100% Offline Grounded Intelligence**  
> An uncertainty-aware, human-in-the-loop hybrid decision-support prototype combining Drag-Based CME physics, 1D-CNN pattern recognition, a custom from-scratch offline Transformer (`SolarGuard-MiniLM`), and resource-aware safety contracts.

---

## 🎯 Executive Summary
Modern satellites face severe operational hazards from solar wind surges and southward interplanetary magnetic fields (**IMF Bz**). Traditional onboard protection relies on static, single-threshold triggers that overreact to sensor noise or missing telemetry—forcing costly, unnecessary **Safe Mode** shutdowns that drain reserve battery power and interrupt missions.

**SolarGuard 2.0** integrates five modular intelligence layers without relying on external commercial LLM APIs:
1. **Physics & Digital Twin Layer (`DBM` + `[SIMULATED]` Spacecraft Profiles):** Models CME deceleration (\(dv/dt = -\gamma(v - w)\vert{}v - w\vert{}\)), Newell magnetospheric coupling in standardized km units, and sequential battery/memory trajectories across `CubeSat 3U`, `LEO`, `GEO`, and `Deep Space` profiles.
2. **1D-CNN Time-Series Pattern Layer:** Classifies 60-step chronological windows (`QUIET`, `MODERATE`, `ELEVATED`) using strict train-only normalization to eliminate temporal data leakage.
3. **Custom Offline `SolarGuard-MiniLM` (Trained From Scratch — Zero External Weights):** A domain-specific Decoder-Only Transformer (`1.47M` parameters, `5.60 MB`, custom BPE tokenizer) trained completely offline from random initialization to generate grounded operational explanations (`72 ms` mean latency).
4. **Shared Scientific Evidence Layer & `SolarGuard META` Router:** Dynamically routes tasks across Physics DBM, 1D-CNN, and MiniLM while enforcing automatic **Abstention / Human Review** whenever telemetry quality drops (`< 0.60`) or uncertainty rises (`> 0.35`).
5. **Hard Safety Contract & Mission Control Cockpit:** Blocks high-drain `PROTECTIVE` mode when battery drops below **15%** and provides an auditable 3D aerospace dashboard (`dashboard/app.py`).

---

## 📊 Key Experimental Findings (97-Day Research & AI Program)
All experiments were executed with deterministic seeds for full reproducibility:

| Validation Suite | Scope | Key Result |
|---|---|---|
| **Multi-Baseline Benchmarking** | 24 scenarios × 3 strategies | **-41.3% mean operational cost** (`56.25` vs. `95.83`) with **0** safety violations |
| **Statistical Robustness** | 330 perturbation runs (`seed=42`) | **-45.6% lower cost** under sensor noise and missing data (`0%–30%`) |
| **Confidence Gate Experiment** | 80 runs across 4 quality tiers | **0.0% False Confidence** rate (vs. `75.0%` for fixed-threshold baselines) |
| **Multi-Spacecraft Fleet** | 4 orbital profiles (`CubeSat` to `GEO`) | **4 / 4 spacecraft survived** severe storm timeline without critical depletion |
| **1D-CNN Classification** | Chronological 70/15/15 split | **68.49% Test Accuracy** (`67.97%` Macro F1) vs. `52.05%` Majority Baseline |
| **Offline `SolarGuard-MiniLM`** | Custom From-Scratch Transformer | **0.0% -> 100.0% Test Accuracy** (`Perplexity: 1.048`, `5.60 MB`, `0` external APIs) |
| **Hypotheses `H1–H5` Benchmark** | Grounding, Safety & META Abstention | **100.0% PASSED** (`72.07 ms` avg offline inference latency) |

---

## 📁 Repository Structure

```text
SolarGuard/
├── dashboard/ # Modular Mission Control UI (Streamlit + Plotly + 3D Earth)
│ └── app.py # Main cockpit + Offline MiniLM & META Router panel
├── language_intelligence/ # 100% Offline Custom LLM & Evidence Architecture
│ ├── minilm/ # Custom BPE tokenizer, Decoder-Only Transformer & training
│ ├── knowledge/ # Read-only Scientific Evidence Layer grounded in outputs/
│ ├── evaluation/ # Hypotheses H1–H5 & baseline comparison suite
│ └── offline_assistant.py # Unified offline grounded assistant
├── solarguard_meta/ # Adaptive Model Selector & Automatic Abstention Engine
│ └── adaptive_router.py # Routes between Physics, 1D-CNN, MiniLM & Human Review
├── datasets/language_intelligence/ # Separated Pretrain, Instruction & Unseen Eval JSONs
├── experiments/ # Scientific validation & hybrid AI pipeline (Days 50–97)
├── tests/ # Automated unit, integration & system test suites
├── outputs/ # Verified experimental CSV, JSON, TXT, PNG & MiniLM weights
├── index.html # Bilingual interactive project showcase (GitHub Pages)
└── requirements.txt # Python dependencies
```

---

## 🚀 Quick Start Guide

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Train & Evaluate Custom Offline `SolarGuard-MiniLM` (From Scratch)
```bash
python -m language_intelligence.minilm.train_evaluation
python -m language_intelligence.evaluation.evaluate_offline_suite
```

### 3. Launch Mission Control Dashboard
```bash
python -m streamlit run dashboard/app.py
```

---

## 👥 Research Team & Scientific Integrity
* **Researcher A — Scientific & Analytical Lead:** Space weather physics (DBM & Newell coupling), telemetry analysis, 1D-CNN & MiniLM evaluation, uncertainty quantification, and scientific validation.
* **Researcher B — Technical & Software Lead:** Python architecture, decision engine & safety contracts, Digital Twin simulation, offline transformer engineering, automated testing, and Mission Control UI.
* **Disclaimer:** SolarGuard 2.0 is a read-only research decision-support prototype (`Human-in-the-Loop`) and is **not** certified flight software. Orbital tracks, battery profiles, and synthetic perturbations are explicitly labeled `[SIMULATED]`.
