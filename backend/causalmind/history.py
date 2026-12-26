"""File-backed store of past investigations."""
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class IncidentHistory:
    def __init__(self, path: Path):
        self.path = Path(path)

    def all(self) -> list[dict[str, Any]]:
        if not self.path.is_file():
            return []
        return json.loads(self.path.read_text(encoding="utf-8"))

    def record(self, report: dict[str, Any]) -> dict[str, Any]:
        root = report.get("root_cause")
        entry = {
            "incident_id": report["incident_id"],
            "component": report["signal"]["component"],
            "status": report["status"],
            "root_cause": root["component"] if root else None,
            "confidence_score": report["confidence_score"],
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        }
        # Re-running an incident replaces its old entry, so it is not counted twice.
        entries = [e for e in self.all() if e["incident_id"] != entry["incident_id"]]
        entries.append(entry)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(entries, indent=2), encoding="utf-8")
        return entry

    def for_component(self, component: str) -> list[dict[str, Any]]:
        return [e for e in self.all() if e["component"] == component]
