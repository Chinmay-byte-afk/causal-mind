import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import app
from causalmind import live


def fake(monkeypatch, body, status=200):
    transport = httpx.MockTransport(lambda r: httpx.Response(status, json=body))
    monkeypatch.setattr(live, "client_for", lambda _: httpx.Client(transport=transport, base_url="http://t"))


def test_unconfigured_backend_is_reported(monkeypatch):
    monkeypatch.delenv("PROMETHEUS_URL", raising=False)
    with pytest.raises(HTTPException) as error:
        live.client_for("PROMETHEUS_URL")
    assert error.value.status_code == 503


def test_backend_failure_becomes_502():
    def fail():
        raise httpx.ConnectError("down")
    with pytest.raises(HTTPException) as error:
        live.guarded(fail)
    assert error.value.status_code == 502


def test_dependencies_endpoint(monkeypatch):
    fake(monkeypatch, {"data": [{"parent": "api", "child": "db"}]})
    assert TestClient(app).get("/api/live/dependencies").json()["items"] == [{"from": "db", "to": "api"}]


def test_live_detection_flags_sustained_rise(monkeypatch):
    values = [[i, str(v)] for i, v in enumerate([1, 2, 1, 2, 1, 2, 40, 45])]
    fake(monkeypatch, {"data": {"result": [{"values": values}]}})
    assert TestClient(app).get("/api/live/detect/error_rate").json()["status"] == "incident"


def test_unknown_metric_is_refused():
    assert TestClient(app).get("/api/live/detect/up").status_code == 404


def test_live_logs_are_masked(monkeypatch):
    fake(monkeypatch, {"data": {"result": [{"values": [["1", "token=abc123 error"]]}]}})
    assert TestClient(app).get("/api/live/logs/errors").json()["items"] == ["token=[REDACTED] error"]


def test_health_counts_configured_backends(monkeypatch):
    for name in ("PROMETHEUS_URL", "LOKI_URL", "JAEGER_URL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LOKI_URL", "http://loki:3100")
    assert TestClient(app).get("/api/health").json()["providers_configured"] == 1


def test_integrations_show_configured_backend_without_url(monkeypatch):
    monkeypatch.setenv("JAEGER_URL", "http://secret-host:16686")
    body = TestClient(app).get("/api/integrations")
    status = {item["name"]: item["status"] for item in body.json()["items"]}
    assert status["Jaeger"] == "configured" and "secret-host" not in body.text
