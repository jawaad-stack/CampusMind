"""Collectors, 11-category classifier, baseline sync, and SQLite storage for CUI News & Updates Hub."""

import hashlib
import os
from urllib.parse import urljoin

from bs4 import BeautifulSoup
import requests

from database.db import execute_query, fetch_all, fetch_one, get_connection
from services.notification_service import create_notification


REQUEST_HEADERS = {"User-Agent": "CampusMind-AcademicAssistant/1.0"}
REQUEST_TIMEOUT_SECONDS = 15

NEWS_CATEGORIES = [
    "Examinations",
    "Academic notices",
    "Events",
    "Workshops",
    "Scholarships",
    "Internships",
    "Admissions",
    "Registration",
    "Holidays",
    "Administrative notices",
    "General news",
]

DEPARTMENT_KEYWORDS = [
    ("Computer Science", ["computer science", "bcs", "mscs", "cs department", "cs & it"]),
    ("Software Engineering", ["software engineering", "bse", "se department"]),
    ("Electrical & Computer Engineering", ["electrical engineering", "computer engineering", "ece"]),
    ("Management Sciences", ["management sciences", "bba", "mba", "accounting", "finance", "business"]),
    ("Biosciences", ["biosciences", "biotechnology", "bioinformatics"]),
    ("Physics", ["physics"]),
    ("Mathematics", ["mathematics", "math", "statistics"]),
    ("Chemistry", ["chemistry"]),
    ("Economics", ["economics"]),
    ("Humanities", ["humanities", "english", "psychology", "international relations"]),
    ("Architecture & Design", ["architecture", "design"]),
    ("ORIC", ["oric", "startup", "incubation", "ssbc", "research, innovation"]),
]

DEFAULT_SOURCES = [
    {
        "source_key": "comsats_website",
        "source_name": "COMSATS Official Website",
        "source_url": "https://comsats.edu.pk/",
        "source_type": "official_html",
        "is_enabled": 1,
        "requires_api_approval": 0,
        "permission_note": "Public HTTPS website (no API approval required).",
    },
    {
        "source_key": "comsats_sis",
        "source_name": "COMSATS Islamabad SIS (Public)",
        "source_url": "https://sis.comsats.edu.pk/",
        "source_type": "official_html",
        "is_enabled": 1,
        "requires_api_approval": 0,
        "permission_note": "Publicly visible SIS notice board (no login or API approval required).",
    },
    {
        "source_key": "comsats_facebook",
        "source_name": "COMSATS Official Facebook",
        "source_url": "https://www.facebook.com/cuiofficial",
        "source_type": "meta_graph_api",
        "is_enabled": 1,
        "requires_api_approval": 1,
        "permission_note": "Requires Meta App Review, Business Verification, Page Public Content Access (PPCA), and META_GRAPH_ACCESS_TOKEN.",
    },
]


def _clean_text(text):
    """Normalize whitespace in extracted HTML text."""
    return " ".join((text or "").split()).strip()


def classify_announcement(title, summary="", raw_category="", url=""):
    """Classify an announcement into one of the 11 standardized university categories."""
    combined = f"{title} {summary} {raw_category} {url}".lower()

    rules = [
        ("Examinations", ["exam", "date sheet", "datesheet", "midterm", "final term", "controller of exam", "result"]),
        ("Scholarships", ["scholarship", "peef", "beef", "honhaar", "chevening", "financial aid", "diya", "ehsaas", "stipend", "ppl"]),
        ("Internships", ["internship", "job", "career", "placement", "mitacs", "hiring", "positions available", "recruitment", "fellowship"]),
        ("Workshops", ["workshop", "training program", "training", "seminar", "webinar", "bootcamp"]),
        ("Admissions", ["admission", "merit list", "apply online", "prospectus", "intake", "entry test"]),
        ("Registration", ["registration", "enroll", "enrolment", "course selection", "add/drop", "fee challan", "challan", "fees"]),
        ("Holidays", ["holiday", "eid", "winter break", "summer break", "vacation", "closed on", "public holiday"]),
        ("Events", ["conference", "saicon", "olympiad", "competition", "ceremony", "expo", "festival", "convocation", "sports", "event", "seerat"]),
        ("Academic notices", ["semester", "timetable", "time table", "academic calendar", "curriculum", "thesis", "syllabus", "exchange programme", "research"]),
        ("Administrative notices", ["disclaimer", "statutes", "notification", "circular", "hostel", "transport", "policy", "election", "attention", "authorities"]),
    ]

    for category_name, keywords in rules:
        if any(kw in combined for kw in keywords):
            return category_name
    return "General news"


