"""CUI News & Updates Hub: professional university news portal with baseline sync, filters, bookmarks, and source monitoring."""

import pandas as pd
import streamlit as st

from services.cui_news_service import (
    NEWS_CATEGORIES,
    get_facebook_integration_status,
    get_news_items,
    get_news_sources,
    mark_many_news_read,
    mark_news_read,
    seed_demo_news_items,
    toggle_news_bookmark,
)
from services.news_monitor import (
    get_monitor_config,
    run_monitor_cycle,
    set_monitor_config,
)
from services.ui_helpers import render_page_header


def _build_source_status_rows(sources, fb_info):
    """Format accurate per-source monitoring status without claiming unverified success."""
    rows = []
    for src in sources:
        is_fb = src["source_key"] == "comsats_facebook"
        if is_fb and not fb_info["configured"]:
            active_label = "Inactive"
        elif src["is_enabled"] == 1:
            active_label = "Active"
        else:
            active_label = "Inactive"

        perm_label = (
            f"Yes — {src['permission_note']}"
            if src["requires_api_approval"] == 1
            else "No (Public HTTPS)"
        )
        rows.append(
            {
                "Source": src["source_name"],
                "State": active_label,
                "Last Successful Check": src["last_successful_at"] or "Never",
                "Last Discovered Announcement": src["last_discovered_title"] or "None",
                "Last Error": src["last_error"] or "None",
                "API / Permission Required": perm_label,
            }
        )
    return rows


