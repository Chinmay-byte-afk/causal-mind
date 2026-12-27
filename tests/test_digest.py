from fastapi.testclient import TestClient

from app import app
from causalmind.digest import to_digest


def test_empty_digest_says_so():
    assert "No investigations recorded yet." in to_digest([])


def test_names_cannot_add_headings():
    record = {"component": "web\n# fake", "status": "probable",
              "root_cause": "db", "confidence_score": 80}
    text = to_digest([record])
    assert "\n# fake" not in text
    assert "- Root causes: db (1)" in text


def test_digest_endpoint():
    api = TestClient(app)
    api.post("/api/incidents/db-connection-exhaustion/investigate")
    response = api.get("/api/summary.md")
    assert response.status_code == 200
    assert "Investigations: 1" in response.text
