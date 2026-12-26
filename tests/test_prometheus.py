import httpx
from causalmind.connectors.prometheus import series


def test_reads_values():
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"data": {"result": [{"values": [[1, "2.5"]]}]}})), base_url="http://t")
    assert series(client, "up", 0, 1) == [2.5]