def detect_department(title, summary="", raw_category=""):
    """Infer department tag from announcement text, defaulting to General / University-Wide."""
    combined = f"{title} {summary} {raw_category}".lower()
    for dept_name, keywords in DEPARTMENT_KEYWORDS:
        if any(kw in combined for kw in keywords):
            return dept_name
    return "General / University-Wide"


def ensure_default_sources(db_path=None):
    """Ensure registered CUI sources exist and metadata stays up to date."""
    from database.init_db import create_tables

    create_tables(db_path=db_path)
    conn = get_connection(db_path)
    try:
        for src in DEFAULT_SOURCES:
            conn.execute(
                """
                INSERT INTO cui_news_sources
                (source_key, source_name, source_url, source_type, is_enabled, requires_api_approval, permission_note)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(source_key) DO UPDATE SET
                    source_name = excluded.source_name,
                    source_url = excluded.source_url,
                    source_type = excluded.source_type,
                    requires_api_approval = excluded.requires_api_approval,
                    permission_note = excluded.permission_note
                """,
                (
                    src["source_key"],
                    src["source_name"],
                    src["source_url"],
                    src["source_type"],
                    src["is_enabled"],
                    src["requires_api_approval"],
                    src["permission_note"],
                ),
            )
        conn.commit()
    finally:
        conn.close()


def compute_content_hash(source_key, title, url=""):
    """Compute a deterministic SHA-256 hash to prevent duplicate announcements."""
    normalized = f"{source_key.strip().lower()}|{_clean_text(title).lower()}|{(url or '').strip().lower()}"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def parse_comsats_homepage_html(html_text, base_url="https://comsats.edu.pk/"):
    """Parse latest news items from the COMSATS University Islamabad homepage HTML."""
    soup = BeautifulSoup(html_text, "html.parser")
    items = []

    for article in soup.select("article.news-item-modern"):
        date_el = article.select_one(".news-date-modern")
        pub_date = _clean_text(date_el.get_text(" ", strip=True)) if date_el else ""

        content = article.select_one(".news-item-content")
        if not content:
            continue

        title_el = content.select_one("h5, h4")
        title = _clean_text(title_el.get_text(" ", strip=True)) if title_el else ""
        if not title:
            continue

        cat_el = content.select_one("span")
        raw_cat = _clean_text(cat_el.get_text(" ", strip=True)) if cat_el else ""

        link_el = content.select_one("a[href]")
        href = link_el["href"].strip() if link_el and link_el.has_attr("href") else ""
        full_url = urljoin(base_url, href) if href else base_url

        items.append(
            {
                "source_key": "comsats_website",
                "source_name": "COMSATS Official Website",
                "title": title,
                "category": classify_announcement(title, title, raw_cat, full_url),
                "department": detect_department(title, title, raw_cat),
                "published_date": pub_date,
                "summary": title,
                "url": full_url,
                "is_real_source": 1,
            }
        )

    return items


