"""Sentinel detection: decide whether a metric series is abnormal."""
from .core import robust_z_score


def detect(values: list[float], threshold: float = 3.5, sustain: int = 2) -> dict:
    """Flag an incident when the last `sustain` points all deviate from the baseline.

    A single spike that does not persist is reported as a false alarm.
    """
    if sustain < 1 or len(values) < sustain + 4:
        return {"status": "insufficient_data", "scores": []}
    baseline = values[:-sustain]
    scores = [round(robust_z_score(baseline + [v]), 2) for v in values[-sustain:]]
    if all(abs(s) >= threshold for s in scores):
        status = "incident"
    elif any(abs(robust_z_score(baseline + [v])) >= threshold for v in values[-sustain - 2:]):
        status = "false_alarm"
    else:
        status = "normal"
    return {"status": status, "scores": scores}
