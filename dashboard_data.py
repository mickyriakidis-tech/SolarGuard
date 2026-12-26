import csv
import streamlit as st
from pathlib import Path

st.set_page_config(page_title="SolarGuard 2.0", page_icon="🛰️", layout="wide")

st.title("SolarGuard — Prototype Dashboard")
st.caption("Ενδεικτική διάταξη & ζωντανή παρακολούθηση ερευνητικού πρωτοτύπου (Monitoring Only)")

if st.button("Refresh Mission Data"):
    st.rerun()

# Αναζήτηση του αρχείου καταγραφών είτε στον κεντρικό φάκελο είτε στον φάκελο data/
AUDIT_FILE = Path("solarguard_audit.csv")
if not AUDIT_FILE.exists():
    AUDIT_FILE = Path("data/solarguard_audit.csv")

if not AUDIT_FILE.exists():
    st.error("Το αρχείο solarguard_audit.csv δεν βρέθηκε. Τρέξε πρώτα το final_demo.py ή το decision_engine.py.")
    st.stop()

with open(AUDIT_FILE, mode="r", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

valid_rows = []
invalid_count = 0

for r in rows:
    clean_r = {str(k).strip(): str(v).strip() for k, v in r.items() if k is not None}
    try:
        risk_val = float(clean_r.get("risk_score", ""))
        eng_raw = float(clean_r.get("energy", ""))
        eng_val = eng_raw * 100 if eng_raw <= 1.0 else eng_raw

        qual_val = 90
        for k, v in clean_r.items():
            if k.startswith("data_") and v:
                try:
                    qual_val = int(float(v))
                    break
                except ValueError:
                    pass

        clean_r["risk_val"] = risk_val
        clean_r["energy_val"] = eng_val
        clean_r["qual_val"] = qual_val
        valid_rows.append(clean_r)
    except ValueError:
        invalid_count += 1

if not valid_rows:
    st.warning("No valid records available.")
    st.stop()

latest = valid_rows[-1]

# 4 Βασικές Ενότητες
c1, c2, c3, c4 = st.columns(4)
c1.metric("Data Quality", f"{latest['qual_val']}/100")
c2.metric("Risk Index", f"{latest['risk_val']:.2f}")
c3.metric("Spacecraft Energy", f"{latest['energy_val']:.0f}%")
c4.metric("Decision", latest.get("action", "N/A"))

# Decision Explanation
st.subheader("Decision Explanation")
reason = latest.get("reason", "No explanation provided.")
action = latest.get("action", "UNKNOWN")

if action == "NORMAL":
    st.success(f"**NORMAL:** {reason}")
elif action == "LIMITED":
    st.info(f"**LIMITED:** {reason}")
else:
    st.warning(f"**PROTECTIVE ({latest.get('status', '')}):** {reason}")

if invalid_count > 0:
    st.error(f"⚠️ Εντοπίστηκαν {invalid_count} ελλιπείς/εσφαλμένες εγγραφές στο αρχείο δεδομένων.")

# Γραφήματα Ενέργειας & Κινδύνου
g1, g2 = st.columns(2)
with g1:
    st.subheader("Γράφημα Μεταβολής Κινδύνου")
    st.line_chart([r["risk_val"] for r in valid_rows])
with g2:
    st.subheader("Γράφημα Ενέργειας (%)")
    st.line_chart([r["energy_val"] for r in valid_rows])

# Ιστορικό Αποφάσεων
st.subheader("Ιστορικό Αποφάσεων (Audit Trail)")
st.dataframe(list(reversed(valid_rows)), width="stretch")