def parse_comsats_news_page_html(html_text, base_url="https://comsats.edu.pk/comsats-news.aspx"):
    """Parse news stories and upcoming events from https://comsats.edu.pk/comsats-news.aspx."""
    soup = BeautifulSoup(html_text, "html.parser")
    items = []

    for card in soup.select(".news-panel a.news-item"):
        title_el = card.select_one("h4")
        title = _clean_text(title_el.get_text(" ", strip=True)) if title_el else ""
        if not title:
            continue

        date_el = card.select_one(".news-date")
        pub_date = _clean_text(date_el.get_text(" ", strip=True)) if date_el else ""

        desc_el = card.select_one("p")
        summary = _clean_text(desc_el.get_text(" ", strip=True)) if desc_el else title

        href = card["href"].strip() if card.has_attr("href") else ""
        full_url = urljoin(base_url, href) if href else base_url

        items.append(
            {
                "source_key": "comsats_website",
                "source_name": "COMSATS Official Website",
                "title": title,
                "category": classify_announcement(title, summary, "news", full_url),
                "department": detect_department(title, summary),
                "published_date": pub_date,
                "summary": summary[:350],
                "url": full_url,
                "is_real_source": 1,
            }
        )

    for ev in soup.select(".events-panel a.event-items"):
        contents = ev.select_one(".event-contents")
        if not contents:
            continue

        title_el = contents.select_one("h4")
        title = _clean_text(title_el.get_text(" ", strip=True)) if title_el else ""
        if not title:
            continue

        cat_el = contents.select_one("span")
        raw_cat = _clean_text(cat_el.get_text(" ", strip=True)) if cat_el else "Event"

        desc_el = contents.select_one("p")
        summary = _clean_text(desc_el.get_text(" ", strip=True)) if desc_el else title

        date_el = ev.select_one(".event-dates")
        pub_date = _clean_text(date_el.get_text(" ", strip=True)) if date_el else ""

        href = ev["href"].strip() if ev.has_attr("href") else ""
        full_url = urljoin(base_url, href) if href else base_url

        items.append(
            {
                "source_key": "comsats_website",
                "source_name": "COMSATS Official Website",
                "title": title,
                "category": classify_announcement(title, summary, raw_cat, full_url),
                "department": detect_department(title, summary, raw_cat),
                "published_date": pub_date,
                "summary": summary[:350],
                "url": full_url,
                "is_real_source": 1,
            }
        )

    return items


def parse_sis_html(html_text, base_url="https://sis.comsats.edu.pk/"):
    """Parse publicly visible notices and events from https://sis.comsats.edu.pk/ without inventing dates."""
    soup = BeautifulSoup(html_text, "html.parser")
    items = []

    for note in soup.select("#noticeBoard article.nb-note"):
        title_el = note.select_one("h4.nb-title")
        title = _clean_text(title_el.get_text(" ", strip=True)) if title_el else ""
        if not title:
            continue

        cat_el = note.select_one(".nb-cat")
        raw_cat = _clean_text(cat_el.get_text(" ", strip=True)) if cat_el else ""

        text_el = note.select_one(".nb-text")
        summary = _clean_text(text_el.get_text(" ", strip=True)) if text_el else title

        link_el = note.select_one(".nb-text a[href], a[href]")
        href = link_el["href"].strip() if link_el and link_el.has_attr("href") else ""
        full_url = urljoin(base_url, href) if href else f"{base_url}#noticeBoard"

        # Never invent missing publication dates; leave empty when not specified on the notice card.
        items.append(
            {
                "source_key": "comsats_sis",
                "source_name": "COMSATS Islamabad SIS (Public)",
                "title": title,
                "category": classify_announcement(title, summary, raw_cat, full_url),
                "department": detect_department(title, summary, raw_cat),
                "published_date": "",
                "summary": summary[:350],
                "url": full_url,
                "is_real_source": 1,
            }
        )

    for ev in soup.select("section.events ul.event-list li.event"):
        link_el = ev.select_one("h3 a[href]")
        title_el = ev.select_one("h3")
        title = _clean_text(title_el.get_text(" ", strip=True)) if title_el else ""
        if not title:
            continue

        date_el = ev.select_one(".event-date")
        pub_date = _clean_text(date_el.get_text(" ", strip=True)) if date_el else ""

        detail_el = ev.select_one(".event-body p")
        detail = _clean_text(detail_el.get_text(" ", strip=True)) if detail_el else ""
        summary = f"{detail} — {title}".strip(" —") if detail else title

        href = link_el["href"].strip() if link_el and link_el.has_attr("href") else ""
        full_url = urljoin(base_url, href) if href else f"{base_url}#updates"

        items.append(
            {
                "source_key": "comsats_sis",
                "source_name": "COMSATS Islamabad SIS (Public)",
                "title": title,
                "category": classify_announcement(title, summary, "Event", full_url),
                "department": detect_department(title, summary),
                "published_date": pub_date,
                "summary": summary[:350],
                "url": full_url,
                "is_real_source": 1,
            }
        )

    return items


