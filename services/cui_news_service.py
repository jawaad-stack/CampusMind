"""Collectors and SQLite storage service for CUI News & Updates Hub (Stage 1: Website & Public SIS)."""

import hashlib
import os
from urllib.parse import urljoin

from bs4 import BeautifulSoup
import requests

from database.db import execute_query, fetch_all, get_connection
from services.notification_service import create_notification


REQUEST_HEADERS = {"User-Agent": "CampusMind-AcademicAssistant/1.0"}
REQUEST_TIMEOUT_SECONDS = 15

DEFAULT_SOURCES = [
    {
        "source_key": "comsats_website",
        "source_name": "COMSATS Official Website",
        "source_url": "https://comsats.edu.pk/",
        "source_type": "official_html",
        "is_enabled": 1,
    },
    {
        "source_key": "comsats_sis",
        "source_name": "COMSATS Islamabad SIS (Public)",
        "source_url": "https://sis.comsats.edu.pk/",
        "source_type": "official_html",
        "is_enabled": 1,
    },
    {
        "source_key": "comsats_facebook",
        "source_name": "COMSATS Official Facebook",
        "source_url": "https://www.facebook.com/cuiofficial",
        "source_type": "meta_graph_api",
        "is_enabled": 1,
    },
]


def ensure_default_sources(db_path=None):
    """Ensure the three configured COMSATS source records exist in cui_news_sources."""
    from database.init_db import create_tables

    create_tables(db_path=db_path)
    conn = get_connection(db_path)
    try:
        for src in DEFAULT_SOURCES:
            conn.execute(
                """
                INSERT OR IGNORE INTO cui_news_sources
                (source_key, source_name, source_url, source_type, is_enabled)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    src["source_key"],
                    src["source_name"],
                    src["source_url"],
                    src["source_type"],
                    src["is_enabled"],
                ),
            )
        conn.commit()
    finally:
        conn.close()


def _clean_text(text):
    """Normalize whitespace in extracted HTML text."""
    return " ".join((text or "").split()).strip()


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
        category = _clean_text(cat_el.get_text(" ", strip=True)) if cat_el else "University News"

        link_el = content.select_one("a[href]")
        href = link_el["href"].strip() if link_el and link_el.has_attr("href") else ""
        full_url = urljoin(base_url, href) if href else base_url

        items.append(
            {
                "source_key": "comsats_website",
                "source_name": "COMSATS Official Website",
                "title": title,
                "category": category or "University News",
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

    # Main news panel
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
                "category": "News & Updates",
                "published_date": pub_date,
                "summary": summary[:350],
                "url": full_url,
                "is_real_source": 1,
            }
        )

    # Upcoming events panel
    for ev in soup.select(".events-panel a.event-items"):
        contents = ev.select_one(".event-contents")
        if not contents:
            continue

        title_el = contents.select_one("h4")
        title = _clean_text(title_el.get_text(" ", strip=True)) if title_el else ""
        if not title:
            continue

        cat_el = contents.select_one("span")
        category = _clean_text(cat_el.get_text(" ", strip=True)) if cat_el else "Event"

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
                "category": category or "Event",
                "published_date": pub_date,
                "summary": summary[:350],
                "url": full_url,
                "is_real_source": 1,
            }
        )

    return items


def parse_sis_html(html_text, base_url="https://sis.comsats.edu.pk/"):
    """Parse publicly visible notices and events from https://sis.comsats.edu.pk/."""
    soup = BeautifulSoup(html_text, "html.parser")
    items = []

    # 1. Public Notice Board cards (#noticeBoard article.nb-note)
    for note in soup.select("#noticeBoard article.nb-note"):
        title_el = note.select_one("h4.nb-title")
        title = _clean_text(title_el.get_text(" ", strip=True)) if title_el else ""
        if not title:
            continue

        cat_el = note.select_one(".nb-cat")
        category = _clean_text(cat_el.get_text(" ", strip=True)) if cat_el else "SIS Notice"

        text_el = note.select_one(".nb-text")
        summary = _clean_text(text_el.get_text(" ", strip=True)) if text_el else title

        link_el = note.select_one(".nb-text a[href], a[href]")
        href = link_el["href"].strip() if link_el and link_el.has_attr("href") else ""
        full_url = urljoin(base_url, href) if href else f"{base_url}#noticeBoard"

        items.append(
            {
                "source_key": "comsats_sis",
                "source_name": "COMSATS Islamabad SIS (Public)",
                "title": title,
                "category": category or "SIS Notice",
                "published_date": "Pinned Notice",
                "summary": summary[:350],
                "url": full_url,
                "is_real_source": 1,
            }
        )

    # 2. Public Events list (section.events ul.event-list li.event)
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
                "category": "SIS Event",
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


def save_news_items(items, notify=False, db_path=None):
    """
    Save fetched news/announcement items into SQLite without duplicates.

    When notify=True, creates notifications in the existing notifications table
    only for genuinely new items (never duplicating notifications).
    """
    ensure_default_sources(db_path=db_path)
    inserted_count = 0
    skipped_duplicates = 0
    notifications_created = 0
    new_items_to_notify = []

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
                (source_key, source_name, title, category, published_date, summary, url, content_hash, is_real_source, notified)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    item["source_key"],
                    item["source_name"],
                    item["title"],
                    item.get("category", "Notice"),
                    item.get("published_date", ""),
                    item.get("summary", ""),
                    item.get("url", ""),
                    c_hash,
                    int(item.get("is_real_source", 1)),
                ),
            )
            inserted_count += 1
            if notify:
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
    }


