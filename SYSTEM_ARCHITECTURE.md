# SolarGuard 2.0 — System Integration Architecture

## 1. Συνολική Ροή Δεδομένων (End-to-End Pipeline)

01 Space Weather Data -> 02 Data Processing -> 03 Risk Engine -> 04 Confidence Gate -> 05 Decision Engine -> 06 Digital Twin -> 07 Dashboard

## 2. Κατάσταση Υλοποίησης & Έλεγχος Modules

| Module | Κατάσταση | Input | Processing | Output | Πιθανά Σφάλματα | Dependencies |
|---|---|---|---|---|---|---|
| **01–02 Data Pipeline** | Ολοκληρωμένο | Ακατέργαστες μετρήσεις (`solar_wind`, `imf_bz`) | Έλεγχος πληρότητας, τύπου και φυσικών ορίων | Καθαρά δεδομένα & `data_quality` (0–1) | Ελλιπείς τιμές (`None`), εκτός ορίων τιμές | `day19_input_validation.py` |
| **03 Risk Engine** | Ολοκληρωμένο | Καθαρές μετρήσεις & `uncertainty` | Υπολογισμός σύνθετου δείκτη κινδύνου | `risk_score` (0–100) & `risk_level` | Ακραίες εισόδοι χωρίς κανονικοποίηση | `cost_model.py` |
| **04 Confidence Gate** | Ολοκληρωμένο | `data_quality` & `uncertainty` | Αξιολόγηση επάρκειας στοιχείων | `confidence` (`HIGH`, `MEDIUM`, `LOW`, `INVALID`) | Υπερβολική αυστηρότητα κατωφλίων | `decision_engine.py` |
| **05 Decision Engine** | Ολοκληρωμένο | `risk_score`, `confidence`, `energy` | Εφαρμογή κανόνων & Hard Constraints | `decision` (`NORMAL`, `LIMITED`, `PROTECTIVE`) & `explanation` | Σύγκρουση κανόνων σε οριακές τιμές | `decision_contract.py` |
| **06 Digital Twin** | Ολοκληρωμένο | Τρέχοντες πόροι & `decision` | Υπολογισμός κατανάλωσης ενέργειας/μνήμης | Νέα κατάσταση πόρων (`[SIMULATED]`) | Μη ρεαλιστικοί ρυθμοί (υποθετικοί) | `digital_twin.py` |
| **07 Dashboard** | Υπό αναβάθμιση | Αρχεία `.csv` αποτελεσμάτων & logs | Οπτικοποίηση (Read-Only) | Διαγράμματα, κάρτες & εξηγήσεις | Απουσία αρχείου εισόδου | `dashboard/` |

## 3. Κοινό Σχήμα Δεδομένων (Unified Interface Contract)
Όλα τα υποσυστήματα ανταλλάσσουν δεδομένα με τη μορφή τυποποιημένου λεξικού:
- `risk_score`: Αριθμός `0` έως `100` (επιχειρησιακός δείκτης, όχι βαθμονομημένη πιθανότητα).
- `confidence`: Ένδειξη επάρκειας στοιχείων (`HIGH`, `MEDIUM`, `LOW`, `INVALID`).
- `decision`: Προτεινόμενη λειτουργία (`NORMAL`, `PROTECTIVE`, `LIMITED`).
- `requires_human_review`: Λογική τιμή (`True`/`False`).
- `explanation`: Λίστα σαφών αιτιολογήσεων.
