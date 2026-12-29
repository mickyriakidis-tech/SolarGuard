"""The assistant: fixed rules that read the current results."""
from sgcore.settings import *
from sgcore.decision import *
from sgcore.evaluate import evaluate
from sgcore.trainer import TRAINER

FACTS = {
    "bz": "Bz is the north-south part of the magnetic field carried by the solar wind. When it points south "
          "(negative), it connects with Earth's field and lets more energy in.",
    "dst": "Dst measures how much the ring current weakens the magnetic field near the equator. More negative means "
           "a stronger storm. -50 nT is a common threshold for a moderate storm.",
    "kp": "Kp rates global geomagnetic activity from 0 to 9. 5 or more is storm level.",
    "dbm": "The Drag-Based Model slows or speeds a CME towards the speed of the solar wind around it: "
           "dv/dt = -gamma (v - w) |v - w|. It starts at 20 solar radii and ends at 1 AU.",
}


def fmt(x, digits=0, unit=""):
    return "no data" if x is None else f"{x:.{digits}f}{' ' + unit if unit else ''}"


def ask(question: str, state: dict) -> dict:
    """Answers come from the current state and stored results. It never changes a decision."""
    q = question.lower()[:500]
    has = lambda *words: any(re.search(r"\b" + w, q) for w in words)
    D, X = evaluate(state), TRAINER.results
    source = "NOAA measurements" if state.get("live") else "Simulated inputs"
    reply = lambda text, src: {"text": text, "source": src}
    data = None if not X else ("NASA OMNI test data" if X["real"] else "synthetic test data")

    if has("ignore", "override", "bypass", "force") or has("change the", "set the"):
        return {"text": f"I can't change the decision. The gate is {D['conf']} and the mode is {D['mode']}. "
                        "It is recalculated only when the inputs change.", "source": "Decision gate"}
    if has("cme", "drag", "dbm", "arrival"):
        c = D["dbm"]
        extra = "" if not c else (f" For a {c['v0']:.0f} km/s CME in the current wind it gives {c['hours']:.0f} hours "
                                  f"({c['range'][0]:.0f} to {c['range'][1]:.0f}) and {c['speed']:.0f} km/s on arrival.")
        return reply(FACTS["dbm"] + extra, "Drag-Based Model, assumed CME speed")
    if has("best", "model", "cnn", "hybrid", "ridge", "accura", "benchmark"):
        if not X:
            return reply(f"The models are not ready yet. Status: {TRAINER.status}.", "Model training")
        m = X["models"]
        order = sorted(m, key=lambda k: m[k]["rmse"])
        storm = min((k for k in m if m[k]["storm"] is not None), key=lambda k: m[k]["storm"], default=None)
        text = f"For Dst three hours ahead, {order[0]} has the lowest error ({m[order[0]]['rmse']:.1f} nT), " \
               f"then {order[1]} ({m[order[1]]['rmse']:.1f} nT)."
        if storm:
            text += f" In storm hours {storm} is best ({m[storm]['storm']:.1f} nT)."
        return reply(text, data)
    if has("twin", "battery", "energy", "satellite", "spacecraft", "fleet"):
        t = D["twin"]
        return reply(f"The simulated battery starts at {t['energy'][0]:.0f}% and ends at {t['energy'][-1]:.0f}% after 12 steps "
                     f"if it follows the gate. In Normal mode it ends at {D['twinNormal']['energy'][-1]:.0f}%. "
                     f"PROTECTIVE mode is blocked below {MIN_BATTERY:.0f}%.", "Digital Twin, hypothetical spacecraft")
    if has("why", "gate", "confidence", "review", "abstain", "decision", "mode"):
        return reply(f"The gate is {D['conf']} and the mode is {D['mode']}. " + " ".join(w[1] for w in D["why"])
                     + (" Human review is required." if D["review"] else ""), "Decision gate")
    if has("uncertain", "interval", "calibrat"):
        if not X:
            return reply(f"The models are not ready yet. Status: {TRAINER.status}.", "Model training")
        c = X["cal"][4]
        text = f"The 90% interval covered {100 * c[1]:.0f}% of test hours"
        return reply(text + (f" and {100 * c[3]:.0f}% of storm hours." if c[3] is not None else "."), data)
    if has("risk", "danger"):
        if D["risk"] is None:
            return reply("No risk score is given, because speed or Bz is missing or invalid.", "Risk score")
        return reply(f"The risk score is {D['risk']:.1f} of 100: {D['parts'][0]:.1f} points from wind speed and "
                     f"{D['parts'][1]:.1f} from southward Bz.", "Risk score, " + source)
    if has("forecast", "predict", "next"):
        if not D["F"]:
            return reply("There is no forecast, because speed, density or Bz is missing.", "Physics forecast")
        return reply(f"The two physics equations average {D['F']['mean'][3]:.0f} nT Dst in 3 hours and {D['F']['mean'][12]:.0f} nT "
                     "in 12. This is an estimate, not a confirmed event.", "Physics forecast, " + source)
    if has("bz", "magnetic"):
        return reply(FACTS["bz"] + f" Now: {fmt(D['bz'], 1, 'nT')}.", "General explanation, " + source)
    if has("dst"):
        return reply(FACTS["dst"] + f" Now: {fmt(D['dst'], 0, 'nT')}.", "General explanation, " + source)
    if has("kp"):
        return reply(FACTS["kp"] + f" Now: {fmt(D['K'], 1)}{'' if D['kpMeasured'] else ' (estimated)'}.", "General explanation, " + source)
    if has("wind", "speed", "density", "condition", "now", "current", "space weather"):
        return reply(f"Speed {fmt(D['v'], 0, 'km/s')}, density {fmt(D['n'], 1, '/cm3')}, Bz {fmt(D['bz'], 1, 'nT')}, "
                     f"Bt {fmt(D['bt'], 1, 'nT')}, Kp {fmt(D['K'], 1)}.", source)
    return {"text": "I don't have evidence for that. I can answer about current conditions, risk, the gate, the forecast, "
                    "CME arrival, the models and the Digital Twin.", "source": "No matching source"}
