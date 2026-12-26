import httpx
from causalmind.connectors.jaeger import dependencies


def test_edges_point_from_callee_to_caller():
    body = {"data": [{"parent": "api", "child": "db", "callCount": 3}]}
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=body)), base_url="http://t")
    assert dependencies(client, 1) == [{"from": "db", "to": "api"}]
