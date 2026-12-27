"""A backend that answers with the wrong shape must not crash the API."""
import httpx
import pytest
from fastapi.testclient import TestClient

from app import app
from causalmind import live

PATHS = ["/api/live/dependencies", "/api/live/detect/error_rate", "/api/live/logs/errors"]
PAYLOADS = [{"data": None}, [], {"data": {"result": None}}, "not an object"]


def answer_with(monkeypatch, payload):
    def client_for(variable):
        transport = httpx.MockTransport(lambda request: httpx.Response(200, json=payload))
        return httpx.Client(base_url="http://telemetry", transport=transport)
    monkeypatch.setattr(live, "client_for", client_for)


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("payload", PAYLOADS)
def test_wrong_shape_is_a_502(monkeypatch, path, payload):
    answer_with(monkeypatch, payload)
    response = TestClient(app, raise_server_exceptions=False).get(path)
    assert response.status_code == 502
    assert response.json()["detail"].startswith("telemetry backend error")
