"""Download stored investigations as a spreadsheet-friendly CSV file."""
import csv
import io

from fastapi import APIRouter, Request
from fastapi.responses import Response

router = APIRouter()

COLUMNS = ("incident_id", "component", "status", "root_cause", "confidence_score", "recorded_at")


def safe_cell(value):
    """Stop spreadsheet programs from running stored text as a formula."""
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


def to_csv(records: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(COLUMNS)
    for record in records:
        writer.writerow(safe_cell(record.get(column)) for column in COLUMNS)
    return buffer.getvalue()


@router.get("/api/history.csv")
def history_csv(request: Request):
    return Response(to_csv(request.app.state.history.all()), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="incident-history.csv"'})
