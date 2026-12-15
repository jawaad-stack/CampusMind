"""Tests for CUI News & Updates Hub Stage 1 (Website & Public SIS collectors + SQLite tables)."""

import sys
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db import get_table_counts
from database.init_db import initialize_database
from services.cui_news_service import (
    fetch_comsats_website_news,
    fetch_sis_announcements,
    get_news_items,
    get_news_sources,
    parse_comsats_homepage_html,
    parse_comsats_news_page_html,
    parse_sis_html,
    save_news_items,
    sync_official_sources,
)
from services.notification_service import get_notifications


SAMPLE_COMSATS_HOME_HTML = """
<article class="news-item-modern">
  <div class="news-date-modern"><strong>11</strong><span>Dec</span></div>
  <div class="news-item-content">
    <span>Positions Available</span>
    <h5>Faculty and Non-Faculty Positions Advertisement</h5>
    <a href="NEFiles/positions.jpeg">Read More</a>
  </div>
</article>
"""

SAMPLE_COMSATS_NEWS_HTML = """
<div class="news-panel">
  <a href="https://ww2.comsats.edu.pk/detail.aspx?id=1" class="news-item">
    <div class="news-content">
      <div class="news-date">07 August 2026</div>
      <h4>ICGSTM 2026 Best Presenter Award</h4>
      <p>Award at ICGSTM 2026</p>
    </div>
  </a>
</div>
<div class="events-panel">
  <a href="https://ww2.comsats.edu.pk/event.aspx?id=2" class="event-items">
    <div class="event-dates"><strong>06</strong><span>Oct</span></div>
    <div class="event-contents">
      <span>Scholarship</span>
      <h4>Chevening Scholarship</h4>
      <p>Chevening Scholarship 2027-28</p>
    </div>
  </a>
</div>
"""

SAMPLE_SIS_HTML = """
<div id="noticeBoard">
  <article class="nb-note">
    <div class="nb-note-top"><span class="nb-cat">Fees &amp; exams</span></div>
    <h4 class="nb-title">Final Term Date Sheet Fall 2026</h4>
    <div class="nb-text">
      Download schedule: <a href="../../PortalSubmissions/FA26_DateSheet.pdf">Click here</a>
    </div>
  </article>
</div>
<section class="events">
  <ul class="event-list">
    <li class="event">
      <div class="event-date"><span class="event-day">27</span><span class="event-month">Sep</span></div>
      <div class="event-body">
        <h3><a href="http://ww3.comsats.edu.pk/oric-pd/NewsEventDetail.aspx?id=144648">Workshop on Scientific Manuscript Writing</a></h3>
        <p>27 to 28 September</p>
      </div>
    </li>
  </ul>
</section>
"""


def test_parsers_extract_structured_announcements():
    """Verify COMSATS website and public SIS HTML parsers extract clean structured items."""
    home_items = parse_comsats_homepage_html(SAMPLE_COMSATS_HOME_HTML)
    assert len(home_items) == 1
    assert home_items[0]["title"] == "Faculty and Non-Faculty Positions Advertisement"
    assert home_items[0]["url"] == "https://comsats.edu.pk/NEFiles/positions.jpeg"
    assert home_items[0]["is_real_source"] == 1

    news_items = parse_comsats_news_page_html(SAMPLE_COMSATS_NEWS_HTML)
    assert len(news_items) == 2
    assert news_items[1]["category"] == "Scholarships"

    sis_items = parse_sis_html(SAMPLE_SIS_HTML)
    assert len(sis_items) == 2
    assert sis_items[0]["category"] == "Examinations"
    assert sis_items[0]["published_date"] == ""
    assert sis_items[0]["url"] == "https://sis.comsats.edu.pk/PortalSubmissions/FA26_DateSheet.pdf"
    assert sis_items[1]["published_date"] == "27 Sep"


def test_news_tables_are_additive_and_deduplicate_notifications(tmp_path):
    """Verify existing seed tables are unchanged and duplicate items/notifications are prevented."""
    test_db = tmp_path / "news_stage1.db"
    initialize_database(db_path=test_db)

    # Existing seed counts must remain completely intact
    counts = get_table_counts(db_path=test_db)
    assert counts["courses"] == 5
    assert counts["notifications"] == 5
    assert counts["app_settings"] == 4

    items = parse_comsats_news_page_html(SAMPLE_COMSATS_NEWS_HTML) + parse_sis_html(SAMPLE_SIS_HTML)
    first_save = save_news_items(items, notify=True, db_path=test_db)
    assert first_save["inserted_count"] == 4
    assert first_save["skipped_duplicates"] == 0
    assert first_save["notifications_created"] == 4

    # Saving the exact same items a second time must insert 0 rows and 0 notifications
    second_save = save_news_items(items, notify=True, db_path=test_db)
    assert second_save["inserted_count"] == 0
    assert second_save["skipped_duplicates"] == 4
    assert second_save["notifications_created"] == 0

    stored = get_news_items(db_path=test_db)
    assert len(stored) == 4
    assert len(get_notifications(db_path=test_db)) == 9  # 5 starter + 4 new


def test_sync_handles_network_or_ssl_errors_gracefully(monkeypatch, tmp_path):
    """Verify collector errors are recorded cleanly in cui_news_sources without crashing."""
    test_db = tmp_path / "news_error.db"
    initialize_database(db_path=test_db)

    def fake_get(*args, **kwargs):
        assert kwargs.get("verify") is True  # SSL verification must never be disabled
        raise requests.exceptions.SSLError("Strict SSL verification failed")

    monkeypatch.setattr(requests, "get", fake_get)
    results = sync_official_sources(notify=False, db_path=test_db)

    assert results["comsats_website"]["ok"] is False
    assert results["comsats_sis"]["ok"] is False

    sources = {s["source_key"]: s for s in get_news_sources(db_path=test_db)}
    assert sources["comsats_website"]["last_status"] == "Error"
    assert "SSLError" in sources["comsats_website"]["last_error"]


def test_live_comsats_website_and_sis_collectors_return_real_items(tmp_path):
    """Verify real HTTPS collection from comsats.edu.pk and sis.comsats.edu.pk with strict SSL."""
    test_db = tmp_path / "news_live.db"
    initialize_database(db_path=test_db)

    web_items = fetch_comsats_website_news()
    sis_items = fetch_sis_announcements()

    assert len(web_items) >= 3
    assert len(sis_items) >= 3
    assert all(item["is_real_source"] == 1 for item in web_items + sis_items)

    res = save_news_items(web_items + sis_items, notify=False, db_path=test_db)
    assert res["inserted_count"] == len(web_items) + len(sis_items)
