import pytest
import json
from pathlib import Path
from causalmind.core import Evidence, ReadOnlyGateway, Hypothesis, diagnose, investigate, robust_z_score, validate_citations, mask_text

def test_write_refused():
    class P:
        def read(self, operation, params): return []
    gateway = ReadOnlyGateway({"demo": P()})
    with pytest.raises(PermissionError): gateway.query("demo", "delete", {})
    assert gateway.audit == []

def test_masking_and_hash():
    e = Evidence.create("logs", "q", "5m", "now", "token=secret me@example.com")
    assert "secret" not in e.content and "me@example.com" not in e.content and len(e.digest) == 64

def test_citations_and_weak_evidence():
    with pytest.raises(ValueError): validate_citations([Hypothesis("h", "x", "y", ["missing"])], [])
    assert diagnose({"component": "payment"}, [])["status"] == "undetermined"

def test_robust_outlier():
    assert robust_z_score([1, 1, 1, 1, 1, 50]) == 10.0

ROOT = Path(__file__).resolve().parents[1]

def load_fixture(name):
    return json.loads((ROOT / "docs" / "data" / f"{name}.json").read_text())

def test_database_exhaustion_scenario_has_cited_upstream_candidate():
    report = investigate(load_fixture("db-connection-exhaustion"))
    assert report["status"] == "probable"
    assert report["root_cause"]["component"] == "orders-db"
    assert report["causal_chain"] == ["orders-db", "payment-api"]
    assert {"metric", "log", "trace", "dependency", "change"} <= {e["type"] for e in report["evidence"]}
    known = {e["id"] for e in report["evidence"]}
    assert set(report["root_cause"]["evidence_ids"]) <= known
    assert report["confidence_is_probability"] is False
    assert report["verification_status"] == "not_verified"

def test_sparse_scenario_refuses_root_cause():
    report = investigate(load_fixture("insufficient-evidence"))
    assert report["status"] == "insufficient_evidence"
    assert report["root_cause"] is None
    assert report["confidence_score"] == 0

def test_invalid_time_and_stance_are_rejected():
    bundle = load_fixture("insufficient-evidence")
    bundle["evidence"][0]["stance"] = "certain"
    with pytest.raises(ValueError): investigate(bundle)

def test_fixture_api_routes_are_not_mutating_infrastructure():
    for name in ("db-connection-exhaustion", "insufficient-evidence"):
        result = investigate(load_fixture(name))
        assert result["audit"]["infrastructure_mutations"] == 0
        assert result["audit"]["external_calls"] == 0
        assert all(worker["status"] in {"completed", "unavailable"} for worker in result["workers"])

def test_http_api_serves_fixtures_and_reports_unconfigured_integrations():
    from fastapi.testclient import TestClient
    from app import app
    client = TestClient(app)
    assert client.get("/api/health").json()["providers_connected"] == 0
    response = client.post("/api/incidents/db-connection-exhaustion/investigate")
    assert response.status_code == 200
    assert response.json()["root_cause"]["component"] == "orders-db"
    integrations = client.get("/api/integrations").json()["items"]
    assert all(item["status"] == "not_configured" for item in integrations)

def test_api_uses_top_level_incident_id_when_signal_id_is_missing():
    from fastapi.testclient import TestClient
    from app import app
    client = TestClient(app)
    response = client.post("/api/investigations", json={
        "incident_id": "INC-CUSTOM",
        "signal": {"component": "payment-api", "observed_at": "2026-12-27T10:00:00Z", "summary": "Latency increased"},
        "evidence": [],
        "dependencies": [],
    })
    assert response.status_code == 200
    assert response.json()["incident_id"] == "INC-CUSTOM"

def test_api_rejects_unknown_evidence_types_and_extra_fields():
    from fastapi.testclient import TestClient
    from app import app
    client = TestClient(app)
    payload = {
        "signal": {"component": "payment-api", "observed_at": "2026-12-27T10:00:00Z", "summary": "Latency increased"},
        "evidence": [{"id": "ev-1", "type": "shell", "source": "x", "component": "db",
                      "observed_at": "2026-12-27T09:00:00Z", "finding": "x"}],
        "dependencies": [],
    }
    assert client.post("/api/investigations", json=payload).status_code == 422
    payload["evidence"] = []
    payload["signal"]["unrecognized"] = "value"
    assert client.post("/api/investigations", json=payload).status_code == 422

