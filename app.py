"""Main Streamlit entry point for CampusMind (Stage 2: Core University Modules)."""

import pandas as pd
import streamlit as st

from database.db import fetch_all
from database.init_db import initialize_database
from pages.campus_navigator import render_campus_navigator_page
from pages.courses import render_courses_page
from pages.dashboard import render_dashboard_page
from pages.document_reader import render_document_reader_page
from pages.notifications import render_notifications_page
from pages.settings import render_settings_page
from services.course_service import get_primary_student
from services.notification_service import get_unread_count
from services.ui_helpers import apply_custom_theme, render_page_header


st.set_page_config(
    page_title="CampusMind - AI University Assistant",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Ensure SQLite tables and starter sample data exist on startup.
initialize_database()
apply_custom_theme()

NAVIGATION_ITEMS = [
    ("Dashboard", "📊"),
    ("My Courses", "📚"),
    ("Smart Document Reader", "📄"),
    ("Campus Navigator", "🗺️"),
    ("Study Planner", "📅"),
    ("University Knowledge Base", "🧠"),
    ("Expert System", "⚖️"),
    ("AI Lab Centre", "🧪"),
    ("Notifications", "🔔"),
    ("Settings", "⚙️"),
]


def render_upcoming_stage_preview(page_name, stage_label, description, table_query=None):
    """Show honest preview for modules scheduled in upcoming stages."""
    render_page_header(page_name, f"{stage_label} — Scheduled Module")
    st.info(
        f"**{page_name}** is scheduled for **{stage_label}**. "
        f"Stage 2 focuses on Dashboard, My Courses, Notifications, and Settings.\n\n"
        f"**Planned functionality:** {description}"
    )

    if table_query:
        rows = fetch_all(table_query)
        st.subheader("Starter Sample Records Stored in SQLite")
        if rows:
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        else:
            st.caption("No records in this table yet.")


def main():
    """Render sidebar navigation and route to the selected CampusMind page."""
    unread_count = get_unread_count()
    student = get_primary_student()

    with st.sidebar:
        st.markdown("## 🎓 CampusMind")
        st.caption("AI University Assistant (CSC462)")
        st.markdown("---")

        labels = []
        for name, icon in NAVIGATION_ITEMS:
            if name == "Notifications" and unread_count > 0:
                labels.append(f"{icon}  {name} ({unread_count})")
            else:
                labels.append(f"{icon}  {name}")

        selected_label = st.radio("Navigation", labels, label_visibility="collapsed")
        selected_page = selected_label.split("  ", 1)[1].split(" (")[0]

        st.markdown("---")
        if student:
            st.caption(f"**{student['name']}**")
            st.caption(f"{student['registration_number']} • Sem {student['semester']}")
        st.caption("Build Status: Stage 4 (Campus Navigator & Search AI)")

    if selected_page == "Dashboard":
        render_dashboard_page()
    elif selected_page == "My Courses":
        render_courses_page()
    elif selected_page == "Smart Document Reader":
        render_document_reader_page()
    elif selected_page == "Campus Navigator":
        render_campus_navigator_page()
    elif selected_page == "Notifications":
        render_notifications_page()
    elif selected_page == "Settings":
        render_settings_page()
    elif selected_page == "Study Planner":
        render_upcoming_stage_preview(
            "Study Planner",
            "Stage 5",
            "Weekly study timetable generation and optimization using CSP, Hill Climbing, and Genetic Algorithm.",
            "SELECT subject_name, day_of_week, time_slot, duration_hours, priority FROM study_sessions",
        )
    elif selected_page == "University Knowledge Base":
        render_upcoming_stage_preview(
            "University Knowledge Base",
            "Stage 6",
            "Real SWI-Prolog queries over university facts, prerequisites, eligibility, and First-Order Logic.",
        )
    elif selected_page == "Expert System":
        render_upcoming_stage_preview(
            "Academic Expert System",
            "Stage 6",
            "Rule-based academic guidance with Forward Chaining, Backward Chaining, and explanations.",
            "SELECT rule_name, rule_type, condition_text, conclusion_text, threshold_value FROM knowledge_base_records",
        )
    elif selected_page == "AI Lab Centre":
        render_upcoming_stage_preview(
            "AI Lab Centre",
            "Stages 4–7",
            "Dedicated viva & lab demonstration tabs for Python basics, Search, Optimization, Prolog, Expert System, and Agent.",
        )


if __name__ == "__main__":
    main()
