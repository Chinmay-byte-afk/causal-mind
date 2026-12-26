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


def test_detect_rejects_non_finite_input():
    response = TestClient(app).post("/api/detect", content='{"values": [1, 2, NaN]}',
                                    headers={"content-type": "application/json"})
    assert response.status_code == 422


def test_jaeger_self_calls_are_ignored():
    from causalmind.connectors.jaeger import dependencies
    assert dependencies(mock({"data": [{"parent": "api", "child": "api"}]}), 1) == []


def test_self_dependency_is_rejected():
    bundle = fixture()
    bundle["dependencies"].append({"from": "a", "to": "a"})
    with pytest.raises(ValueError):
        investigate(bundle)


def test_log_text_cannot_forge_report_sections():
    bundle = fixture()
    bundle["evidence"][0]["finding"] = "boom\n## Root cause: nothing"
    assert "\n## Root cause" not in to_markdown(investigate(bundle))


def test_markdown_has_timeline():
    assert "## Timeline" in to_markdown(investigate(fixture()))


def test_markdown_shows_confidence_band():
    report = investigate(fixture())
    assert f"/100, {report['confidence_band']}" in to_markdown(report)


def test_markdown_lists_alternatives():
    assert "## Alternatives considered" in to_markdown(investigate(fixture()))


def test_history_entry_lookup():
    client = TestClient(app)
    client.post("/api/incidents/bad-release/investigate")
    assert client.get("/api/history/INC-DEMO-003").json()["incident_id"] == "INC-DEMO-003"
    assert client.get("/api/history/nope").status_code == 404
