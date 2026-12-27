MAX_SPEED = 1000
def check_speed(value):

    # 1. Έλεγχος αν λείπει η μέτρηση
    if value is None:
        return "MISSING"

    # 2. Έλεγχος τύπου δεδομένων
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return "INVALID_TYPE"

    # 3. Έλεγχος αρνητικής ταχύτητας
    if value < 0:
        return "SUSPICIOUS_NEGATIVE"

    # 4. Έλεγχος υπερβολικά μεγάλης τιμής
    if value > MAX_SPEED:
        return "NEEDS_REVIEW"

    # 5. Αρχικός έλεγχος επιτυχής
    return "INITIAL_CHECK_OK"


# -----------------------------
# TEST DATA
# -----------------------------

measurements = [
    450,
    700,
    None,
    -50,
    1200,
    "500",
    850
]


# -----------------------------
# EXECUTION
# -----------------------------

for measurement in measurements:

    result = check_speed(measurement)

    print(
        f"Measurement: {measurement} "
        f"| Status: {result}"
    )