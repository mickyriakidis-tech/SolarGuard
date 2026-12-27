# SolarGuard 2.0 — Final Dashboard Architecture & Known Limitations

## 1. Αρχιτεκτονική Ολοκληρωμένης Έκδοσης (`dashboard/`)
* `app.py`: Κεντρική εφαρμογή διεπαφής με 4 KPI κάρτες (`Risk Score`, `Confidence`, `Data Quality`, `Decision Status`) και 4 επιστημονικές καρτέλες.
* `theme.py` & `components.py`: Σκούρο αεροδιαστημικό θέμα (`#08111F` / `#111E31`) και επαναχρησιμοποιήσιμα στοιχεία UI.
* `data_loader.py`, `filters.py`, `dashboard_integration.py`: Ασφαλής φόρτωση `.csv`, διαδραστικά φίλτρα και σύνδεση με το ενοποιημένο pipeline.
* `space_weather_charts.py`, `risk_heatmap.py`, `digital_twin_charts.py`, `spacecraft_visualization.py`, `research_charts.py`, `decision_history.py`: Εξειδικευμένα γραφήματα Plotly.

## 2. Κατάλογος Εκκρεμοτήτων & Γνωστών Περιορισμών
1. Οι είσοδοι τηλεμετρίας στην αριστερή μπάρα προέρχονται από διαδραστικό προσομοιωτή (`[SIMULATED]`) και όχι από ζωντανό δορυφορικό link.
2. Τα προφίλ κατανάλωσης ενέργειας/μνήμης του Digital Twin βασίζονται σε υποθετικές παραμέτρους.
3. Σε επόμενο στάδιο (Ημέρες 50+) προβλέπεται η σύνδεση με ζωντανά ιστορικά αρχεία NOAA SWPC και βαθμονόμηση με δεδομένα CubeSat.