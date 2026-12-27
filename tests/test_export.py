from fastapi.testclient import TestClient

from app import app
from causalmind.export import safe_cell, to_csv


def test_empty_export_has_only_the_header():
    assert to_csv([]).strip() == "incident_id,component,status,root_cause,confidence_score,recorded_at"


def test_formulas_are_neutralised():
    assert safe_cell("=HYPERLINK(1)") == "'=HYPERLINK(1)"
    assert safe_cell("@cmd") == "'@cmd"
    assert safe_cell("payment-api") == "payment-api"
    assert safe_cell(None) == ""


def test_download_contains_investigations():
    api = TestClient(app)
    api.post("/api/incidents/db-connection-exhaustion/investigate")
    response = api.get("/api/history.csv")
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    assert len(response.text.strip().splitlines()) == 2
