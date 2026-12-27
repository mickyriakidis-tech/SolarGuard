import os
import json

# Hypothetical spacecraft profile
spacecraft = {
    "name": "SolarGuard-Sat-01",
    "energy_level": 45,
    "battery_capacity": 100,
    "memory_usage": 75,
    "radiation_sensitivity": 0.7,
    "operational_mode": "NORMAL"
}

print("SOLARGUARD - SPACECRAFT PROFILE")
print("--------------------------------")

for key, value in spacecraft.items():
    print(f"{key}: {value}")

# Calculate available energy percentage
energy_percentage = (
    spacecraft["energy_level"]
    / spacecraft["battery_capacity"]
) * 100

# Calculate available memory
memory_available = 100 - spacecraft["memory_usage"]

# Basic resource status
if energy_percentage < 20:
    energy_status = "LOW"
elif energy_percentage < 50:
    energy_status = "MEDIUM"
else:
    energy_status = "GOOD"

if memory_available < 15:
    memory_status = "LOW"
elif memory_available < 40:
    memory_status = "MEDIUM"
else:
    memory_status = "GOOD"

print("\nRESOURCE ANALYSIS")
print("-----------------")
print(f"Energy: {energy_percentage:.1f}%")
print(f"Energy Status: {energy_status}")
print(f"Memory Available: {memory_available:.1f}%")
print(f"Memory Status: {memory_status}")

# Save profile
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
output_dir = os.path.join(BASE_DIR, "outputs")

os.makedirs(output_dir, exist_ok=True)

output_path = os.path.join(
    output_dir,
    "spacecraft_profile.json"
)

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(
        spacecraft,
        file,
        indent=4,
        ensure_ascii=False
    )

print("\nProfile saved successfully!")
print(output_path)