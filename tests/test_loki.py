import httpx
from causalmind.connectors.loki import log_lines


def test_lines_are_masked():
    body = {"data": {"result": [{"values": [["1", "password=hunter2 timeout"]]}]}}
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=body)), base_url="http://t")
    assert log_lines(client, "{app=\"x\"}", 0, 1) == ["password=[REDACTED] timeout"]
