"""A readable digest of incident history, for sharing with a team."""
from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse

from causalmind.summary import summarise

router = APIRouter()


def to_digest(records: list[dict]) -> str:
    summary = summarise(records)
    lines = ["# Incident digest", "", f"Investigations: {summary['total']}", ""]
    if not summary["components"]:
        lines.append("No investigations recorded yet.")
    for row in summary["components"]:
        name = " ".join(row["component"].split())
        causes = ", ".join(f"{' '.join(c['component'].split())} ({c['count']})"
                           for c in row["root_causes"]) or "not established"
        lines += [f"## {name}", "",
                  f"- Incidents: {row['incidents']}",
                  f"- Diagnosed: {row['diagnosed']}",
                  f"- Root causes: {causes}", ""]
    return "\n".join(lines).rstrip() + "\n"


@router.get("/api/summary.md", response_class=PlainTextResponse)
def history_digest(request: Request):
    return to_digest(request.app.state.history.all())
