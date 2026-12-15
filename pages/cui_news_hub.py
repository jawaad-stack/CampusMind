"""CUI News & Updates Hub page displaying official COMSATS news, SIS notices, and background monitor controls."""

import pandas as pd
import streamlit as st

from services.cui_news_service import (
    get_facebook_integration_status,
    get_news_items,
    get_news_sources,
    seed_demo_news_items,
)
from services.news_monitor import (
    get_monitor_config,
    run_monitor_cycle,
    set_monitor_config,
)
from services.ui_helpers import render_page_header


def render_cui_news_hub_page():
    """Render the CUI News & Updates Hub with automatic monitoring status, source health, and news feed."""
    render_page_header(
        "CUI News & Updates Hub",
        "Official announcements from COMSATS University Islamabad (Website & Public SIS Portal) with automatic background monitoring.",
    )

    cfg = get_monitor_config()
    all_items = get_news_items()
    real_count = sum(1 for item in all_items if item["is_real_source"] == 1)
    demo_count = sum(1 for item in all_items if item["is_real_source"] == 0)

    # Top KPI summary
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Official Announcements", real_count)
    k2.metric("Demo Samples", demo_count)
    k3.metric("Auto Monitor", "Active" if cfg["enabled"] else "Paused")
    k4.metric("Last Auto Check", cfg["last_run_time"])

    # ------------------------------------------------------------------
    # Section 1: Automatic Monitoring Controls & Source Status
    # ------------------------------------------------------------------
    with st.expander("Monitoring Controls & Source Status", expanded=True):
        c_left, c_right = st.columns([1.2, 1])

        with c_left:
            st.markdown("#### Source Health")
            sources = get_news_sources()
            src_df = pd.DataFrame(sources)[
                ["source_name", "source_url", "source_type", "last_checked_at", "last_status"]
            ]
            src_df.columns = ["Source", "URL", "Collector Type", "Last Checked", "Status"]
            st.dataframe(src_df, width="stretch", hide_index=True)

            if any(s["last_error"] for s in sources):
                for s in sources:
                    if s["last_error"]:
                        st.warning(f"**{s['source_name']} Error:** {s['last_error']}")

        with c_right:
            st.markdown("#### Automatic Background Monitor")
            with st.form("news_monitor_settings_form"):
                enabled_input = st.checkbox("Enable automatic background checks while CampusMind is running", value=cfg["enabled"])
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

            b_col1, b_col2 = st.columns(2)
            with b_col1:
                if st.button("Check Official Sources Now", type="primary", width="stretch"):
                    with st.spinner("Checking comsats.edu.pk and sis.comsats.edu.pk (strict SSL)..."):
                        outcome = run_monitor_cycle(force=True, notify=True)
                    if outcome.get("ran"):
                        res = outcome["results"]
                        total_new = sum(r["inserted_count"] for r in res.values())
                        total_notif = sum(r["notifications_created"] for r in res.values())
                        st.success(
                            f"Sync complete: {total_new} new announcement(s) saved, "
                            f"{total_notif} new notification(s) created."
                        )
                        st.rerun()
                    else:
                        st.info(outcome.get("reason", "Sync skipped."))
            with b_col2:
                if st.button("Load Offline Demo Sample", width="stretch"):
                    stats = seed_demo_news_items()
                    st.info(
                        f"Loaded {stats['inserted_count']} demo sample item(s) "
                        "(tagged as Demonstration Sample, separate from real announcements)."
                    )
                    st.rerun()

        with st.expander("How Automatic Monitoring Works (Open App vs Closed App)"):
            st.markdown(
                """
                - **While CampusMind is open:** `app.py` starts one background daemon thread (`services/news_monitor.py`) that runs independently of whichever page you are viewing. Whenever the configured interval elapses, it checks `comsats.edu.pk` and `sis.comsats.edu.pk`, saves only new announcements (via SHA-256 deduplication), and creates notifications without duplicates.
                - **When CampusMind is closed:** The Streamlit server and its background thread stop when you close the app. To continue automatic checking even when CampusMind is closed, schedule the standalone command below using **Windows Task Scheduler**:
                ```powershell
                E:\\CampusMind\\.venv\\Scripts\\python.exe -m services.news_monitor --once
                ```
                - **Facebook Source (`https://www.facebook.com/cuiofficial`):** Uses the official Meta Graph API only when `META_GRAPH_ACCESS_TOKEN` is configured; unauthorized scraping is never used.
                """
            )

        fb_info = get_facebook_integration_status()
        with st.expander("Facebook Page Integration (`cuiofficial`) — Official Meta Graph API Status"):
            if fb_info["configured"]:
                st.success(fb_info["reason"])
            else:
                st.info(
                    f"{fb_info['reason']}\n\n"
                    "- **Official Page:** [https://www.facebook.com/cuiofficial](https://www.facebook.com/cuiofficial)\n"
                    "- **How to enable if approved:** Set the `META_GRAPH_ACCESS_TOKEN` Windows environment variable "
                    "(never hardcode tokens in code).\n"
                    "- **Student alternative right now:** Take a screenshot of any Facebook announcement and extract its text/deadline using **Smart Document Reader (OCR)**."
                )

    # ------------------------------------------------------------------
    # Section 2: Filterable Announcements Feed
    # ------------------------------------------------------------------
    st.subheader("Announcements & Updates Feed")

    categories = sorted({item["category"] for item in all_items if item.get("category")})
    f1, f2, f3, f4 = st.columns([1.2, 1.1, 1.1, 1.4])
    with f1:
        source_choice = st.selectbox(
            "Source",
            ["All", "comsats_website", "comsats_sis", "comsats_facebook"],
            format_func=lambda k: {
                "All": "All Sources",
                "comsats_website": "COMSATS Official Website",
                "comsats_sis": "COMSATS Islamabad SIS",
                "comsats_facebook": "COMSATS Official Facebook (Graph API)",
            }.get(k, k),
        )
    with f2:
        cat_choice = st.selectbox("Category", ["All"] + categories)
    with f3:
        origin_choice = st.selectbox("Origin", ["All", "Official Collected Only", "Demonstration Only"])
    with f4:
        search_query = st.text_input("Search Title / Summary", placeholder="e.g., scholarship, exam, workshop")

    filtered = get_news_items(
        source_key=source_choice,
        category=cat_choice,
        search_text=search_query,
        real_only=(origin_choice == "Official Collected Only"),
    )
    if origin_choice == "Demonstration Only":
        filtered = [item for item in filtered if item["is_real_source"] == 0]

    st.caption(f"Showing **{len(filtered)}** item(s)")

    if not filtered:
        st.info(
            "No announcements match the current filter (or click **Check Official Sources Now** above to collect live announcements from COMSATS)."
        )
    else:
        for item in filtered:
            is_real = item["is_real_source"] == 1
            origin_badge = "🟢 Official Source" if is_real else "🟡 Demonstration Sample"
            with st.container(border=True):
                st.markdown(
                    f"**{origin_badge}** • `{item['source_name']}` • `{item['category']}` • "
                    f"Date: `{item['published_date'] or 'N/A'}`"
                )
                st.markdown(f"#### {item['title']}")
                if item["summary"] and item["summary"] != item["title"]:
                    st.write(item["summary"])
                if item["url"]:
                    st.markdown(f"[Open Official Link]({item['url']})")
