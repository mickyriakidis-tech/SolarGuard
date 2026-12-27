MAX_SPEED = 1000


def check_speed(value):
    if value is None:
        return "MISSING"

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return "INVALID_TYPE"

    if value < 0:
        return "SUSPICIOUS_NEGATIVE"

    if value > MAX_SPEED:
        return "NEEDS_REVIEW"

    return "VALID"


measurements = [
    450,
    700,
    None,
    -50,
    1200,
    "500",
    850,
    600,
    None,
    900
]

valid_count = 0
missing_count = 0
invalid_count = 0
review_count = 0

for measurement in measurements:

    result = check_speed(measurement)

    print(f"Measurement: {measurement} | Status: {result}")

    if result == "VALID":
        valid_count += 1

    elif result == "MISSING":
        missing_count += 1

    elif result in ["INVALID_TYPE", "SUSPICIOUS_NEGATIVE"]:
        invalid_count += 1

    elif result == "NEEDS_REVIEW":
        review_count += 1


total = len(measurements)

quality_percentage = (valid_count / total) * 100

print("\n----- BATCH QUALITY REPORT -----")

print("Total measurements:", total)
print("Valid measurements:", valid_count)
print("Missing measurements:", missing_count)
print("Invalid measurements:", invalid_count)
print("Needs review:", review_count)

print("Data quality:", round(quality_percentage, 2), "%")
print("Quality status")
if quality_percentage>=80:
    print("Data Quality : Moderate")
else:
    print("Data Quality : Low")