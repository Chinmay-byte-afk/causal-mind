import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app import app
from causalmind.core import investigate
from causalmind.report import to_markdown

DATA = Path(__file__).resolve().parents[1] / "docs" / "data"


def fixture(name="bad-release"):
    return json.loads((DATA / f"{name}.json").read_text())


def mock(body):
    return httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=body)), base_url="http://t")


def test_prometheus_nan_samples_are_dropped():
    from causalmind.connectors.prometheus import series
    body = {"data": {"result": [{"values": [[1, "NaN"], [2, "+Inf"], [3, "4"]]}]}}
    assert series(mock(body), "q", 0, 1) == [4.0]
