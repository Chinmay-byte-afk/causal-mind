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
