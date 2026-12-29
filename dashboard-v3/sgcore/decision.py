"""Risk score, Decision Confidence Gate, META router, contract and audit log."""
from sgcore.settings import *

RISK_LIMITED, RISK_PROTECTIVE = 35.0, 70.0
UNCERTAINTY_MEDIUM, UNCERTAINTY_LOW = 0.20, 0.35
MIN_QUALITY = 0.60
MIN_BATTERY = 15.0
NAMES = {"v": "Solar wind speed", "n": "Density", "bz": "IMF Bz", "bt": "Total field Bt"}


def risk_parts(v, bz):
    """Risk 0-100: up to 50 points from speed and 50 from southward Bz."""
    return clamp((v - 300.0) / 10.0, 0, 50), clamp(abs(min(0.0, bz)) * 2.5, 0, 50)


def mode_for(risk):
    return "PROTECTIVE" if risk >= RISK_PROTECTIVE else "LIMITED" if risk >= RISK_LIMITED else "NORMAL"


def assess(v, bz, uncertainty=0.05, battery=80.0, n=1.0, bt=1.0, age=0.0) -> dict:
    """The integrated pipeline: validate, score, gate, decide."""
    why = []
    missing = [k for k, x in (("v", v), ("bz", bz), ("n", n), ("bt", bt)) if number(x) is None]
    invalid = []
    if "v" not in missing and not 0 <= v <= 3000:
        invalid.append(NAMES["v"])
    if "bz" not in missing and not -100 <= bz <= 100:
        invalid.append(NAMES["bz"])
    if "n" not in missing and not 0 <= n <= 500:
        invalid.append(NAMES["n"])
    core_missing = [k for k in missing if k in ("v", "bz")]
    if core_missing or invalid:
        if core_missing:
            why.append(["INVALID", " and ".join(NAMES[k] for k in core_missing)
                        + " missing. The risk score needs it, so no score is given."])
        if invalid:
            why.append(["INVALID", "Outside the physical range: " + ", ".join(invalid) + "."])
        return {"risk": None, "parts": [None, None], "confidence": "INVALID", "mode": "LIMITED",
                "review": True, "quality": 0.0 if invalid else 0.30, "uncertainty": uncertainty,
                "missing": missing, "invalid": invalid, "why": why, "blocked": False}

    speed_part, bz_part = risk_parts(v, bz)
    risk = round(speed_part + bz_part, 2)
    quality = 0.95
    for k in missing:
        quality -= 0.10
        uncertainty += 0.05
        why.append(["NOTE", NAMES[k] + " missing. It is shown as missing and not filled in."])
    if age > 60:
        quality -= 0.40
        uncertainty += 0.30
        why.append(["LOW", f"The last measurement is {age:.0f} minutes old (limit 60)."])

    if uncertainty > UNCERTAINTY_LOW or quality < MIN_QUALITY:
        confidence = "LOW"
        why.append(["LOW", f"Uncertainty is {uncertainty:.2f} (limit {UNCERTAINTY_LOW}) and "
                           f"data quality is {quality:.2f} (minimum {MIN_QUALITY:.2f})."])
    elif uncertainty > UNCERTAINTY_MEDIUM:
        confidence = "MEDIUM"
        why.append(["MEDIUM", f"Uncertainty is {uncertainty:.2f}, above {UNCERTAINTY_MEDIUM:.2f}."])
    else:
        confidence = "HIGH"
        why.append(["HIGH", "Speed and Bz are present, recent and in range, and uncertainty is low."])

    blocked = review = False
    if battery < MIN_BATTERY:
        mode, review, blocked = "LIMITED", True, risk >= RISK_PROTECTIVE
        why.append(["SAFETY", f"Battery is {battery:.0f}%, below {MIN_BATTERY:.0f}%. PROTECTIVE mode is not allowed."])
    elif confidence == "LOW":
        mode, review = "LIMITED", True
        why.append(["REVIEW", "The evidence is too weak, so the decision goes to a person."])
    else:
        mode = mode_for(risk)
        review = mode == "PROTECTIVE"
        why.append(["MODE", f"Risk {risk:.1f}: below 35 is NORMAL, 35 to 70 is LIMITED, 70 or more is PROTECTIVE."])
    return {"risk": risk, "parts": [speed_part, bz_part], "confidence": confidence, "mode": mode,
            "review": review, "quality": quality, "uncertainty": uncertainty, "missing": missing,
            "invalid": invalid, "why": why, "blocked": blocked}


