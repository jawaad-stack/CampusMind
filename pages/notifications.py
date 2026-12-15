"""Module 8: Notifications and academic reminders page."""

import streamlit as st

from services.monitoring_agent import AGENT_DESIGN, run_monitoring_cycle
from services.notification_service import (
    NOTIFICATION_CATEGORIES,
    create_notification,
    delete_notification,
    delete_read_notifications,
    get_notifications,
    get_unread_count,
    mark_all_notifications_read,
    mark_notification_read,
)
from services.ui_helpers import render_page_header


def render_notifications_page():
    """Render monitoring agent trigger, notification filters, list, read/delete actions, and creator."""
    render_page_header(
        "Notifications & Reminders",
        "View, filter, mark as read, and generate academic alerts with the Intelligent Monitoring Agent.",
    )

    # Intelligent Academic Monitoring Agent Panel
    with st.expander("Intelligent Academic Monitoring Agent (Observe -> Analyze -> Decide -> Act)", expanded=False):
        st.caption(
            f"**Goal:** {AGENT_DESIGN['Goal']}  \n"
            "*Note: Monitors your local CampusMind SQLite database (no external portal scraping).*"
        )
        if st.button("Run Monitoring Agent Now", type="primary", key="notif_run_agent"):
            report = run_monitoring_cycle()
            st.session_state["last_agent_report"] = report
            if report["actions_taken"]:
                st.success(f"Agent detected {len(report['actions_taken'])} new event(s) and created alert(s)!")
                st.rerun()
            else:
                st.info(report["decided"])

        if st.session_state.get("last_agent_report"):
            rep = st.session_state["last_agent_report"]
            st.caption(
                f"Last cycle — Observed: {rep['observed']['total_assignments']} assignments, "
                f"{rep['observed']['low_attendance_courses']} low-attendance course(s) | "
                f"Decision: {rep['decided']}"
            )

    unread = get_unread_count()

    # Filters and bulk actions
    col_f1, col_f2, col_b1, col_b2 = st.columns([1.4, 1.0, 1.0, 1.0])
    with col_f1:
        selected_category = st.selectbox("Filter by Category", ["All"] + NOTIFICATION_CATEGORIES)
    with col_f2:
        selected_status = st.selectbox("Status", ["All", "Unread", "Read"])
    with col_b1:
        st.write("")
        st.write("")
        if st.button("Mark All as Read", disabled=(unread == 0), width="stretch"):
            mark_all_notifications_read()
            st.success("All notifications marked as read.")
            st.rerun()
    with col_b2:
        st.write("")
        st.write("")
        if st.button("Clear Read Alerts", width="stretch"):
            delete_read_notifications()
            st.success("Read notifications cleared.")
            st.rerun()

    notifications = get_notifications(category=selected_category, read_filter=selected_status)
    st.caption(f"Showing **{len(notifications)}** notification(s) • **{unread}** unread total")

    if not notifications:
        st.info("No notifications match the selected filter.")
    else:
        for item in notifications:
            is_unread = item["is_read"] == 0
            status_label = "🔴 UNREAD" if is_unread else "✅ READ"
            with st.container(border=True):
                c_main, c_actions = st.columns([4, 1.4])
                with c_main:
                    st.markdown(f"**{status_label} • [{item['category']}] {item['title']}**")
                    st.write(item["message"])
                    st.caption(f"Source: {item['source']}  |  Time: {item['created_at']}")
                with c_actions:
                    toggle_label = "Mark Read" if is_unread else "Mark Unread"
                    if st.button(toggle_label, key=f"read_btn_{item['id']}", width="stretch"):
                        mark_notification_read(item["id"], is_read=is_unread)
                        st.rerun()
                    if st.button("Delete", key=f"del_notif_{item['id']}", width="stretch"):
                        delete_notification(item["id"])
                        st.rerun()

    st.divider()
    with st.expander("Create Sample Notification (for Testing / Demo)"):
        with st.form("create_notif_form", clear_on_submit=True):
            cat = st.selectbox("Category", NOTIFICATION_CATEGORIES)
            title = st.text_input("Title *", placeholder="e.g., AI Quiz Announced")
            msg = st.text_area("Message *", placeholder="e.g., Quiz 2 will be held next Monday.")
            if st.form_submit_button("Add Notification", type="primary"):
                ok, feedback, _ = create_notification(cat, title, msg, source="Manual Test")
                if ok:
                    st.success(feedback)
                    st.rerun()
                else:
                    st.error(feedback)
