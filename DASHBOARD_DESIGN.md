# SolarGuard 2.0 — Dashboard Design & Scientific Reliability Specification

## 1. Σκοπός του Dashboard
Το `dashboard/app.py` αποτελεί το ερευνητικό περιβάλλον οπτικοποίησης και αξιολόγησης του SolarGuard 2.0. Λειτουργεί αυστηρά ως **read-only** εργαλείο παρακολούθησης και ανάλυσης πειραμάτων και **δεν ελέγχει πραγματικό διαστημικό σκάφος**.

## 2. Δομή των Έξι Ενοτήτων (Sections A–F)
* **A. System Overview:** Εμφανίζει `Risk Score`, `Data Quality`, `Uncertainty`, `Confidence Level`, `Decision Status` και το πλαίσιο αιτιολόγησης.
* **B. Space Weather Monitoring:** Απεικονίζει την εξέλιξη του δείκτη κινδύνου σε συνάρτηση με την ταχύτητα του ηλιακού ανέμου.
* **C. Risk & Noise Sensitivity Analysis:** Παρουσιάζει την ευαισθησία του συστήματος σε συνθήκες θορύβου και αβεβαιότητας.
* **D. Digital Twin Resource Evolution:** Εμφανίζει τη μεταβολή ενέργειας και μνήμης σε διαφορετικά υποθετικά προφίλ δορυφόρων.
* **E. Research Analytics:** Συγκρίνει το SolarGuard Full Framework με τα Baseline A και Baseline B.
* **F. Decision History:** Καταγράφει χρονολογικά τις αποφάσεις, τα επίπεδα confidence, τις αιτιολογήσεις και τα συμβάντα `Human Review`.

## 3. Χρωματική Ταυτότητα (`dashboard/theme.py`)
* **Background (`#08111F`) & Surface (`#111E31`):** Σκούρο επιστημονικό υπόβαθρο υψηλής αναγνωσιμότητας.
* **Primary (`#22D3EE`):** Κύριοι δείκτες και γραφήματα.
* **Success (`#22C55E`) / Warning (`#F59E0B`) / Danger (`#EF4444`):** Κατάσταση λειτουργίας (`NORMAL`, `LIMITED`, `PROTECTIVE`).
* **Uncertainty (`#A78BFA`):** Δείκτες αβεβαιότητας και θορύβου.

## 4. Προέλευση Δεδομένων & Συμπεριφορά Ελλείψεων
* Όλα τα γραφήματα και οι πίνακες αντλούν δεδομένα αποκλειστικά από επαληθευμένα αρχεία εξόδου (`outputs/decision_stability.csv`, `outputs/noise_experiments.csv`, `outputs/digital_twin_robustness.csv`, `outputs/robustness_results.csv`, `solarguard_audit.csv`).
* Εάν κάποιο αρχείο απουσιάζει, το σύστημα εμφανίζει σαφή προειδοποίηση (`st.warning`) χωρίς να καταρρέει.

## 5. Κανόνες Επιστημονικής Αξιοπιστίας
1. **Κανένα διακοσμητικό νούμερο:** Όλες οι τιμές προέρχονται από το pipeline ή τα αρχεία πειραμάτων.
2. **Ρητή σήμανση `[SIMULATED]`:** Όλες οι συνθετικές εισόδοι και οι προσομοιωμένοι πόροι του Digital Twin επισημαίνονται ρητά ως `[SIMULATED]`.
3. **Διαφάνεια Confidence Gate:** Όταν τα στοιχεία είναι ανεπαρκή (`INVALID` ή `LOW`), εμφανίζεται υποχρεωτικά προειδοποίηση `HUMAN REVIEW REQUIRED`.
4. **Responsive Layout:** Προσαρμόζεται σε μεγάλες και μικρές οθόνες μέσω `layout="wide"` και `use_container_width=True`.
