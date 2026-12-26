# SolarGuard 2.0 — Robustness & Reliability Test Report (Day 42)

## 1. Σύνοψη Πειραμάτων
Εκτελέστηκαν 6 πειραματικές ενότητες (`advanced_robustness.py` με σταθερό `random.seed(42)`) συγκρίνοντας το **SolarGuard Full Framework** με τις προσεγγίσεις **Baseline A (Simple Rule-Based)** και **Baseline B (Risk-Based)**.

* **Missing Data Experiment (0%–30%):** Όταν η απώλεια δεδομένων φτάνει το 20%–30% (`IMF Bz = None`), το SolarGuard εντοπίζει ανεπάρκεια στοιχείων (`INVALID`) και ενεργοποιεί υποχρεωτικά ανθρώπινο έλεγχο (`requires_human_review = True`), σε αντίθεση με τα Baselines.
* **Noise Robustness (Seed 42):** Κατά τη μετάβαση από `Clean` σε `High_Noise`, η αύξηση της αβεβαιότητας ενεργοποιεί το Confidence Gate, αποτρέποντας αδικαιολόγητες προστατευτικές ενέργειες.
* **Decision Stability (500–540 km/s):** Ο δείκτης `risk_score` αυξάνεται ομαλά χωρίς απότομα άλματα και οι αποφάσεις παραμένουν σταθερές.
* **Digital Twin Profiles (A, B, C):** Υπό την ίδια ηλιακή καταιγίδα (`760 km/s`, `-14 nT`), το Profile A (`90%` ενέργεια) μεταβαίνει σε `PROTECTIVE`, ενώ το Profile C (`12%` ενέργεια) περιορίζεται σε `LIMITED` για αποφυγή εξάντλησης πόρων.

## 2. Αρχεία Αποτελεσμάτων
Όλα τα αποτελέσματα αποθηκεύτηκαν στον φάκελο `outputs/`:
- `outputs/robustness_results.csv`
- `outputs/missing_data_results.csv`
- `outputs/noise_experiments.csv`
- `outputs/decision_stability.csv`
- `outputs/digital_twin_robustness.csv`
