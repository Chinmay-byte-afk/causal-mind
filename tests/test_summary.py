from fastapi.testclient import TestClient

from app import app
from causalmind.summary import summarise


def record(component, status="probable", cause="database", score=80):
    return {"component": component, "status": status, "root_cause": cause,
            "confidence_score": score}


def test_empty_history():
    assert summarise([]) == {"total": 0, "by_status": {}, "components": []}


def test_counts_causes_and_scores_from_probable_results_only():
    rows = [record("web", score=70), record("web", score=90),
            record("web", "insufficient_evidence", None, 0), record("api", cause="cache")]
    result = summarise(rows)
    assert result["total"] == 4
    assert result["by_status"] == {"probable": 3, "insufficient_evidence": 1}
    web, api = result["components"]
    assert (web["component"], web["incidents"], web["diagnosed"]) == ("web", 3, 2)
    assert web["average_score"] == 80
    assert web["root_causes"] == [{"component": "database", "count": 2}]
    assert api["root_causes"] == [{"component": "cache", "count": 1}]


def test_undiagnosed_component_has_no_average():
    row = summarise([record("web", "insufficient_evidence", None, 0)])["components"][0]
    assert row["average_score"] is None and row["root_causes"] == []


def test_summary_endpoint(monkeypatch):
    monkeypatch.setattr(app.state.history, "all", lambda: [record("web")])
    body = TestClient(app).get("/api/summary").json()
    assert body["total"] == 1 and body["components"][0]["component"] == "web"


def test_history_page_is_served():
    response = TestClient(app).get("/history")
    assert response.status_code == 200
    assert "Incident history" in response.text
    assert "/api/summary" in response.text
