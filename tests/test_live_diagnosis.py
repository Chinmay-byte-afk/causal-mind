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