def fetch_comsats_website_news():
    """Fetch real public announcements from https://comsats.edu.pk/ using strict SSL verification."""
    collected = []
    seen_hashes = set()

    for url, parser in [
        ("https://comsats.edu.pk/comsats-news.aspx", parse_comsats_news_page_html),
        ("https://comsats.edu.pk/", parse_comsats_homepage_html),
    ]:
        response = requests.get(
            url,
            timeout=REQUEST_TIMEOUT_SECONDS,
            headers=REQUEST_HEADERS,
            verify=True,
        )
        response.raise_for_status()
        for item in parser(response.text, base_url=url):
            c_hash = compute_content_hash(item["source_key"], item["title"], item["url"])
            if c_hash not in seen_hashes:
                seen_hashes.add(c_hash)
                item["content_hash"] = c_hash
                collected.append(item)

    return collected


def fetch_sis_announcements():
    """Fetch real publicly visible announcements from https://sis.comsats.edu.pk/ using strict SSL."""
    url = "https://sis.comsats.edu.pk/"
    response = requests.get(
        url,
        timeout=REQUEST_TIMEOUT_SECONDS,
        headers=REQUEST_HEADERS,
        verify=True,
    )
    response.raise_for_status()

    collected = []
    seen_hashes = set()
    for item in parse_sis_html(response.text, base_url=url):
        c_hash = compute_content_hash(item["source_key"], item["title"], item["url"])
        if c_hash not in seen_hashes:
            seen_hashes.add(c_hash)
            item["content_hash"] = c_hash
            collected.append(item)

    return collected


def parse_facebook_graph_posts(payload):
    """Parse posts returned by the official Meta Graph API /{page_id}/posts endpoint."""
    posts = payload.get("data", []) if isinstance(payload, dict) else []
    items = []
    for post in posts:
        raw_text = _clean_text(post.get("message") or post.get("story") or "")
        if not raw_text:
            continue
        title = raw_text[:100] + ("..." if len(raw_text) > 100 else "")
        created_time = str(post.get("created_time", ""))[:10]
        permalink = post.get("permalink_url") or "https://www.facebook.com/cuiofficial"
        items.append(
            {
                "source_key": "comsats_facebook",
                "source_name": "COMSATS Official Facebook",
                "title": title,
                "category": classify_announcement(title, raw_text, "Facebook", permalink),
                "department": detect_department(title, raw_text),
                "published_date": created_time,
                "summary": raw_text[:350],
                "url": permalink,
                "is_real_source": 1,
            }
        )
    return items


def get_facebook_integration_status():
    """Report Meta Graph API availability without hardcoding secrets or bypassing restrictions."""
    token = os.environ.get("META_GRAPH_ACCESS_TOKEN", "").strip()
    page_id = os.environ.get("META_GRAPH_PAGE_ID", "cuiofficial").strip() or "cuiofficial"
    api_version = os.environ.get("META_GRAPH_API_VERSION", "v21.0").strip() or "v21.0"
    return {
        "configured": bool(token),
        "page_id": page_id,
        "api_version": api_version,
        "reason": (
            "Authorized Meta Graph API token detected via META_GRAPH_ACCESS_TOKEN."
            if token
            else "Inactive: Meta Graph API requires META_GRAPH_ACCESS_TOKEN plus App Review, "
            "Business Verification, and Page Public Content Access (PPCA) for third-party pages. "
            "Unauthorized scraping is intentionally disabled."
        ),
    }


