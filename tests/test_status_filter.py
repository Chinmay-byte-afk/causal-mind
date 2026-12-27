from fastapi.testclient import TestClient

from app import app


def seed(history, incident_id, status, component="web"):
    history.record({"incident_id": incident_id, "signal": {"component": component},
                    "status": status, "root_cause": None, "confidence_score": 0})


def ids(query):
    body = TestClient(app).get("/api/history" + query).json()
    return [item["incident_id"] for item in body["items"]], body["total"]


def test_history_can_be_filtered_by_status(temporary_history):
    seed(temporary_history, "a", "probable")
    seed(temporary_history, "b", "insufficient_evidence")
    assert ids("?status=probable") == (["a"], 1)
    assert ids("") == (["a", "b"], 2)


def test_status_and_component_filters_combine(temporary_history):
    seed(temporary_history, "a", "probable", "web")
    seed(temporary_history, "b", "probable", "api")
    assert ids("?status=probable&component=api") == (["b"], 1)


def test_unknown_status_matches_nothing(temporary_history):
    seed(temporary_history, "a", "probable")
    assert ids("?status=nope") == ([], 0)
