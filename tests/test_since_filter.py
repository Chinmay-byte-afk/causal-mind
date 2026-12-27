from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app import app


def seed(history):
    history.record({"incident_id": "a", "signal": {"component": "web"},
                    "status": "probable", "root_cause": None, "confidence_score": 1})


def total(since):
    return TestClient(app).get("/api/history", params={"since": since}).json()["total"]


def test_older_date_keeps_the_record(temporary_history):
    seed(temporary_history)
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    assert total(yesterday.isoformat()) == 1


def test_later_date_hides_the_record(temporary_history):
    seed(temporary_history)
    tomorrow = datetime.now(timezone.utc) + timedelta(days=1)
    assert total(tomorrow.isoformat()) == 0


def test_date_without_a_time_zone_is_read_as_utc(temporary_history):
    seed(temporary_history)
    assert total("2000-01-01T00:00:00") == 1


def test_bad_date_is_refused():
    assert TestClient(app).get("/api/history", params={"since": "soon"}).status_code == 422
