"""Tests for CUI News Hub Refinement (Increment 1: Baseline Sync, Classification, Bookmarks, Read)."""

import sys
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from streamlit.testing.v1 import AppTest

from database.init_db import initialize_database
import services.cui_news_service as news_svc
from services.notification_service import get_notifications


def test_initial_baseline_creates_zero_historical_notifications_and_notifies_only_new_items(monkeypatch, tmp_path):
    """Historical items like SAICON 2018 must not spam notifications on initial baseline sync."""
    test_db = tmp_path / "baseline_sync.db"
    initialize_database(db_path=test_db)
    monkeypatch.delenv("META_GRAPH_ACCESS_TOKEN", raising=False)

    historical_web = [
        {
            "source_key": "comsats_website",
            "source_name": "COMSATS Official Website",
            "title": "Old University Event 2018",
            "category": "Events",
            "department": "General / University-Wide",
            "published_date": "26 Nov 2018",
            "summary": "Historical event.",
            "url": "https://comsats.edu.pk/old-2018",
            "is_real_source": 1,
        }
    ]
    historical_sis = [
        {
            "source_key": "comsats_sis",
            "source_name": "COMSATS Islamabad SIS (Public)",
            "title": "SAICON 2018",
            "category": "Events",
            "department": "Computer Science",
            "published_date": "26 Nov",
            "summary": "SAICON 2018 historical conference.",
            "url": "http://ww2.comsats.edu.pk/saicon2018/",
            "is_real_source": 1,
        }
    ]

    monkeypatch.setattr(news_svc, "fetch_comsats_website_news", lambda: list(historical_web))
    monkeypatch.setattr(news_svc, "fetch_sis_announcements", lambda: list(historical_sis))

    # 1. First sync establishes baseline with ZERO notifications
    first_res = news_svc.sync_official_sources(notify=True, db_path=test_db)
    assert first_res["comsats_website"]["baseline_run"] is True
    assert first_res["comsats_sis"]["baseline_run"] is True
    assert first_res["comsats_website"]["notifications_created"] == 0
    assert first_res["comsats_sis"]["notifications_created"] == 0
    assert len(get_notifications(db_path=test_db)) == 5  # Only starter 5 notifications

    items_after_baseline = news_svc.get_news_items(db_path=test_db)
    assert len(items_after_baseline) == 2
    assert all(item["is_new"] == 0 for item in items_after_baseline)

    # 2. Second sync discovers one genuinely new announcement -> creates exactly 1 notification
    new_sis = list(historical_sis) + [
        {
            "source_key": "comsats_sis",
            "source_name": "COMSATS Islamabad SIS (Public)",
            "title": "Fall 2026 Computer Science Final Exam Date Sheet",
            "category": "Examinations",
            "department": "Computer Science",
            "published_date": "",
            "summary": "Date sheet uploaded for CS students.",
            "url": "https://sis.comsats.edu.pk/datesheet.pdf",
            "is_real_source": 1,
        }
    ]
    monkeypatch.setattr(news_svc, "fetch_sis_announcements", lambda: new_sis)

    second_res = news_svc.sync_official_sources(notify=True, db_path=test_db)
    assert second_res["comsats_sis"]["baseline_run"] is False
    assert second_res["comsats_sis"]["inserted_count"] == 1
    assert second_res["comsats_sis"]["notifications_created"] == 1
    assert len(get_notifications(db_path=test_db)) == 6

    new_items = news_svc.get_news_items(new_only=True, db_path=test_db)
    assert len(new_items) == 1
    assert new_items[0]["title"] == "Fall 2026 Computer Science Final Exam Date Sheet"
    assert new_items[0]["published_date"] == ""  # Never invented
    assert new_items[0]["discovered_at"]  # Discovery timestamp recorded separately

    # 3. Third sync with no changes creates 0 duplicate notifications
    third_res = news_svc.sync_official_sources(notify=True, db_path=test_db)
    assert third_res["comsats_sis"]["notifications_created"] == 0
    assert len(get_notifications(db_path=test_db)) == 6


def test_failed_source_never_marks_successful_check(monkeypatch, tmp_path):
    """A failed collector must not set last_successful_at or baseline_established."""
    test_db = tmp_path / "failed_src.db"
    initialize_database(db_path=test_db)

    def fail_fetch():
        raise requests.exceptions.ConnectionError("Network unreachable")

    monkeypatch.setattr(news_svc, "fetch_comsats_website_news", fail_fetch)
    monkeypatch.setattr(news_svc, "fetch_sis_announcements", lambda: [])

    res = news_svc.sync_official_sources(notify=True, db_path=test_db)
    assert res["comsats_website"]["ok"] is False

    sources = {s["source_key"]: s for s in news_svc.get_news_sources(db_path=test_db)}
    assert sources["comsats_website"]["baseline_established"] == 0
    assert sources["comsats_website"]["last_successful_at"] is None
    assert sources["comsats_website"]["last_status"] == "Error"


