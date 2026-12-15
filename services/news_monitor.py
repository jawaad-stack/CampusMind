"""
Independent automatic background monitoring for CUI News & Updates Hub.

Architecture:
1. While CampusMind is running (`streamlit run app.py`), a single daemon thread
   started from app.py checks SQLite on a configurable interval regardless of
   which page the student is currently viewing.
2. When CampusMind is closed, the in-app daemon thread stops with the Python
   process. To monitor even while the app is closed, run this module from
   Windows Task Scheduler:
       python -m services.news_monitor --once
"""

import argparse
from datetime import datetime
import threading
import time

from database.db import get_connection
from database.init_db import initialize_database
from services.cui_news_service import sync_official_sources


MONITOR_ENABLED_KEY = "news_auto_monitor_enabled"
MONITOR_INTERVAL_KEY = "news_monitor_interval_minutes"
MONITOR_LAST_RUN_EPOCH_KEY = "news_monitor_last_run_epoch"
MONITOR_LAST_RUN_TIME_KEY = "news_monitor_last_run_time"

_SYNC_LOCK = threading.Lock()
_MONITOR_THREAD = None


def _get_monitor_setting(key, default_value, db_path=None):
    """Read a monitor configuration value from app_settings without triggering circular imports."""
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT setting_value FROM app_settings WHERE setting_key = ?",
            (key,),
        ).fetchone()
        return row["setting_value"] if row else default_value
    finally:
        conn.close()


def _upsert_monitor_setting(key, value, description, db_path=None):
    """Insert or update a monitor setting inside app_settings."""
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO app_settings (setting_key, setting_value, description)
            VALUES (?, ?, ?)
            ON CONFLICT(setting_key) DO UPDATE SET
                setting_value = excluded.setting_value,
                updated_at = CURRENT_TIMESTAMP
            """,
            (key, str(value), description),
        )
        conn.commit()
    finally:
        conn.close()


def get_monitor_config(db_path=None):
    """Return current automatic news monitoring configuration and last-run metadata."""
    enabled_raw = _get_monitor_setting(MONITOR_ENABLED_KEY, "1", db_path=db_path)
    interval_raw = _get_monitor_setting(MONITOR_INTERVAL_KEY, "30", db_path=db_path)
    last_epoch_raw = _get_monitor_setting(MONITOR_LAST_RUN_EPOCH_KEY, "0", db_path=db_path)
    last_time_raw = _get_monitor_setting(MONITOR_LAST_RUN_TIME_KEY, "Never", db_path=db_path)

    return {
        "enabled": str(enabled_raw) == "1",
        "interval_minutes": max(5, int(float(interval_raw))),
        "last_run_epoch": float(last_epoch_raw),
        "last_run_time": last_time_raw,
        "thread_alive": bool(_MONITOR_THREAD and _MONITOR_THREAD.is_alive()),
    }


def set_monitor_config(enabled, interval_minutes, db_path=None):
    """Persist automatic news monitoring preferences in SQLite."""
    _upsert_monitor_setting(
        MONITOR_ENABLED_KEY,
        "1" if enabled else "0",
        "Whether automatic CUI news background monitoring is enabled",
        db_path=db_path,
    )
    _upsert_monitor_setting(
        MONITOR_INTERVAL_KEY,
        str(max(5, int(interval_minutes))),
        "Interval in minutes between automatic CUI news checks",
        db_path=db_path,
    )


def run_monitor_cycle(force=False, notify=True, db_path=None):
    """
    Check official CUI sources if automatic monitoring is due (or forced).
    Thread-safe via _SYNC_LOCK so background checks and manual clicks never collide.
    """
    if not _SYNC_LOCK.acquire(blocking=False):
        return {"ran": False, "reason": "A sync cycle is already in progress."}

    try:
        cfg = get_monitor_config(db_path=db_path)
        now_epoch = time.time()
        elapsed_seconds = now_epoch - cfg["last_run_epoch"]
        interval_seconds = cfg["interval_minutes"] * 60

        if not force:
            if not cfg["enabled"]:
                return {"ran": False, "reason": "Automatic monitoring is paused in settings."}
            if cfg["last_run_epoch"] > 0 and elapsed_seconds < interval_seconds:
                remaining_min = round((interval_seconds - elapsed_seconds) / 60, 1)
                return {"ran": False, "reason": f"Next automatic check due in {remaining_min} min."}

        sync_results = sync_official_sources(notify=notify, db_path=db_path)
        timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        _upsert_monitor_setting(
            MONITOR_LAST_RUN_EPOCH_KEY,
            f"{now_epoch:.2f}",
            "Unix timestamp of last CUI news monitor run",
            db_path=db_path,
        )
        _upsert_monitor_setting(
            MONITOR_LAST_RUN_TIME_KEY,
            timestamp_str,
            "Formatted timestamp of last CUI news monitor run",
            db_path=db_path,
        )
        return {
            "ran": True,
            "timestamp": timestamp_str,
            "results": sync_results,
        }
    finally:
        _SYNC_LOCK.release()


def _monitor_loop(stop_event):
    """Daemon worker loop running independently of Streamlit page navigation."""
    # Short initial delay so app startup and UI rendering remain instant.
    if stop_event.wait(2.0):
        return

    while not stop_event.is_set():
        try:
            run_monitor_cycle(force=False, notify=True)
        except Exception:
            # Keep the background monitor alive even if a transient error occurs.
            pass
        # Poll stop_event every 10 seconds so shutdown is responsive.
        if stop_event.wait(10.0):
            break


def start_background_news_monitor():
    """Start the single daemon background thread once per Python/Streamlit server process."""
    global _MONITOR_THREAD
    if _MONITOR_THREAD is not None and _MONITOR_THREAD.is_alive():
        return _MONITOR_THREAD

    stop_event = threading.Event()
    thread = threading.Thread(
        target=_monitor_loop,
        args=(stop_event,),
        name="CampusMindNewsMonitor",
        daemon=True,
    )
    thread.start()
    _MONITOR_THREAD = thread
    return thread


def main():
    """CLI entry point for standalone or Windows Task Scheduler execution."""
    parser = argparse.ArgumentParser(description="CampusMind CUI News & Updates background monitor.")
    parser.add_argument("--once", action="store_true", help="Run one immediate monitoring check and exit.")
    args = parser.parse_args()

    initialize_database()
    if args.once:
        outcome = run_monitor_cycle(force=True, notify=True)
        print("CampusMind News Monitor (--once):", outcome)
        return

    print("Starting CampusMind continuous news monitor (Ctrl+C to stop)...")
    stop_event = threading.Event()
    try:
        while True:
            outcome = run_monitor_cycle(force=False, notify=True)
            print(f"[{datetime.now().strftime('%H:%M:%S')}] {outcome}")
            stop_event.wait(60.0)
    except KeyboardInterrupt:
        print("News monitor stopped.")


if __name__ == "__main__":
    main()
