import json

from fastapi.testclient import TestClient

from app import FIXTURES, app


def bundle(name="db-connection-exhaustion"):
    data = json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
    return {key: data[key] for key in ("signal", "evidence", "dependencies")}


def test_supplied_evidence_gives_a_markdown_report():
    response = TestClient(app).post("/api/investigations/report.md", json=bundle())
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    for heading in ("# Incident ", "## Timeline", "## Evidence", "## Missing information"):
        assert heading in response.text


def test_supplied_report_does_not_change_history(temporary_history):
    TestClient(app).post("/api/investigations/report.md", json=bundle())
    assert temporary_history.all() == []


def test_invalid_bundle_is_refused():
    response = TestClient(app).post("/api/investigations/report.md", json={"evidence": []})
    assert response.status_code == 422