def _update_source_status(source_key, status, error_msg="", db_path=None):
    """Record the latest fetch status and timestamp for a news source."""
    execute_query(
        """
        UPDATE cui_news_sources
        SET last_checked_at = CURRENT_TIMESTAMP, last_status = ?, last_error = ?
        WHERE source_key = ?
        """,
        (status, error_msg, source_key),
        db_path=db_path,
    )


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
                "category": "Facebook Official Update",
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


def sync_official_sources(notify=False, db_path=None):
    """Run official collectors (Website, Public SIS, and optional Meta Graph API) safely."""
    ensure_default_sources(db_path=db_path)

    results = {}
    collectors = [
        ("comsats_website", fetch_comsats_website_news),
        ("comsats_sis", fetch_sis_announcements),
    ]

    for source_key, fetch_fn in collectors:
        try:
            items = fetch_fn()
            save_stats = save_news_items(items, notify=notify, db_path=db_path)
            _update_source_status(
                source_key,
                f"OK ({len(items)} fetched, {save_stats['inserted_count']} new)",
                "",
                db_path=db_path,
            )
            results[source_key] = {
                "ok": True,
                "fetched": len(items),
                **save_stats,
                "error": None,
            }
        except Exception as exc:
            err_text = f"{type(exc).__name__}: {exc}"
            _update_source_status(source_key, "Error", err_text, db_path=db_path)
            results[source_key] = {
                "ok": False,
                "fetched": 0,
                "inserted_count": 0,
                "skipped_duplicates": 0,
                "notifications_created": 0,
                "error": err_text,
            }

    fb_status = get_facebook_integration_status()
    if fb_status["configured"]:
        try:
            fb_items = fetch_facebook_page_posts()
            save_stats = save_news_items(fb_items, notify=notify, db_path=db_path)
            _update_source_status(
                "comsats_facebook",
                f"OK via Meta Graph API ({len(fb_items)} fetched, {save_stats['inserted_count']} new)",
                "",
                db_path=db_path,
            )
            results["comsats_facebook"] = {
                "ok": True,
                "fetched": len(fb_items),
                **save_stats,
                "error": None,
            }
        except Exception as exc:
            err_text = f"{type(exc).__name__}: {exc}"
            _update_source_status("comsats_facebook", "Graph API Error", err_text, db_path=db_path)
            results["comsats_facebook"] = {
                "ok": False,
                "fetched": 0,
                "inserted_count": 0,
                "skipped_duplicates": 0,
                "notifications_created": 0,
                "error": err_text,
            }
    else:
        _update_source_status(
            "comsats_facebook",
            "Inactive (No Meta Graph API Token)",
            "",
            db_path=db_path,
        )
        results["comsats_facebook"] = {
            "ok": False,
            "fetched": 0,
            "inserted_count": 0,
            "skipped_duplicates": 0,
            "notifications_created": 0,
            "error": fb_status["reason"],
        }

    return results


def get_news_sources(db_path=None):
    """Return all registered CUI news sources and their latest check status."""
    ensure_default_sources(db_path=db_path)
    return fetch_all("SELECT * FROM cui_news_sources ORDER BY id ASC", db_path=db_path)


def get_news_items(source_key="All", category="All", search_text="", real_only=False, db_path=None):
    """Query saved CUI news and announcements from SQLite with optional filters."""
    ensure_default_sources(db_path=db_path)
    conditions = []
    params = []

    if source_key and source_key != "All":
        conditions.append("source_key = ?")
        params.append(source_key)
    if category and category != "All":
        conditions.append("category = ?")
        params.append(category)
    if real_only:
        conditions.append("is_real_source = 1")
    if search_text and search_text.strip():
        like = f"%{search_text.strip()}%"
        conditions.append("(title LIKE ? OR summary LIKE ?)")
        params.extend([like, like])

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    query = f"SELECT * FROM cui_news_items {where_clause} ORDER BY id DESC"
    return fetch_all(query, tuple(params), db_path=db_path)


def seed_demo_news_items(db_path=None):
    """Insert clearly labeled demonstration-only CUI items (is_real_source=0) for offline preview."""
    demo_items = [
        {
            "source_key": "comsats_website",
            "source_name": "COMSATS Official Website",
            "title": "[Demo] Fall Semester Academic Calendar Preview",
            "category": "Demo Sample",
            "published_date": "Demo Item",
            "summary": "Demonstration placeholder item for offline testing when internet access is unavailable.",
            "url": "https://comsats.edu.pk/",
            "is_real_source": 0,
        },
        {
            "source_key": "comsats_sis",
            "source_name": "COMSATS Islamabad SIS (Public)",
            "title": "[Demo] SIS Public Notice Board Sample",
            "category": "Demo Sample",
            "published_date": "Demo Item",
            "summary": "Demonstration placeholder notice showing how public SIS alerts appear offline.",
            "url": "https://sis.comsats.edu.pk/",
            "is_real_source": 0,
        },
    ]
    return save_news_items(demo_items, notify=False, db_path=db_path)
