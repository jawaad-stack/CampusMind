"""Tests for CUI News & Updates Hub Stage 2 (UI, Dashboard integration, and Automatic Monitoring)."""

import subprocess
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.init_db import initialize_database
from services.cui_news_service import get_news_items, seed_demo_news_items
import services.news_monitor as news_monitor
from services.notification_service import get_notifications


def test_background_monitor_interval_and_no_duplicate_notifications(monkeypatch, tmp_path):
    """Verify automatic monitor respects intervals, updates timestamps, and avoids duplicates."""
    test_db = tmp_path / "news_monitor.db"
    initialize_database(db_path=test_db)

    sample_batch = [
        {
            "source_key": "comsats_website",
            "source_name": "COMSATS Official Website",
            "title": "Spring 2027 Admissions Update",
            "category": "Admissions",
            "published_date": "15 Dec 2026",
            "summary": "Official admissions notice.",
            "url": "https://comsats.edu.pk/admissions-test",
            "is_real_source": 1,
        }
    ]

    def fake_sync(notify=False, db_path=None):
        from services.cui_news_service import save_news_items

        stats = save_news_items(sample_batch, notify=notify, db_path=db_path)
        return {"comsats_website": {"ok": True, "fetched": 1, **stats, "error": None}}

    monkeypatch.setattr(news_monitor, "sync_official_sources", fake_sync)

    # First automatic check should run because last_run_epoch is 0
    news_monitor.set_monitor_config(True, 30, db_path=test_db)
    first = news_monitor.run_monitor_cycle(force=False, notify=True, db_path=test_db)
    assert first["ran"] is True
    assert first["results"]["comsats_website"]["inserted_count"] == 1
    assert first["results"]["comsats_website"]["notifications_created"] == 1

    # Immediate second non-forced check must skip because 30 min have not elapsed
    second = news_monitor.run_monitor_cycle(force=False, notify=True, db_path=test_db)
    assert second["ran"] is False
    assert "due in" in second["reason"]

    # Forced check with same content must insert 0 duplicates and 0 extra notifications
    third = news_monitor.run_monitor_cycle(force=True, notify=True, db_path=test_db)
    assert third["ran"] is True
    assert third["results"]["comsats_website"]["inserted_count"] == 0
    assert third["results"]["comsats_website"]["notifications_created"] == 0
    assert len(get_notifications(db_path=test_db)) == 6  # 5 starter + 1 new


def test_real_vs_demo_news_separation(tmp_path):
    """Verify demonstration items (is_real_source=0) stay separated from real announcements."""
    test_db = tmp_path / "news_demo_sep.db"
    initialize_database(db_path=test_db)

    seed_demo_news_items(db_path=test_db)
    all_items = get_news_items(real_only=False, db_path=test_db)
    real_items = get_news_items(real_only=True, db_path=test_db)

    assert len(all_items) == 2
    assert all(item["is_real_source"] == 0 for item in all_items)
    assert real_items == []


def test_news_monitor_cli_help():
    """Verify standalone CLI runner (for Windows Task Scheduler when app is closed) executes cleanly."""
    proc = subprocess.run(
        [sys.executable, "-m", "services.news_monitor", "--help"],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert proc.returncode == 0
    assert "--once" in proc.stdout


def test_cui_news_hub_ui_renders_without_errors():
    """Verify CUI News & Updates Hub page renders and filters cleanly in Streamlit AppTest."""
    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception

    radio = at.sidebar.radio[0]
    news_opt = [o for o in radio.options if "CUI News & Updates" in o][0]
    radio.set_value(news_opt).run()
    assert not at.exception
    assert len(at.metric) >= 4
