from fastapi.testclient import TestClient

from app import app
from causalmind import live
from demo_controller.simulator import app as simulator


def run(monkeypatch, fault):
    monkeypatch.setenv("FAULT", fault)
    monkeypatch.setattr(live, "client_for", lambda _: TestClient(simulator))
    return TestClient(app).post("/api/live/investigate/web").json()


def test_injected_database_fault_is_traced_to_its_source(monkeypatch):
    report = run(monkeypatch, "database")
    assert report["root_cause"]["component"] == "database"
    assert report["causal_chain"] == ["database", "payments", "web"]


def test_healthy_platform_reports_no_incident(monkeypatch):
    assert run(monkeypatch, "")["status"] == "no_incident"


def test_live_diagnosis_is_saved_to_history(monkeypatch):
    report = run(monkeypatch, "database")
    saved = TestClient(app).get(f"/api/history/{report['incident_id']}").json()
    assert saved["root_cause"] == "database"


def test_earlier_live_incidents_raise_the_history_score(monkeypatch):
    run(monkeypatch, "database")
    monkeypatch.setattr(live.time, "time", lambda start=live.time.time(): start + 5)
    assert run(monkeypatch, "database")["score_breakdown"]["history"] > 0


def test_live_diagnosis_includes_readable_report(monkeypatch):
    assert "## Timeline" in run(monkeypatch, "database")["report_markdown"]
