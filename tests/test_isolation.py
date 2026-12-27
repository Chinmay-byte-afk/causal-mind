from fastapi.testclient import TestClient

from app import ROOT, app


def test_history_starts_empty_and_is_temporary(temporary_history):
    assert temporary_history.path.parent != ROOT / ".data"
    assert temporary_history.all() == []


def test_investigations_go_to_the_temporary_file(temporary_history):
    response = TestClient(app).post("/api/incidents/db-connection-exhaustion/investigate")
    assert response.status_code == 200
    assert len(temporary_history.all()) == 1
    assert temporary_history.path.is_file()
