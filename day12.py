import os
import json
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load space weather data
space_weather_path = os.path.join(
    BASE_DIR, "data", "space_weather_2.csv"
)

df = pd.read_csv(space_weather_path)

df["speed"] = pd.to_numeric(
    df["speed"], errors="coerce"
)

df["bz"] = pd.to_numeric(
    df["bz"], errors="coerce"

)

df["bz"] = pd.to_numeric(
    df["bz"], errors="coerce"
)

# Load spacecraft profile
profile_path = os.path.join(
    BASE_DIR, "outputs", "spacecraft_profile.json"
)

with open(profile_path, "r", encoding="utf-8") as file:
    spacecraft = json.load(file)

# Check valid data
valid = df["speed"].notna() & df["bz"].notna()
df = df.loc[valid].copy()

if df.empty:
    raise ValueError("No valid weather data found.")

# Environmental scoring
def speed_score(speed):
    if speed < 400:
        return 10
    elif speed < 500:
        return 25
    elif speed < 600:
        return 50
    return 75


def bz_score(bz):
    if bz >= 0:
        return 10
    elif bz > -5:
        return 35
    elif bz > -10:
        return 65
    return 85


df["speed_score"] = df["speed"].apply(speed_score)
df["bz_score"] = df["bz"].apply(bz_score)

df["environmental_risk"] = (
    0.5 * df["speed_score"]
    + 0.5 * df["bz_score"]
)

# Spacecraft resource analysis
energy_percentage = (
    spacecraft["energy_level"]
    / spacecraft["battery_capacity"]
) * 100

memory_available = (
    100 - spacecraft["memory_usage"]
)

sensitivity = spacecraft["radiation_sensitivity"]

# Illustrative resource condition score
resource_score = (
    0.5 * (100 - energy_percentage)
    + 0.3 * (100 - memory_available)
    + 0.2 * (sensitivity * 100)
)

# Combine environmental and resource scores
df["combined_score"] = (
    0.7 * df["environmental_risk"]
    + 0.3 * resource_score
)

def classify(score):
    if score < 30:
        return "LOW"
    elif score < 60:
        return "MEDIUM"
    return "HIGH"


df["combined_level"] = df["combined_score"].apply(classify)

# Display results
print("SOLARGUARD - INTEGRATED ASSESSMENT")
print("----------------------------------")

print("\nSpacecraft:", spacecraft["name"])
print("Energy:", energy_percentage, "%")
print("Available Memory:", memory_available, "%")
print("Radiation Sensitivity:", sensitivity)

print("\nResource Score:", round(resource_score, 2))

print("\nAssessment Results:")
print(
    df[
        ["speed", "bz", "environmental_risk",
         "combined_score", "combined_level"]
    ].to_string(index=False)
)

# Save results
output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

output_path = os.path.join(
    output_dir, "day12_integrated_results.csv"
)

df.to_csv(output_path, index=False)

print("\nResults saved:", output_path)
