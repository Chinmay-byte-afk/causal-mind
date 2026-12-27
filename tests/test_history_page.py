from fastapi.testclient import TestClient

from app import app


def page():
    return TestClient(app).get("/history").text


def test_page_offers_every_result_filter():
    for value in ('value=""', 'value="probable"', 'value="insufficient_evidence"'):
        assert value in page()


def test_page_links_to_both_downloads():
    assert 'href="/api/history.csv"' in page()
    assert 'href="/api/summary.md"' in page()


def test_page_never_builds_html_from_stored_text():
    assert "innerHTML" not in page()
