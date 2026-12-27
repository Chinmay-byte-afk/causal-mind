"""Edge cases for the telemetry connectors and the live API guards."""
import httpx
import pytest
from fastapi.testclient import TestClient

from app import app
from causalmind.connectors.jaeger import dependencies
from causalmind.connectors.loki import log_entries
from causalmind.connectors.prometheus import points


def client_returning(payload, status=200, seen=None):
    def handler(request):
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, json=payload)
    return httpx.Client(base_url="http://telemetry", transport=httpx.MockTransport(handler))


def test_prometheus_drops_non_finite_values():
    values = [[1, "NaN"], [2, "+Inf"], [3, "4"]]
    client = client_returning({"data": {"result": [{"values": values}]}})
    assert points(client, "q", 0, 10) == [(3.0, 4.0)]


def test_prometheus_empty_result_gives_no_points():
    client = client_returning({"data": {"result": []}})
    assert points(client, "q", 0, 10) == []


def test_prometheus_rejects_more_than_one_series():
    client = client_returning({"data": {"result": [{"values": []}, {"values": []}]}})
    with pytest.raises(ValueError):
        points(client, "q", 0, 10)


def test_loki_sorts_masks_and_caps_the_limit():
    seen = []
    values = [["20", "second"], ["10", "password=hunter2 failed"]]
    client = client_returning({"data": {"result": [{"values": values}]}}, seen=seen)
    entries = log_entries(client, "q", 0, 30, limit=9999)
    assert [at for at, _ in entries] == [10, 20]
    assert "hunter2" not in entries[0][1]
    assert seen[0].url.params["limit"] == "500"


def test_jaeger_ignores_self_calls():
    rows = [{"parent": "web", "child": "web"}, {"parent": "web", "child": "db"}]
    client = client_returning({"data": rows})
    assert dependencies(client, 1000) == [{"from": "db", "to": "web"}]


@pytest.mark.parametrize("call", [
    lambda c: points(c, "q", 0, 10),
    lambda c: log_entries(c, "q", 0, 10),
    lambda c: dependencies(c, 1000),
])
def test_backend_errors_are_raised(call):
    with pytest.raises(httpx.HTTPStatusError):
        call(client_returning({}, status=500))


def test_live_api_refuses_bad_requests(monkeypatch):
    for name in ("PROMETHEUS_URL", "LOKI_URL", "JAEGER_URL"):
        monkeypatch.delenv(name, raising=False)
    api = TestClient(app)
    assert api.get("/api/live/dependencies").status_code == 503
    assert api.get("/api/live/detect/unknown").status_code == 404
    assert api.post('/api/live/investigate/a"b').status_code == 422
