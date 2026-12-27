import httpx
from fastapi.testclient import TestClient

from app import app
from causalmind import live
from causalmind.connectors.jaeger import failure_origins
from demo_controller.simulator import app as simulator


def span(span_id, process, parent=None, error=True):
    return {"spanID": span_id, "processID": process, "startTime": 2_000_000,
            "references": [{"refType": "CHILD_OF", "spanID": parent}] if parent else [],
            "tags": [{"key": "error", "value": error}]}


def test_only_the_deepest_failed_span_is_an_origin():
    body = {"data": [{"spans": [span("a", "p1"), span("b", "p2", parent="a")],
                      "processes": {"p1": {"serviceName": "web"}, "p2": {"serviceName": "db"}}}]}
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=body)),
                          base_url="http://t")
    assert failure_origins(client, "web", 0, 9) == [(2_000_000, "db")]


def test_trace_evidence_counts_only_its_own_component():
    from causalmind.evidence_builder import trace_evidence
    item = trace_evidence("db", [(1_000_000, "db"), (2_000_000, "web")])
    assert item["finding"].startswith("1 failed") and trace_evidence("mail", []) is None


def test_simulator_traces_point_at_the_database(monkeypatch):
    monkeypatch.setenv("FAULT", "database")
    assert failure_origins(TestClient(simulator), "web", 0, 1)[0][1] == "database"


def test_live_diagnosis_cites_trace_evidence(monkeypatch):
    monkeypatch.setenv("FAULT", "database")
    monkeypatch.setattr(live, "client_for", lambda _: TestClient(simulator))
    report = TestClient(app).post("/api/live/investigate/web").json()
    assert report["root_cause"]["component"] == "database"
    assert "trace-database" in report["root_cause"]["evidence_ids"]
