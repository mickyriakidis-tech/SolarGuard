import os
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

file_path = os.path.join(
    BASE_DIR, "data", "space_weather_2.csv"
)

df = pd.read_csv(file_path)

df["timestamp"] = pd.to_datetime(df["timestamp"])
df["speed"] = pd.to_numeric(df["speed"], errors="coerce")
df["bz"] = pd.to_numeric(df["bz"], errors="coerce")

# Check data validity
valid_data = (
    df["speed"].notna()
    & df["bz"].notna()
)

df = df.loc[valid_data].copy()

if df.empty:
    raise ValueError("No valid space weather data found.")

# Educational scoring functions
def speed_score(speed):
    if speed < 400:
        return 10
    elif speed < 500:
        return 25
    elif speed < 600:
        return 50
    else:
        return 75


def bz_score(bz):
    if bz >= 0:
        return 10
    elif bz > -5:
        return 35
    elif bz > -10:
        return 65
    else:
        return 85


# Calculate component scores
df["speed_score"] = df["speed"].apply(speed_score)
df["bz_score"] = df["bz"].apply(bz_score)

# Combine the two scores
df["risk_score"] = (
    0.5 * df["speed_score"]
    + 0.5 * df["bz_score"]
)

# Classify risk
def classify_risk(score):
    if score < 30:
        return "LOW"
    elif score < 60:
        return "MEDIUM"
    else:
        return "HIGH"


df["risk_level"] = df["risk_score"].apply(classify_risk)

print("SOLARGUARD - INITIAL RISK ASSESSMENT")
print("------------------------------------")

print(df[
    ["timestamp", "speed", "bz",
     "speed_score", "bz_score",
     "risk_score", "risk_level"]
].to_string(index=False))

print("\nAverage Risk Score:", round(df["risk_score"].mean(), 2))
print("Maximum Risk Score:", round(df["risk_score"].max(), 2))
print("Minimum Risk Score:", round(df["risk_score"].min(), 2))

# Plot risk score
plt.figure(figsize=(11, 6))

plt.plot(
    df["timestamp"],
    df["risk_score"],
    marker="o",
    label="Educational Risk Score"
)

plt.axhline(30, linestyle="--", label="LOW/MEDIUM boundary")
plt.axhline(60, linestyle="--", label="MEDIUM/HIGH boundary")

plt.title("SolarGuard - Initial Risk Assessment")
plt.xlabel("Timestamp")
plt.ylabel("Risk Score (0-100)")
plt.ylim(0, 100)
plt.xticks(rotation=45)
plt.grid(True)
plt.legend()
plt.tight_layout()

output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

output_path = os.path.join(
    output_dir, "day10_risk_assessment.png"
)

plt.savefig(output_path)
plt.show()

# Save calculated results
csv_output = os.path.join(
    output_dir, "day10_risk_results.csv"
)

df.to_csv(csv_output, index=False)

print("\nFiles saved:")
print(output_path)
print(csv_output)