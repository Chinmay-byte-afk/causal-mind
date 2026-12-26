from causalmind.history import IncidentHistory


def make_report(incident_id, component="checkout-api"):
    return {"incident_id": incident_id, "signal": {"component": component},
            "status": "probable", "root_cause": {"component": "pricing-service"},
            "confidence_score": 80}


def test_record_and_filter_by_component(tmp_path):
    store = IncidentHistory(tmp_path / "history.sqlite3")
    assert store.all() == []
    store.record(make_report("INC-1"))
    store.record(make_report("INC-2", "payment-api"))
    assert [e["incident_id"] for e in store.for_component("payment-api")] == ["INC-2"]


def test_rerun_does_not_duplicate(tmp_path):
    store = IncidentHistory(tmp_path / "history.sqlite3")
    store.record(make_report("INC-1"))
    store.record({**make_report("INC-1", "pricing-api"), "confidence_score": 92})
    assert len(store.all()) == 1
    assert store.all()[0]["component"] == "pricing-api"
    assert store.all()[0]["confidence_score"] == 92

def test_history_survives_store_recreation(tmp_path):
    path = tmp_path / "history.sqlite3"
    IncidentHistory(path).record(make_report("INC-1"))
    assert IncidentHistory(path).all()[0]["incident_id"] == "INC-1"