def fetch_facebook_page_posts():
    """
    Fetch public posts from https://www.facebook.com/cuiofficial using ONLY the official
    Meta Graph API when META_GRAPH_ACCESS_TOKEN is configured.
    """
    status = get_facebook_integration_status()
    token = os.environ.get("META_GRAPH_ACCESS_TOKEN", "").strip()
    if not token:
        raise PermissionError(status["reason"])

    endpoint = f"https://graph.facebook.com/{status['api_version']}/{status['page_id']}/posts"
    params = {
        "fields": "id,message,story,created_time,permalink_url",
        "limit": 10,
        "access_token": token,
    }
    response = requests.get(
        endpoint,
        params=params,
        timeout=REQUEST_TIMEOUT_SECONDS,
        headers=REQUEST_HEADERS,
        verify=True,
    )
    response.raise_for_status()
    payload = response.json()

    collected = []
    seen_hashes = set()
    for item in parse_facebook_graph_posts(payload):
        c_hash = compute_content_hash(item["source_key"], item["title"], item["url"])
        if c_hash not in seen_hashes:
            seen_hashes.add(c_hash)
            item["content_hash"] = c_hash
            collected.append(item)
    return collected


def save_news_items(items, notify=False, mark_as_new=True, db_path=None):
    """
    Save fetched news/announcement items into SQLite without duplicates.

    When notify=True and mark_as_new=True, creates notifications in the existing
    notifications table only for genuinely new post-baseline items.
    """
    ensure_default_sources(db_path=db_path)
    inserted_count = 0
    skipped_duplicates = 0
    notifications_created = 0
    new_items_to_notify = []
    newest_title = None

    conn = get_connection(db_path)
    try:
        for item in items:
            c_hash = item.get("content_hash") or compute_content_hash(
                item["source_key"], item["title"], item.get("url", "")
            )
            existing = conn.execute(
                "SELECT id FROM cui_news_items WHERE content_hash = ?",
                (c_hash,),
            ).fetchone()

            if existing:
                skipped_duplicates += 1
                continue

            cur = conn.execute(
                """
                INSERT INTO cui_news_items
                (source_key, source_name, title, category, department, published_date, summary, url,
                 content_hash, is_real_source, is_new, is_read, is_bookmarked, notified, discovered_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, CURRENT_TIMESTAMP)
                """,
                (
                    item["source_key"],
                    item["source_name"],
                    item["title"],
                    item.get("category", "General news"),
                    item.get("department", "General / University-Wide"),
                    item.get("published_date", ""),
                    item.get("summary", ""),
                    item.get("url", ""),
                    c_hash,
                    int(item.get("is_real_source", 1)),
                    1 if mark_as_new else 0,
                ),
            )
            inserted_count += 1
            if newest_title is None:
                newest_title = item["title"]
            if notify and mark_as_new:
                new_items_to_notify.append((cur.lastrowid, item))

        conn.commit()
    finally:
        conn.close()

    # Create notifications after closing the write transaction above so SQLite never locks.
    for item_id, item in new_items_to_notify:
        notif_title = f"[{item['source_name']}] {item['title'][:90]}"
        notif_msg = item.get("summary") or item["title"]
        if item.get("url"):
            notif_msg = f"{notif_msg} (Source: {item['url']})"
        ok, _, _ = create_notification(
            "Important university notice",
            notif_title,
            notif_msg,
            source=item["source_name"],
            db_path=db_path,
        )
        if ok:
            execute_query(
                "UPDATE cui_news_items SET notified = 1 WHERE id = ?",
                (item_id,),
                db_path=db_path,
            )
            notifications_created += 1

    return {
        "inserted_count": inserted_count,
        "skipped_duplicates": skipped_duplicates,
        "notifications_created": notifications_created,
        "newest_title": newest_title,
    }


