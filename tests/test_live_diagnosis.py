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