def test_classification_into_all_11_categories_and_departments():
    """Verify standardized classification preserves exact categories and departments."""
    assert news_svc.classify_announcement("Final Term Date Sheet Fall 2026") == "Examinations"
    assert news_svc.classify_announcement("Fall 2026 Academic Calendar") == "Academic notices"
    assert news_svc.classify_announcement("SAICON International Conference") == "Events"
    assert news_svc.classify_announcement("Workshop on Scientific Manuscript Writing") == "Workshops"
    assert news_svc.classify_announcement("PEEF BS Scholarship 2026") == "Scholarships"
    assert news_svc.classify_announcement("MITACS Globalink Research Internships") == "Internships"
    assert news_svc.classify_announcement("Fall 2026 Admissions Merit List") == "Admissions"
    assert news_svc.classify_announcement("Course Registration & Fee Challan Deadline") == "Registration"
    assert news_svc.classify_announcement("Public Holiday Notice on Eid") == "Holidays"
    assert news_svc.classify_announcement("Disclaimer Regarding Unauthorized Trips") == "Administrative notices"
    assert news_svc.classify_announcement("Campus Update from Rector Office") == "General news"

    assert news_svc.detect_department("Computer Science Timetable Fall 2026") == "Computer Science"
    assert news_svc.detect_department("Software Engineering SRS Notice") == "Software Engineering"
    assert news_svc.detect_department("University General Circular") == "General / University-Wide"


def test_bookmarks_read_state_and_filters(tmp_path):
    """Verify bookmarking, mark-as-read, bulk read, and department/date filters."""
    test_db = tmp_path / "filters_bookmarks.db"
    initialize_database(db_path=test_db)

    sample = [
        {
            "source_key": "comsats_sis",
            "source_name": "COMSATS Islamabad SIS (Public)",
            "title": "Computer Science Exam Schedule",
            "category": "Examinations",
            "department": "Computer Science",
            "published_date": "",
            "summary": "Exam schedule for CS.",
            "url": "https://sis.comsats.edu.pk/cs.pdf",
            "is_real_source": 1,
        },
        {
            "source_key": "comsats_website",
            "source_name": "COMSATS Official Website",
            "title": "ORIC Startup Incubation Drive",
            "category": "Events",
            "department": "ORIC",
            "published_date": "10 Dec 2026",
            "summary": "Apply to SSBC.",
            "url": "https://comsats.edu.pk/oric",
            "is_real_source": 1,
        },
    ]
    news_svc.save_news_items(sample, notify=False, mark_as_new=True, db_path=test_db)
    all_items = news_svc.get_news_items(db_path=test_db)
    assert len(all_items) == 2

    cs_item = news_svc.get_news_items(department="Computer Science", db_path=test_db)
    assert len(cs_item) == 1
    item_id = cs_item[0]["id"]

    news_svc.toggle_news_bookmark(item_id, True, db_path=test_db)
    news_svc.mark_news_read(item_id, True, db_path=test_db)

    assert len(news_svc.get_news_items(bookmarked_only=True, db_path=test_db)) == 1
    assert len(news_svc.get_news_items(unread_only=True, db_path=test_db)) == 1
    assert len(news_svc.get_news_items(date_window="Today", db_path=test_db)) == 2

    news_svc.mark_many_news_read([item["id"] for item in all_items], db_path=test_db)
    assert len(news_svc.get_news_items(unread_only=True, db_path=test_db)) == 0


def test_refined_news_hub_ui_renders_kpis_filters_and_cards():
    """Verify refined CUI News & Updates Hub renders KPIs, 11-category filter, and cards cleanly."""
    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception

    radio = at.sidebar.radio[0]
    news_opt = [o for o in radio.options if "CUI News & Updates" in o][0]
    radio.set_value(news_opt).run()
    assert not at.exception

    metric_labels = [m.label for m in at.metric]
    assert "Total Announcements" in metric_labels
    assert "New Announcements" in metric_labels
    assert "Unread Announcements" in metric_labels
    assert "Bookmarked" in metric_labels

    # Test category filter selection in UI
    cat_box = [sb for sb in at.selectbox if sb.label == "Category"][0]
    assert "Examinations" in cat_box.options
    assert "Scholarships" in cat_box.options
    cat_box.set_value("Examinations").run()
    assert not at.exception
