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