def render_cui_news_hub_page():
    """Render the refined CUI News & Updates Hub portal."""
    render_page_header(
        "CUI News & Updates Hub",
        "Official university announcements from COMSATS University Islamabad with baseline sync, filters, bookmarks, and source monitoring.",
    )

    cfg = get_monitor_config()
    fb_info = get_facebook_integration_status()
    all_items = get_news_items()

    total_count = len(all_items)
    new_count = sum(1 for item in all_items if item["is_new"] == 1)
    unread_count = sum(1 for item in all_items if item["is_read"] == 0)
    bookmarked_count = sum(1 for item in all_items if item["is_bookmarked"] == 1)

    # Top Portal KPIs
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Announcements", total_count)
    k2.metric("New Announcements", new_count)
    k3.metric("Unread Announcements", unread_count)
    k4.metric("Bookmarked", bookmarked_count)

    # ------------------------------------------------------------------
    # Section 1: Source Monitoring Status & Automatic Monitor Controls
    # ------------------------------------------------------------------
    with st.expander("Source Monitoring Status & Automatic Monitor Controls", expanded=False):
        sources = get_news_sources()
        status_rows = _build_source_status_rows(sources, fb_info)
        st.markdown("#### Registered Sources Status")
        st.dataframe(pd.DataFrame(status_rows), width="stretch", hide_index=True)

        c_left, c_right = st.columns([1.2, 1])
        with c_left:
            st.markdown("#### Facebook Integration (`cuiofficial`)")
            if fb_info["configured"]:
                st.success(fb_info["reason"])
            else:
                st.info(
                    f"{fb_info['reason']}\n\n"
                    "- Official Page: [https://www.facebook.com/cuiofficial](https://www.facebook.com/cuiofficial)\n"
                    "- To enable later: set `META_GRAPH_ACCESS_TOKEN` as a Windows environment variable.\n"
                    "- Tip: Screenshot any Facebook notice and extract deadlines with **Smart Document Reader (OCR)**."
                )

            with st.expander("How Automatic Monitoring Works (Open App vs Closed App)"):
                st.markdown(
                    f"""
                    - **Check Frequency:** Configured to check every **{cfg['interval_minutes']} minute(s)** (`Last Auto Check: {cfg['last_run_time']}`).
                    - **Independent of This Page:** While `streamlit run app.py` is running, one background daemon thread (`services/news_monitor.py`) checks sources automatically even while you work on other pages.
                    - **Requires Streamlit Running?:** **Yes** for the in-app daemon thread. When you close Streamlit, that thread stops cleanly, while all previously collected announcements, read states, bookmarks, and baseline tracking remain stored in SQLite (`campusmind.db`).
                    - **Running When App Is Closed (Optional):** Schedule this standalone command via **Windows Task Scheduler**:
                    ```powershell
                    E:\\CampusMind\\.venv\\Scripts\\python.exe -m services.news_monitor --once
                    ```
                    """
                )

        with c_right:
            st.markdown("#### Automatic Monitor Preferences")
            with st.form("news_monitor_settings_form"):
                enabled_input = st.checkbox(
                    "Enable automatic checks while CampusMind is running",
                    value=cfg["enabled"],
                )
                interval_input = st.number_input(
                    "Check Interval (minutes)",
                    min_value=5,
                    max_value=240,
                    value=cfg["interval_minutes"],
                    step=5,
                )
                if st.form_submit_button("Save Monitor Preferences"):
                    set_monitor_config(enabled_input, interval_input)
                    st.success("Monitor settings saved in SQLite.")
                    st.rerun()

            b1, b2 = st.columns(2)
            with b1:
                if st.button("Sync Official Sources Now", type="primary", width="stretch"):
                    with st.spinner("Checking comsats.edu.pk and sis.comsats.edu.pk (strict SSL)..."):
                        outcome = run_monitor_cycle(force=True, notify=True)
                    if outcome.get("ran"):
                        res = outcome["results"]
                        total_new = sum(r["inserted_count"] for r in res.values())
                        total_notif = sum(r["notifications_created"] for r in res.values())
                        st.success(
                            f"Sync complete: {total_new} new item(s) saved, "
                            f"{total_notif} new notification(s) created."
                        )
                        st.rerun()
                    else:
                        st.info(outcome.get("reason", "Sync skipped."))
            with b2:
                if st.button("Load Offline Demo Sample", width="stretch"):
                    stats = seed_demo_news_items()
                    st.info(
                        f"Loaded {stats['inserted_count']} demo item(s) tagged as Demonstration Sample."
                    )
                    st.rerun()

    # ------------------------------------------------------------------
    # Section 2: Latest Updates Highlight
    # ------------------------------------------------------------------
    latest_candidates = [i for i in all_items if i["is_new"] == 1][:3]
    section_title = "Latest Newly Discovered Updates" if latest_candidates else "Latest Collected Updates"
    if not latest_candidates:
        latest_candidates = all_items[:3]

    if latest_candidates:
        with st.expander(section_title, expanded=True):
            for l_item in latest_candidates:
                pub = l_item["published_date"] or "Not specified"
                badge = "🆕 NEW" if l_item["is_new"] == 1 else "📌 Latest"
                st.markdown(
                    f"- **{badge} | [{l_item['category']}] {l_item['title']}** — "
                    f"`{l_item['source_name']}` • Published: `{pub}` • Discovered: `{l_item['discovered_at']}`"
                )

    # ------------------------------------------------------------------
    # Section 3: Search & Portal Filters
    # ------------------------------------------------------------------
    st.subheader("Announcements Portal")

    source_options = ["All"] + [s["source_key"] for s in sources]
    source_labels = {"All": "All Sources", **{s["source_key"]: s["source_name"] for s in sources}}
    departments = ["All"] + sorted({i["department"] for i in all_items if i.get("department")})

    f1, f2, f3, f4 = st.columns([1.4, 1.1, 1.1, 1.1])
    with f1:
        search_query = st.text_input("Search Announcements", placeholder="Search title, summary, or date...")
    with f2:
        cat_choice = st.selectbox("Category", ["All"] + NEWS_CATEGORIES)
    with f3:
        source_choice = st.selectbox(
            "Source",
            source_options,
            format_func=lambda k: source_labels.get(k, k),
        )
    with f4:
        dept_choice = st.selectbox("Department", departments)

    f5, f6, f7, f8 = st.columns([1.0, 1.1, 1.0, 1.2])
    with f5:
        date_window = st.selectbox("Discovery Date", ["All", "Today", "Last 7 Days", "Last 30 Days"])
    with f6:
        origin_choice = st.selectbox("Origin", ["All", "Official Collected Only", "Demonstration Only"])
    with f7:
        unread_only = st.checkbox("Unread Only", value=False)
    with f8:
        bookmarked_only = st.checkbox("Bookmarked Only", value=False)

    filtered = get_news_items(
        source_key=source_choice,
        category=cat_choice,
        department=dept_choice,
        date_window=date_window,
        search_text=search_query,
        real_only=(origin_choice == "Official Collected Only"),
        unread_only=unread_only,
        bookmarked_only=bookmarked_only,
    )
    if origin_choice == "Demonstration Only":
        filtered = [item for item in filtered if item["is_real_source"] == 0]

    # Action bar & Pagination
    act_c1, act_c2, act_c3 = st.columns([1.5, 1, 1])
    with act_c1:
        st.caption(f"Showing **{len(filtered)}** matching announcement(s)")
    with act_c2:
        page_size = st.selectbox("Per Page", [10, 20, 50], index=1, label_visibility="collapsed")
    with act_c3:
        unread_visible_ids = [item["id"] for item in filtered if item["is_read"] == 0]
        if st.button("Mark Visible as Read", disabled=(not unread_visible_ids), width="stretch"):
            mark_many_news_read(unread_visible_ids)
            st.success(f"Marked {len(unread_visible_ids)} announcement(s) as read.")
            st.rerun()

    if not filtered:
        st.info("No announcements match your filters. Click **Sync Official Sources Now** under Source Monitoring Status to fetch announcements.")
        return

    total_pages = max(1, (len(filtered) + page_size - 1) // page_size)
    page_num = 1
    if total_pages > 1:
        page_num = st.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1)
        st.caption(f"Page {page_num} of {total_pages}")

    start_idx = (page_num - 1) * page_size
    page_items = filtered[start_idx : start_idx + page_size]

    # ------------------------------------------------------------------
    # Section 4: Announcement Cards
    # ------------------------------------------------------------------
    for item in page_items:
        is_real = item["is_real_source"] == 1
        origin_badge = "🟢 Official Source" if is_real else "🟡 Demonstration Sample"
        read_badge = "✅ Read" if item["is_read"] == 1 else "🔴 Unread"
        new_badge = " • 🆕 New" if item["is_new"] == 1 else ""
        bookmark_badge = " • ⭐ Bookmarked" if item["is_bookmarked"] == 1 else ""
        pub_display = item["published_date"] if item["published_date"] else "Not specified"

        with st.container(border=True):
            c_main, c_btns = st.columns([4.2, 1.3])
            with c_main:
                st.markdown(
                    f"**{origin_badge}** • `{item['category']}` • `{item['department']}` • "
                    f"{read_badge}{new_badge}{bookmark_badge}"
                )
                st.markdown(f"#### {item['title']}")
                if item["summary"] and item["summary"] != item["title"]:
                    st.write(item["summary"])
                st.caption(
                    f"Source: **{item['source_name']}**  |  "
                    f"Publication Date: `{pub_display}`  |  "
                    f"Discovered: `{item['discovered_at']}`"
                )
                if item["url"]:
                    st.markdown(f"[Open Original Source]({item['url']})")

            with c_btns:
                bm_label = "Remove Bookmark" if item["is_bookmarked"] == 1 else "⭐ Bookmark"
                if st.button(bm_label, key=f"bm_news_{item['id']}", width="stretch"):
                    toggle_news_bookmark(item["id"], is_bookmarked=(item["is_bookmarked"] == 0))
                    st.rerun()

                rd_label = "Mark Unread" if item["is_read"] == 1 else "✓ Mark Read"
                if st.button(rd_label, key=f"rd_news_{item['id']}", width="stretch"):
                    mark_news_read(item["id"], is_read=(item["is_read"] == 0))
                    st.rerun()