def _update_source_success(source_key, status, last_discovered_title=None, mark_baseline=False, db_path=None):
    """Record a genuine successful check timestamp and optional baseline flag."""
    conn = get_connection(db_path)
    try:
        if last_discovered_title:
            conn.execute(
                """
                UPDATE cui_news_sources
                SET last_checked_at = CURRENT_TIMESTAMP,
                    last_successful_at = CURRENT_TIMESTAMP,
                    last_discovered_title = ?,
                    last_status = ?,
                    last_error = '',
                    baseline_established = CASE WHEN ? THEN 1 ELSE baseline_established END
                WHERE source_key = ?
                """,
                (last_discovered_title, status, 1 if mark_baseline else 0, source_key),
            )
        else:
            conn.execute(
                """
                UPDATE cui_news_sources
                SET last_checked_at = CURRENT_TIMESTAMP,
                    last_successful_at = CURRENT_TIMESTAMP,
                    last_status = ?,
                    last_error = '',
                    baseline_established = CASE WHEN ? THEN 1 ELSE baseline_established END
                WHERE source_key = ?
                """,
                (status, 1 if mark_baseline else 0, source_key),
            )
        conn.commit()
    finally:
        conn.close()


def _update_source_error(source_key, status, error_msg="", db_path=None):
    """Record a failed or inactive check WITHOUT updating last_successful_at or baseline."""
    execute_query(
        """
        UPDATE cui_news_sources
        SET last_checked_at = CURRENT_TIMESTAMP, last_status = ?, last_error = ?
        WHERE source_key = ?
        """,
        (status, error_msg, source_key),
        db_path=db_path,
    )


def _sync_single_source(source_key, fetch_fn, notify=True, db_path=None):
    """Run one collector with proper baseline synchronization and error isolation."""
    src_row = fetch_one(
        "SELECT baseline_established, last_discovered_title FROM cui_news_sources WHERE source_key = ?",
        (source_key,),
        db_path=db_path,
    )
    is_baseline_run = not (src_row and src_row["baseline_established"] == 1)

    try:
        items = fetch_fn()
        if is_baseline_run:
            save_stats = save_news_items(items, notify=False, mark_as_new=False, db_path=db_path)
            discovered_title = save_stats["newest_title"] or (items[0]["title"] if items else None)
            _update_source_success(
                source_key,
                f"Baseline Established ({save_stats['inserted_count']} imported, 0 alerts)",
                last_discovered_title=discovered_title,
                mark_baseline=True,
                db_path=db_path,
            )
            return {
                "ok": True,
                "baseline_run": True,
                "fetched": len(items),
                **save_stats,
                "error": None,
            }

        save_stats = save_news_items(items, notify=notify, mark_as_new=True, db_path=db_path)
        discovered_title = save_stats["newest_title"]
        _update_source_success(
            source_key,
            f"OK ({len(items)} checked, {save_stats['inserted_count']} new)",
            last_discovered_title=discovered_title,
            mark_baseline=False,
            db_path=db_path,
        )
        return {
            "ok": True,
            "baseline_run": False,
            "fetched": len(items),
            **save_stats,
            "error": None,
        }
    except Exception as exc:
        err_text = f"{type(exc).__name__}: {exc}"
        _update_source_error(source_key, "Error", err_text, db_path=db_path)
        return {
            "ok": False,
            "baseline_run": is_baseline_run,
            "fetched": 0,
            "inserted_count": 0,
            "skipped_duplicates": 0,
            "notifications_created": 0,
            "error": err_text,
        }