def meta_route(quality, uncertainty, task):
    """SolarGuard META router, with the fixed order from adaptive_router.py."""
    if quality < MIN_QUALITY or uncertainty > UNCERTAINTY_LOW:
        return "Human review", f"Quality {quality:.2f}, uncertainty {uncertainty:.2f}: not enough evidence."
    return {"cme": ("Drag-Based Model", "CME travel is a physics task."),
            "pattern": ("1D-CNN", "A 24-hour pattern is a time-series task."),
            "explain": ("Grounded assistant", "Explanations use stored evidence."),
            }.get(task, ("Risk score and gate", "Several factors are combined."))


VALID_ACTIONS = ("NORMAL", "PROTECTIVE", "LIMITED")
VALID_STATUSES = ("READY_FOR_HUMAN_REVIEW", "REVIEW_REQUIRED", "BLOCKED", "APPROVED", "REJECTED")


@dataclass
class DecisionRecord:
    timestamp: str
    scenario_id: str
    action: str
    risk_score: float | None      # 0 to 1, or None when no score was given
    data_quality: float           # 0 to 100
    explanation: str
    status: str
    confidence: str = "INVALID"


def validate_decision(r: DecisionRecord) -> list[str]:
    errors = []
    if r.action not in VALID_ACTIONS:
        errors.append("Invalid action")
    if r.risk_score is not None and not 0 <= r.risk_score <= 1:
        errors.append("Risk score must be between 0 and 1")
    if r.risk_score is None and r.confidence != "INVALID":
        errors.append("Risk score is missing")
    if not 0 <= r.data_quality <= 100:
        errors.append("Data quality must be between 0 and 100")
    if not r.scenario_id:
        errors.append("Scenario ID is missing")
    if not r.explanation:
        errors.append("Explanation is missing")
    if r.status not in VALID_STATUSES:
        errors.append("Invalid status")
    return errors


def record_decision(state: dict, status: str) -> dict:
    from sgcore.evaluate import evaluate
    result = evaluate(state)
    record = DecisionRecord(datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            str(state.get("name") or "Custom inputs")[:80], result["mode"],
                            None if result["risk"] is None else result["risk"] / 100,
                            100 * result["quality"], " ".join(w[1] for w in result["why"]),
                            status, result["conf"])
    errors = validate_decision(record)
    if errors:
        return {"ok": False, "message": "; ".join(errors)}
    DATA_DIR.mkdir(exist_ok=True)
    is_new = not AUDIT_FILE.exists()
    with open(AUDIT_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(["timestamp", "scenario", "action", "risk_score", "data_quality",
                             "confidence", "status", "explanation"])
        # a leading =, +, - or @ would run as a formula in Excel
        name = record.scenario_id
        name = "'" + name if name[:1] in "=+-@" else name
        writer.writerow([record.timestamp, name, record.action, record.risk_score,
                         round(record.data_quality, 1), record.confidence, record.status, record.explanation])
    log(f"Decision {status.lower()}: {record.action} ({record.scenario_id})")
    return {"ok": True, "message": f"Saved as {status.lower()} in {AUDIT_FILE.name}", "audit": read_audit()}


def read_audit(limit=8) -> list[dict]:
    if not AUDIT_FILE.exists():
        return []
    with open(AUDIT_FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))[-limit:][::-1]
