from causalmind.history import IncidentHistory


def make_report(incident_id, component="checkout-api"):
    return {"incident_id": incident_id, "signal": {"component": component},
            "status": "probable", "root_cause": {"component": "pricing-service"},
            "confidence_score": 80}


def test_record_and_filter_by_component(tmp_path):
    store = IncidentHistory(tmp_path / "history.json")
    assert store.all() == []
    store.record(make_report("INC-1"))
    store.record(make_report("INC-2", "payment-api"))
    assert [e["incident_id"] for e in store.for_component("payment-api")] == ["INC-2"]


def test_rerun_does_not_duplicate(tmp_path):
    store = IncidentHistory(tmp_path / "history.json")
    store.record(make_report("INC-1"))
    store.record(make_report("INC-1"))
    assert len(store.all()) == 1
