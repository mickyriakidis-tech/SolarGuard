"""Digital Twin and fleet (hypothetical spacecraft)."""
from sgcore.settings import *
from sgcore.decision import *

CONSUMPTION = {"NORMAL": (4.0, 3.0), "LIMITED": (2.0, 1.5), "PROTECTIVE": (6.5, 0.5)}
SOLAR_CHARGE = 1.5               # % per step; none in PROTECTIVE mode


class SpacecraftDigitalTwin:
    def __init__(self, energy=100.0, memory=10.0):
        self.energy, self.memory, self.status, self.steps = energy, memory, "NOMINAL", 0
        self.validate()

    def validate(self):
        if not 0 <= self.energy <= 100 or not 0 <= self.memory <= 100:
            raise ValueError("Energy and memory must be between 0 and 100")

    def step(self, action):
        if action not in CONSUMPTION:
            raise ValueError(f"Invalid action: {action}")
        drain, memory = CONSUMPTION[action]
        charge = 0.0 if action == "PROTECTIVE" else SOLAR_CHARGE
        self.energy = clamp(self.energy - drain + charge, 0, 100)
        self.memory = clamp(self.memory + memory, 0, 100)
        self.status = ("CRITICAL_RESOURCE" if self.energy < 20 or self.memory > 90 else
                       {"PROTECTIVE": "SHIELDED", "LIMITED": "CONSERVING", "NORMAL": "NOMINAL"}[action])
        self.steps += 1


def simulate_twin(inputs, battery, policy="", steps=12):
    """Run the twin. Without a fixed policy the gate decides again at every step."""
    twin = SpacecraftDigitalTwin(battery, 15.0)
    out = {"t": [0], "energy": [twin.energy], "memory": [twin.memory], "mode": [], "status": [twin.status]}
    for i in range(steps):
        action = policy or assess(**inputs, battery=twin.energy)["mode"]
        twin.step(action)
        out["t"].append(i + 1)
        out["energy"].append(twin.energy)
        out["memory"].append(twin.memory)
        out["mode"].append(action)
        out["status"].append(twin.status)
    out["mode"].append(out["mode"][-1])
    return out


FLEET = [("CubeSat 3U", "LEO", 32.0, 1.25, 7.5), ("LEO Earth observer", "LEO", 78.0, 1.00, 5.5),
         ("GEO communications", "GEO", 88.0, 1.15, 6.0), ("Deep space probe", "Heliocentric", 55.0, 1.35, 8.0)]
STORM = [(390, -2, .96, .05), (440, -4.5, .95, .08), (560, -8, .93, .12), (650, -11, .52, .42),
         (760, -15, .91, .12), (820, -17.5, .90, .14), (790, -16, .91, .13), (680, -12, .92, .11),
         (590, -8.5, .58, .38), (480, -5, .94, .08), (410, -3, .96, .06), (380, -2, .97, .05)]


def simulate_fleet():
    fleet = []
    for name, orbit, energy, sensitivity, drain in FLEET:
        track, modes = [energy], []
        for wind, bz, quality, unc in STORM:
            base = min(100.0, max(0.0, (wind - 300) / 10) + max(0.0, abs(min(0.0, bz)) * 2.5))
            risk = min(100.0, base * sensitivity)
            if energy < 15 or quality < 0.60 or unc > 0.35:
                mode = "LIMITED"
            elif risk >= 70 and energy >= 25:
                mode = "PROTECTIVE"
            else:
                mode = "LIMITED" if risk >= 40 else "NORMAL"
            energy += {"PROTECTIVE": -drain, "LIMITED": -2.2 + 1.2, "NORMAL": -3.5 + 1.8}[mode]
            energy = clamp(energy, 0, 100)
            track.append(round(energy, 1))
            modes.append(mode)
        fleet.append({"name": name, "orbit": orbit, "energy": track, "modes": modes,
                      "final": track[-1], "low": min(track)})
    return fleet