def test_fixture_investigation_appears_in_history_api():
    from fastapi.testclient import TestClient
    from app import app
    client = TestClient(app)
    result = client.post("/api/incidents/bad-release/investigate")
    assert result.status_code == 200
    history = client.get("/api/history", params={"component": "checkout-api"})
    assert history.status_code == 200
    assert any(item["incident_id"] == "INC-DEMO-003" for item in history.json()["items"])

def test_api_uses_matching_prior_diagnosis_in_history_score():
    from fastapi.testclient import TestClient
    from app import app, history
    history.record({"incident_id": "INC-OLDER-HISTORY-TEST", "signal": {"component": "payment-api"},
                    "status": "probable", "root_cause": {"component": "orders-db"}, "confidence_score": 82})
    report = TestClient(app).post("/api/incidents/db-connection-exhaustion/investigate").json()
    assert report["score_breakdown"]["history"] >= 50
    assert "INC-OLDER-HISTORY-TEST" in report["historical_matches"]

def test_bad_release_scenario_points_to_pricing_service():
    report = investigate(load_fixture("bad-release"))
    assert report["status"] == "probable"
    assert report["root_cause"]["component"] == "pricing-service"
    assert report["causal_chain"] == ["pricing-service", "checkout-api"]
    assert "ev-change-01" in report["root_cause"]["evidence_ids"]

def test_direct_score_uses_only_direct_supporting_evidence():
    report = investigate({
        "signal": {"component": "api", "observed_at": "2026-12-27T10:00:00Z"},
        "evidence": [{"id": "ev-1", "type": "metric", "source": "fixture", "component": "database",
                      "observed_at": "2026-12-27T09:59:00Z", "finding": "Pool pressure", "stance": "supports",
                      "severity": 90, "direct": False}],
        "dependencies": [{"from": "database", "to": "api"}],
    })
    assert report["ranked_hypotheses"][0]["breakdown"]["direct"] == 0

def test_investigation_report_masks_secret_and_email_text():
    report = investigate({
        "signal": {"component": "api", "observed_at": "2026-12-27T10:00:00Z",
                   "summary": "Incident owner user@example.com; token=abc123"},
        "evidence": [{"id": "ev-1", "type": "log", "source": "fixture", "component": "api",
                      "observed_at": "2026-12-27T10:00:00Z", "finding": "password=hunter2 user@example.com"}],
        "dependencies": [],
    })
    assert "user@example.com" not in report["signal"]["summary"]
    assert "abc123" not in report["signal"]["summary"]
    assert "hunter2" not in report["evidence"][0]["finding"]
    assert "user@example.com" not in report["evidence"][0]["finding"]
    assert len(report["evidence"][0]["digest"]) == 64

def test_critic_rejection_does_not_hide_another_eligible_candidate():
    report = investigate({
        "signal": {"component": "api", "observed_at": "2026-12-27T10:00:00Z"},
        "evidence": [
            {"id": "a1", "type": "metric", "source": "metrics-a", "component": "bad-db",
             "observed_at": "2026-12-27T09:50:00Z", "finding": "High saturation", "stance": "supports", "severity": 100, "direct": True},
            {"id": "a2", "type": "log", "source": "logs-a", "component": "bad-db",
             "observed_at": "2026-12-27T09:52:00Z", "finding": "Timeouts", "stance": "supports", "severity": 100, "direct": True},
            {"id": "a3", "type": "trace", "source": "traces-a", "component": "bad-db",
             "observed_at": "2026-12-27T09:55:00Z", "finding": "No database delay in affected traces", "stance": "contradicts", "severity": 90, "direct": True},
            {"id": "b1", "type": "change", "source": "deployments-b", "component": "release-service",
             "observed_at": "2026-12-27T09:58:00Z", "finding": "Recent release", "stance": "supports", "severity": 80, "direct": False},
        ],
        "dependencies": [{"from": "bad-db", "to": "api"}, {"from": "release-service", "to": "api"}],
    })
    assert report["ranked_hypotheses"][0]["component"] == "bad-db"
    assert report["root_cause"]["component"] == "release-service"
    assert report["status"] == "probable"