def sync_official_sources(notify=True, db_path=None):
    """Run official collectors (Website, Public SIS, and optional Meta Graph API) with baseline logic."""
    ensure_default_sources(db_path=db_path)
    results = {
        "comsats_website": _sync_single_source("comsats_website", fetch_comsats_website_news, notify=notify, db_path=db_path),
        "comsats_sis": _sync_single_source("comsats_sis", fetch_sis_announcements, notify=notify, db_path=db_path),
    }

    fb_status = get_facebook_integration_status()
    if fb_status["configured"]:
        results["comsats_facebook"] = _sync_single_source(
            "comsats_facebook", fetch_facebook_page_posts, notify=notify, db_path=db_path
        )
    else:
        _update_source_error("comsats_facebook", "Inactive (Requires Meta App Review & Token)", "", db_path=db_path)
        results["comsats_facebook"] = {
            "ok": False,
            "baseline_run": False,
            "fetched": 0,
            "inserted_count": 0,
            "skipped_duplicates": 0,
            "notifications_created": 0,
            "error": fb_status["reason"],
        }

    return results


def migrate_existing_news_baseline(db_path=None):
    """
    One-time safe cleanup for existing databases that imported historical news
    before baseline synchronization and 11-category classification were introduced.
    """
    ensure_default_sources(db_path=db_path)
    conn = get_connection(db_path)
    try:
        already_migrated = conn.execute(
            "SELECT setting_value FROM app_settings WHERE setting_key = 'news_baseline_migration_v1'"
        ).fetchone()
        if already_migrated:
            return {"migrated": False, "removed_historical_notifications": 0, "reclassified": 0}

        items = conn.execute("SELECT id, source_key, title, summary, category, url, published_date FROM cui_news_items").fetchall()
        if not items:
            return {"migrated": False, "removed_historical_notifications": 0, "reclassified": 0}
        reclassified = 0
        for row in items:
            new_cat = classify_announcement(row["title"], row["summary"] or "", row["category"] or "", row["url"] or "")
            new_dept = detect_department(row["title"], row["summary"] or "", row["category"] or "")
            clean_pub = "" if (row["published_date"] or "") == "Pinned Notice" else (row["published_date"] or "")
            conn.execute(
                """
                UPDATE cui_news_items
                SET category = ?, department = ?, published_date = ?, is_new = 0, notified = 0
                WHERE id = ?
                """,
                (new_cat, new_dept, clean_pub, row["id"]),
            )
            reclassified += 1

        # Remove historical flood notifications created during pre-baseline imports
        del_cur = conn.execute(
            """
            DELETE FROM notifications
            WHERE source IN ('COMSATS Official Website', 'COMSATS Islamabad SIS (Public)')
            """
        )
        removed_notifs = del_cur.rowcount

        # Establish baseline for sources that already have stored items
        for src_key in ("comsats_website", "comsats_sis"):
            latest = conn.execute(
                "SELECT title FROM cui_news_items WHERE source_key = ? ORDER BY id ASC LIMIT 1",
                (src_key,),
            ).fetchone()
            if latest:
                conn.execute(
                    """
                    UPDATE cui_news_sources
                    SET baseline_established = 1,
                        last_successful_at = COALESCE(last_successful_at, last_checked_at),
                        last_discovered_title = COALESCE(last_discovered_title, ?),
                        last_status = 'Baseline Established (Historical Sync)'
                    WHERE source_key = ?
                    """,
                    (latest["title"], src_key),
                )

        conn.execute(
            """
            INSERT INTO app_settings (setting_key, setting_value, description)
            VALUES ('news_baseline_migration_v1', '1', 'Applied baseline sync cleanup for historical news items')
            ON CONFLICT(setting_key) DO UPDATE SET setting_value = '1', updated_at = CURRENT_TIMESTAMP
            """
        )
        conn.commit()
        return {
            "migrated": True,
            "removed_historical_notifications": removed_notifs,
            "reclassified": reclassified,
        }
    finally:
        conn.close()


