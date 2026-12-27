"""Summarise stored investigations so repeat offenders are easy to see."""
from collections import Counter
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse

router = APIRouter()


def summarise(records: list[dict]) -> dict:
    """Count outcomes overall and for each affected component.

    Only probable diagnoses count towards root causes and average scores,
    because an undetermined result does not blame anything.
    """
    grouped: dict[str, list[dict]] = {}
    for record in records:
        grouped.setdefault(record["component"], []).append(record)

    components = []
    for name, rows in grouped.items():
        probable = [row for row in rows if row["status"] == "probable"]
        causes = Counter(row["root_cause"] for row in probable if row["root_cause"])
        scores = [row["confidence_score"] for row in probable]
        components.append({
            "component": name,
            "incidents": len(rows),
            "diagnosed": len(probable),
            "average_score": round(sum(scores) / len(scores)) if scores else None,
            "root_causes": [{"component": cause, "count": count}
                            for cause, count in sorted(causes.items(), key=lambda x: (-x[1], x[0]))],
        })
    components.sort(key=lambda row: (-row["incidents"], row["component"]))

    return {
        "total": len(records),
        "by_status": dict(Counter(record["status"] for record in records)),
        "components": components,
    }


@router.get("/api/summary")
def history_summary(request: Request):
    return summarise(request.app.state.history.all())


@router.get("/history", include_in_schema=False)
def history_page():
    return FileResponse(Path(__file__).with_name("history.html"), media_type="text/html")
