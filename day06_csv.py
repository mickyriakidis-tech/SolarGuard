import csv
import os

file_path = os.path.join(
    "data",
    "solar_wind_sample.csv"
)

print("SOLARGUARD - DAY 6")
print("-------------------------")

try:

    with open(
        file_path,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        print("RAW HEADERS:", reader.fieldnames)

        if not reader.fieldnames:
            raise ValueError("CSV has no headers")

        headers = {
            name.strip().lower(): name
            for name in reader.fieldnames
            if name
        }

        if "timestamp" not in headers:
            raise ValueError("Missing timestamp column")

        if "speed" not in headers:
            raise ValueError("Missing speed column")

        print("\nDATA RECORDS")
        print("-------------------------")

        count = 0

        for row in reader:

            timestamp = row[headers["timestamp"]]
            raw_speed = row[headers["speed"]]

            try:
                speed = float(raw_speed)
            except (ValueError, TypeError):
                print("Invalid speed:", raw_speed)
                continue

            print("Timestamp:", timestamp)
            print("Speed:", speed)

            count += 1

        print("\n-------------------------")
        print("TOTAL RECORDS:", count)

except FileNotFoundError:

    print("ERROR: CSV file not found")

except ValueError as error:

    print("ERROR:", error)

except OSError as error:

    print("FILE ERROR:", error)