def toggle_news_bookmark(item_id, is_bookmarked=True, db_path=None):
    """Bookmark or unbookmark a news announcement."""
    execute_query(
        "UPDATE cui_news_items SET is_bookmarked = ? WHERE id = ?",
        (1 if is_bookmarked else 0, item_id),
        db_path=db_path,
    )


def mark_news_read(item_id, is_read=True, db_path=None):
    """Mark a news announcement as read or unread."""
    execute_query(
        "UPDATE cui_news_items SET is_read = ? WHERE id = ?",
        (1 if is_read else 0, item_id),
        db_path=db_path,
    )


def mark_many_news_read(item_ids, db_path=None):
    """Mark a list of news announcement IDs as read."""
    if not item_ids:
        return
    conn = get_connection(db_path)
    try:
        placeholders = ",".join("?" for _ in item_ids)
        conn.execute(f"UPDATE cui_news_items SET is_read = 1 WHERE id IN ({placeholders})", tuple(item_ids))
        conn.commit()
    finally:
        conn.close()


def get_news_sources(db_path=None):
    """Return all registered CUI news sources and their latest check status."""
    ensure_default_sources(db_path=db_path)
    return fetch_all("SELECT * FROM cui_news_sources ORDER BY id ASC", db_path=db_path)


def get_news_items(
    source_key="All",
    category="All",
    department="All",
    date_window="All",
    search_text="",
    real_only=False,
    unread_only=False,
    bookmarked_only=False,
    new_only=False,
    db_path=None,
):
    """Query saved CUI news and announcements from SQLite with full portal filters."""
    ensure_default_sources(db_path=db_path)
    conditions = []
    params = []

    if source_key and source_key != "All":
        conditions.append("source_key = ?")
        params.append(source_key)
    if category and category != "All":
        conditions.append("category = ?")
        params.append(category)
    if department and department != "All":
        conditions.append("department = ?")
        params.append(department)
    if real_only:
        conditions.append("is_real_source = 1")
    if unread_only:
        conditions.append("is_read = 0")
    if bookmarked_only:
        conditions.append("is_bookmarked = 1")
    if new_only:
        conditions.append("is_new = 1")
    if date_window == "Today":
        conditions.append("date(discovered_at) = date('now')")
    elif date_window == "Last 7 Days":
        conditions.append("datetime(discovered_at) >= datetime('now', '-7 days')")
    elif date_window == "Last 30 Days":
        conditions.append("datetime(discovered_at) >= datetime('now', '-30 days')")
    if search_text and search_text.strip():
        like = f"%{search_text.strip()}%"
        conditions.append("(title LIKE ? OR summary LIKE ? OR published_date LIKE ?)")
        params.extend([like, like, like])

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    query = f"SELECT * FROM cui_news_items {where_clause} ORDER BY is_new DESC, is_bookmarked DESC, id DESC"
    return fetch_all(query, tuple(params), db_path=db_path)


def seed_demo_news_items(db_path=None):
    """Insert clearly labeled demonstration-only CUI items (is_real_source=0) for offline preview."""
    demo_items = [
        {
            "source_key": "comsats_website",
            "source_name": "COMSATS Official Website",
            "title": "[Demo] Fall Semester Academic Calendar Preview",
            "category": "Academic notices",
            "department": "General / University-Wide",
            "published_date": "",
            "summary": "Demonstration placeholder item for offline testing when internet access is unavailable.",
            "url": "https://comsats.edu.pk/",
            "is_real_source": 0,
        },
        {
            "source_key": "comsats_sis",
            "source_name": "COMSATS Islamabad SIS (Public)",
            "title": "[Demo] SIS Public Notice Board Sample",
            "category": "Administrative notices",
            "department": "General / University-Wide",
            "published_date": "",
            "summary": "Demonstration placeholder notice showing how public SIS alerts appear offline.",
            "url": "https://sis.comsats.edu.pk/",
            "is_real_source": 0,
        },
    ]
    return save_news_items(demo_items, notify=False, mark_as_new=False, db_path=db_path)
