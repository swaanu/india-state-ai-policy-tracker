PRIORITY = ("Oversight", "Policy", "Budget", "MoU", "Infrastructure", "Deployment")
STAGES = ("Announced", "Approved", "Initiated", "Pilot", "Operational")
EVIDENCE = {
    "proposal": 1,
    "approval": 2,
    "order": 2,
    "funds_released": 3,
    "signed": 3,
    "formed": 3,
    "started": 3,
    "pilot": 4,
    "available": 5,
    "in_use": 5,
}


def labels(value, allowed):
    values = {part.strip() for part in value.split("|")}
    invalid = values.difference(allowed)
    if invalid:
        raise ValueError(f"Review missing or unknown labels: {sorted(invalid)}")
    return values


def classify(event):
    matches = labels(event["categories"], PRIORITY)
    category = next(name for name in PRIORITY if name in matches)
    evidence = labels(event["evidence"], EVIDENCE)
    stage_id = max(EVIDENCE[key] for key in evidence)
    status = event["status"].strip()
    if status not in ("", "Pause reported", "Paused", "Cancelled"):
        raise ValueError(f"Check status: {status}")
    return dict(category=category, stage_id=stage_id, stage=STAGES[stage_id - 1], status=status)
