import httpx
from fastapi.testclient import TestClient

from app import app
from causalmind import live


def mock(handler):
    return httpx.Client(transport=httpx.MockTransport(handler), base_url="http://t")


def test_prometheus_points_keep_timestamps():
    from causalmind.connectors.prometheus import points
    body = {"data": {"result": [{"values": [[5, "1"]]}]}}
    assert points(mock(lambda r: httpx.Response(200, json=body)), "q", 0, 9) == [(5.0, 1.0)]


def test_loki_entries_are_oldest_first():
    from causalmind.connectors.loki import log_entries
    body = {"data": {"result": [{"values": [["9", "b"], ["3", "a"]]}]}}
    client = mock(lambda r: httpx.Response(200, json=body))
    assert log_entries(client, "q", 0, 10) == [(3, "a"), (9, "b")]


def test_upstream_follows_the_chain_and_survives_cycles():
    from causalmind.evidence_builder import upstream
    edges = [{"from": "db", "to": "pay"}, {"from": "pay", "to": "web"},
             {"from": "web", "to": "db"}, {"from": "mail", "to": "other"}]
    assert upstream(edges, "web") == ["web", "pay", "db"]


def test_metric_onset_is_where_the_rise_began():
    from causalmind.evidence_builder import metric_evidence
    values = [1, 2, 1, 2, 1, 2, 40, 45, 50]
    item = metric_evidence("db", [(i * 30, v) for i, v in enumerate(values)])
    assert item["stance"] == "supports" and item["observed_at"].startswith("1970-01-01T00:03:00")


def backend(rising):
    def handle(request):
        path, params = request.url.path, str(request.url.params)
        if path == "/api/dependencies":
            return httpx.Response(200, json={"data": [{"parent": "web", "child": "db"}]})
        if path == "/api/traces":
            return httpx.Response(200, json={"data": []})
        if "loki" in path:
            found = [["1000000000", "connection timeout"]] if "db" in params and rising else []
            return httpx.Response(200, json={"data": {"result": [{"values": found}]}})
        values = [1, 2, 1, 2, 1, 2, 40, 45] if rising else [1, 2, 1, 2, 1, 2, 1, 2]
        return httpx.Response(200, json={"data": {"result": [
            {"values": [[i * 30, str(v)] for i, v in enumerate(values)]}]}})
    return lambda _: mock(handle)


def test_live_diagnosis_names_the_upstream_service(monkeypatch):
    monkeypatch.setattr(live, "client_for", backend(True))
    report = TestClient(app).post("/api/live/investigate/web").json()
    assert report["root_cause"]["component"] == "db" and report["causal_chain"] == ["db", "web"]


def test_steady_service_is_not_diagnosed(monkeypatch):
    monkeypatch.setattr(live, "client_for", backend(False))
    assert TestClient(app).post("/api/live/investigate/web").json()["status"] == "no_incident"


def test_query_injection_in_service_name_is_refused():
    assert TestClient(app).post('/api/live/investigate/a"}or').status_code == 422
