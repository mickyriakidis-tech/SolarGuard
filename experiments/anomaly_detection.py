import csv
import math
import random
import statistics
from pathlib import Path

DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUT_CSV = DATA_DIR / "anomaly_detection_2.csv"

def run_anomaly_detection():
    random.seed(57)
    window_size = 8
    wind_series = []
    bz_series = []

    # Δημιουργία 60 βημάτων με ελεγχόμενα συμβάντα (Κανονικά, Sensor Spike, Stuck Sensor, Real Storm)
    ground_truth = []
    for t in range(1, 61):
        if t == 18:
            # Στιγμιαίο spike αισθητήρα (1 βήμα μόνο, ασύμβατο Bz)
            w, bz, gt = 890.0, -1.5, "SENSOR_SPIKE"
        elif 28 <= t <= 32:
            # Κολλημένος αισθητήρας (ίδια ακριβώς τιμή για 5 βήματα)
            w, bz, gt = 462.0, -4.0, "STUCK_SENSOR"
        elif 44 <= t <= 50:
            # Γνήσια ηλιακή καταιγίδα (παρατεταμένη άνοδος wind + αρνητικό Bz)
            w = round(740.0 + random.uniform(-15.0, 25.0), 1)
            bz = round(-14.5 + random.uniform(-2.0, 1.5), 1)
            gt = "REAL_STORM_EVENT"
        else:
            w = round(410.0 + random.uniform(-25.0, 25.0), 1)
            bz = round(-2.5 + random.uniform(-1.5, 1.5), 1)
            gt = "NOMINAL"

        wind_series.append(w)
        bz_series.append(bz)
        ground_truth.append(gt)

    rows = []
    for idx in range(len(wind_series)):
        w_curr = wind_series[idx]
        bz_curr = bz_series[idx]
        gt = ground_truth[idx]

        # Rolling window προηγούμενων μετρήσεων
        start_i = max(0, idx - window_size)
        hist_w = wind_series[start_i:idx] if idx > 0 else [w_curr]
        mean_w = statistics.mean(hist_w)
        sd_w = statistics.stdev(hist_w) if len(hist_w) >= 2 else 15.0
        sd_w = max(sd_w, 10.0) # Αποφυγή διαίρεσης με το 0

        z_score = round((w_curr - mean_w) / sd_w, 2)

        # Έλεγχος κολλημένου αισθητήρα (3 συνεχόμενες πανομοιότυπες τιμές)
        is_stuck = (idx >= 2 and wind_series[idx] == wind_series[idx - 1] == wind_series[idx - 2])

        # Διάκριση Anomaly Type
        if is_stuck:
            detected_type = "STUCK_SENSOR"
            quality_penalty = 0.45
            decision = "LIMITED"
            human_review = True
        elif abs(z_score) >= 3.0 and bz_curr > -5.0:
            # Απότομο άλμα ταχύτητας χωρίς ανάλογο νότιο Bz -> Πιθανό Sensor Spike
            detected_type = "SENSOR_SPIKE"
            quality_penalty = 0.40
            decision = "LIMITED"
            human_review = True
        elif w_curr >= 680.0 and bz_curr <= -10.0:
            detected_type = "REAL_STORM_EVENT"
            quality_penalty = 0.0
            decision = "PROTECTIVE"
            human_review = True
        else:
            detected_type = "NOMINAL"
            quality_penalty = 0.0
            decision = "NORMAL"
            human_review = False

        rows.append({
            "step": idx + 1,
            "solar_wind_kms": w_curr,
            "imf_bz_nt": bz_curr,
            "rolling_mean_w": round(mean_w, 1),
            "z_score": z_score,
            "ground_truth": gt,
            "detected_type": detected_type,
            "quality_penalty": quality_penalty,
            "decision": decision,
            "human_review": human_review,
            "correct_classification": (gt == detected_type)
        })

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    acc = (sum(1 for r in rows if r["correct_classification"]) / len(rows)) * 100.0
    print(f"Day 57 Anomaly Detection Completed: Accuracy={acc:.1f}% across 60 steps | Saved to {OUT_CSV}")

if __name__ == "__main__":
    run_anomaly_detection()