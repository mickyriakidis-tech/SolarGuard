"""
ADDITION 8: verification matrix
Data file: solarguard_data/addons/verification.json

Numbered requirements, each tied to an automatic test, as space projects do.
"""
import time

TITLE = "Verification"
REFRESH = 15
VERSION = 1

# number, requirement, words that identify its test
REQUIREMENTS = [
    ("SG-01", "The system shall mark a decision INVALID when Bz is missing and shall not fill it in.", "Missing Bz is INVALID"),
    ("SG-02", "The system shall send decisions with high uncertainty to a person.", "High uncertainty goes"),
    ("SG-03", "The system shall reject measurements outside physical limits.", "Impossible measurements"),
    ("SG-04", "The system shall block PROTECTIVE mode below 15% battery.", "PROTECTIVE is blocked"),
    ("SG-05", "The system shall lower confidence when data is older than one hour.", "Data older than an hour"),
    ("SG-06", "The system shall ask for review of every PROTECTIVE decision.", "A storm gives PROTECTIVE"),
    ("SG-07", "The assistant shall not be able to change a decision.", "The assistant cannot"),
    ("SG-08", "The system shall refuse decision records that break the contract.", "The decision contract"),
    ("SG-09", "The twin shall keep energy and memory between 0 and 100%.", "The twin stays"),
    ("SG-10", "The CME model shall agree with numerical integration within 0.1 hours.", "The CME formula"),
    ("SG-11", "The system shall read both NOAA file layouts.", "Both NOAA file"),
    ("SG-12", "The storm replay shall use no data from the future.", "Storm replay fills"),
    ("SG-13", "The journal shall refuse forecasts made after the outcome.", "The journal refuses"),
    ("SG-14", "Satellite positions shall agree with SGP4 within 25 km.", "Satellite position"),
    ("SG-15", "The system shall read NASA DONKI CME records.", "DONKI CME records"),
    ("SG-16", "The report shall be produced even when data is missing.", "The PDF report"),
    ("SG-17", "The system shall predict real storm hours with a stated error.", None),
    ("SG-18", "The risk limits shall be validated against real spacecraft anomalies.", None),
]
LIMITS = [
    "The risk limits (35 and 70) are design choices. No spacecraft anomaly data has been used.",
    "The spacecraft, its battery and its faults are hypothetical.",
    "Models are trained on cleaned hourly data. Real-time data has more gaps and noise.",
    "The CME model assumes a constant solar wind and a head-on CME.",
    "One developer team wrote both the program and its tests. Nobody independent has reviewed it.",
]


def build(sg):
    while sg.TRAINER.busy:
        time.sleep(2)
    results = sg.run_tests() + sg.ADDONS.checks()
    rows = []
    for number, text, key in REQUIREMENTS:
        if key:
            found = [t for t in results if t[0].startswith(key)]
            rows.append([number, text, "Automatic test", ("Pass" if all(t[1] for t in found) else "Fail") if found else "Not run"])
        elif number == "SG-17":
            X, replay = sg.TRAINER.results, sg.ADDONS.data("storm_replay")
            real = X and X["real"] and X["models"]["Hybrid"]["storm"] is not None
            rows.append([number, text, "Test on NASA data" + (f": {X['models']['Hybrid']['storm']:.1f} nT in storm hours" if real else ""),
                         "Done" if real and replay else "Partly done" if real else "Open"])
        else:
            rows.append([number, text, "Needs an anomaly database", "Open"])
    return {"rows": rows, "limits": LIMITS, "tests": len(results), "passed": sum(bool(t[1]) for t in results)}
