from fastapi.testclient import TestClient

from app import app
from causalmind import live
from demo_controller.simulator import app as simulator


def run(monkeypatch, fault):
    monkeypatch.setenv("FAULT", fault)
    monkeypatch.setattr(live, "client_for", lambda _: TestClient(simulator))
    return TestClient(app).post("/api/live/investigate/web").json()
