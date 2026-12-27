"""Turn live telemetry into the evidence format the investigator consumes."""
from datetime import datetime, timezone

from .core import robust_z_score
from .detection import detect


def upstream(edges: list[dict[str, str]], target: str) -> list[str]:
    """Return the target and every component whose failure could reach it."""
    seen = [target]
    for node in seen:
        seen += sorted({e["from"] for e in edges if e["to"] == node} - set(seen))
    return seen


def iso(seconds: float) -> str:
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat()


def metric_evidence(component: str, points: list[tuple[float, float]]) -> dict | None:
    """Sustained deviation supports a fault, a steady series contradicts it."""
    values = [value for _, value in points]
    status = detect(values)["status"]
    if status in ("insufficient_data", "false_alarm"):
        return None
    onset, score = len(values) - 1, 0.0
    if status == "incident":
        baseline = values[:-2]
        score = abs(robust_z_score(baseline + [values[-1]]))
        while onset > 0 and abs(robust_z_score(baseline + [values[onset - 1]])) >= 3.5:
            onset -= 1
    return {"id": f"metric-{component}", "type": "metric", "source": "prometheus",
            "component": component, "observed_at": iso(points[onset][0]),
            "finding": f"{component} error rate is {values[-1]:.3g} ({status})",
            "stance": "supports" if status == "incident" else "contradicts",
            "severity": min(100, round(score * 10)), "direct": True}


def log_evidence(component: str, entries: list[tuple[int, str]]) -> dict | None:
    if not entries:
        return None
    at, line = entries[0]
    return {"id": f"log-{component}", "type": "log", "source": "loki", "component": component,
            "observed_at": iso(at / 1e9), "finding": f"{len(entries)} error lines, first: {line[:200]}",
            "stance": "supports", "severity": min(100, 40 + 10 * len(entries)), "direct": True}


def trace_evidence(component: str, origins: list[tuple[int, str]]) -> dict | None:
    times = [at for at, service in origins if service == component]
    if not times:
        return None
    return {"id": f"trace-{component}", "type": "trace", "source": "jaeger", "component": component,
            "observed_at": iso(times[0] / 1e6),
            "finding": f"{len(times)} failed traces start in {component}",
            "stance": "supports", "severity": min(100, 40 + 10 * len(times)), "direct": True}