def test_history_only_adds_support_for_a_prior_matching_incident():
    bundle = load_fixture("db-connection-exhaustion")
    history = [{"incident_id": "INC-OLDER", "component": "payment-api", "root_cause": "orders-db", "status": "probable"}]
    report = investigate(bundle, historical_records=history)
    candidate = next(item for item in report["ranked_hypotheses"] if item["component"] == "orders-db")
    assert candidate["breakdown"]["history"] == 50
    assert report["historical_matches"] == ["INC-OLDER"]

def test_current_incident_is_excluded_from_its_own_history_score():
    bundle = load_fixture("db-connection-exhaustion")
    history = [{"incident_id": "INC-DEMO-001", "component": "payment-api", "root_cause": "orders-db", "status": "probable"}]
    report = investigate(bundle, historical_records=history)
    candidate = next(item for item in report["ranked_hypotheses"] if item["component"] == "orders-db")
    assert candidate["breakdown"]["history"] == 0

def test_temporal_score_uses_supporting_evidence_time():
    report = investigate({
        "signal": {"component": "api", "observed_at": "2026-12-27T10:00:00Z"},
        "evidence": [{"id": "ev-1", "type": "metric", "source": "fixture", "component": "db",
                      "observed_at": "2026-12-27T09:00:00Z", "finding": "Neutral baseline", "stance": "neutral"},
                     {"id": "ev-2", "type": "log", "source": "fixture", "component": "db",
                      "observed_at": "2026-12-27T10:01:00Z", "finding": "Late timeout", "stance": "supports", "direct": True}],
        "dependencies": [{"from": "db", "to": "api"}],
    })
    assert report["ranked_hypotheses"][0]["breakdown"]["temporal"] == 0

def test_robust_z_score_averages_middle_deviations_for_even_baseline():
    # baseline 1,2,4,8: median 3, deviations 1,1,2,5, MAD 1.5
    assert robust_z_score([1, 2, 4, 8, 6]) == pytest.approx(0.6745 * 3 / 1.5)

@pytest.mark.parametrize("raw, secret", [
    ('{"password": "hunter2"}', "hunter2"),
    ("key AKIAABCDEFGHIJKLMNOP used", "AKIAABCDEFGHIJKLMNOP"),
    ("jwt eyJhbGci.eyJzdWIi.c2lnbmF0dXJl", "eyJzdWIi"),
    ("postgres://app:s3cr3t@db.internal/orders", "s3cr3t"),
])
def test_masking_covers_common_credential_shapes(raw, secret):
    assert secret not in mask_text(raw)

def test_report_masks_credentials_in_evidence_source():
    bundle = load_fixture("insufficient-evidence")
    bundle["evidence"][0]["source"] = "https://reader:hunter2@logs.internal"
    assert "hunter2" not in json.dumps(investigate(bundle))

def test_detect_endpoint_reports_sustained_incident():
    from fastapi.testclient import TestClient
    from app import app
    response = TestClient(app).post("/api/detect", json={"values": [10, 11, 10, 12, 11, 10, 60, 65]})
    assert response.json()["status"] == "incident"

def test_report_timeline_is_in_time_order():
    report = investigate(load_fixture("bad-release"))
    times = [row["at"] for row in report["timeline"]]
    assert times == sorted(times) and len(times) == len(report["evidence"])

@pytest.mark.parametrize("score, band", [(85, "strong"), (84, "probable"), (64, "weak"), (39, "insufficient")])
def test_confidence_band_boundaries(score, band):
    from causalmind.core import confidence_band
    assert confidence_band(score) == band

def test_markdown_report_cites_evidence():
    from fastapi.testclient import TestClient
    from app import app
    text = TestClient(app).get("/api/incidents/bad-release/report.md").text
    assert "pricing-service" in text and "`ev-change-01`" in text

def test_refused_operations_are_recorded():
    gateway = ReadOnlyGateway({})
    with pytest.raises(PermissionError): gateway.query("demo", "delete", {})
    assert gateway.denied == [{"source": "demo", "operation": "delete"}]

def test_markdown_report_has_contradiction_section():
    from causalmind.report import to_markdown
    assert "## Contradicting evidence" in to_markdown(investigate(load_fixture("insufficient-evidence")))

def test_history_limit_is_validated():
    from fastapi.testclient import TestClient
    from app import app
    assert TestClient(app).get("/api/history", params={"limit": 0}).status_code == 422
