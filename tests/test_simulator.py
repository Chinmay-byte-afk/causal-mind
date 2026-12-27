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
