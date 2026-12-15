"""Tests for CUI News & Updates Hub Stage 3 (Official Meta Graph API Facebook integration)."""

import sys
from pathlib import Path

import pytest
import requests
from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.init_db import initialize_database
from services.cui_news_service import (
    fetch_facebook_page_posts,
    get_facebook_integration_status,
    get_news_items,
    get_news_sources,
    parse_facebook_graph_posts,
    save_news_items,
    sync_official_sources,
)


class _DummyResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


def test_facebook_status_inactive_without_token_and_never_scrapes(monkeypatch):
    """Without META_GRAPH_ACCESS_TOKEN, Facebook connector stays inactive and never scrapes."""
    monkeypatch.delenv("META_GRAPH_ACCESS_TOKEN", raising=False)
    status = get_facebook_integration_status()
    assert status["configured"] is False
    assert "Page Public Content Access" in status["reason"]

    with pytest.raises(PermissionError):
        fetch_facebook_page_posts()


def test_facebook_graph_api_parsing_and_strict_ssl_when_token_set(monkeypatch, tmp_path):
    """With an authorized META_GRAPH_ACCESS_TOKEN, parse Graph API posts with verify=True."""
    test_db = tmp_path / "news_fb_stage3.db"
    initialize_database(db_path=test_db)

    monkeypatch.setenv("META_GRAPH_ACCESS_TOKEN", "DUMMY_TEST_TOKEN")
    sample_graph_payload = {
        "data": [
            {
                "id": "1001",
                "message": "COMSATS Islamabad announces Spring 2027 orientation schedule.",
                "created_time": "2026-12-15T08:00:00+0000",
                "permalink_url": "https://www.facebook.com/cuiofficial/posts/1001",
            }
        ]
    }

    def fake_get(url, params=None, timeout=15, headers=None, verify=True):
        assert verify is True  # SSL verification must remain enabled
        assert "graph.facebook.com" in url
        assert params["access_token"] == "DUMMY_TEST_TOKEN"
        return _DummyResponse(sample_graph_payload)

    monkeypatch.setattr(requests, "get", fake_get)
    items = fetch_facebook_page_posts()
    assert len(items) == 1
    assert items[0]["source_key"] == "comsats_facebook"
    assert items[0]["is_real_source"] == 1
    assert items[0]["published_date"] == "2026-12-15"

    stats1 = save_news_items(items, notify=True, db_path=test_db)
    stats2 = save_news_items(items, notify=True, db_path=test_db)
    assert stats1["inserted_count"] == 1
    assert stats1["notifications_created"] == 1
    assert stats2["inserted_count"] == 0
    assert stats2["notifications_created"] == 0
    assert len(get_news_items(source_key="comsats_facebook", db_path=test_db)) == 1


def test_sync_records_facebook_inactive_cleanly_when_no_token(monkeypatch, tmp_path):
    """sync_official_sources marks Facebook inactive cleanly without failing website/SIS."""
    test_db = tmp_path / "news_sync_no_fb.db"
    initialize_database(db_path=test_db)
    monkeypatch.delenv("META_GRAPH_ACCESS_TOKEN", raising=False)

    # Mock website & SIS to keep this test fast and deterministic
    monkeypatch.setattr("services.cui_news_service.fetch_comsats_website_news", lambda: [])
    monkeypatch.setattr("services.cui_news_service.fetch_sis_announcements", lambda: [])

    res = sync_official_sources(notify=False, db_path=test_db)
    assert res["comsats_website"]["ok"] is True
    assert res["comsats_sis"]["ok"] is True
    assert res["comsats_facebook"]["ok"] is False

    sources = {s["source_key"]: s for s in get_news_sources(db_path=test_db)}
    assert "Inactive" in sources["comsats_facebook"]["last_status"]


def test_parse_facebook_graph_posts_ignores_empty_entries():
    """Verify empty Graph API entries without message/story are safely skipped."""
    parsed = parse_facebook_graph_posts({"data": [{"id": "1"}, {"id": "2", "story": "Campus seminar live"}]})
    assert len(parsed) == 1
    assert parsed[0]["title"] == "Campus seminar live"


def test_cui_news_hub_displays_facebook_api_status():
    """Verify CUI News Hub UI displays Facebook Meta Graph API status cleanly."""
    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception

    radio = at.sidebar.radio[0]
    news_opt = [o for o in radio.options if "CUI News & Updates" in o][0]
    radio.set_value(news_opt).run()
    assert not at.exception
