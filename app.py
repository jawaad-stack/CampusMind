"""Main Streamlit entry point for CampusMind - AI-Powered University Assistant."""

import os

import streamlit as st

from database.init_db import initialize_database
from pages.ai_lab_centre import render_ai_lab_centre_page
from pages.campus_navigator import render_campus_navigator_page
from pages.courses import render_courses_page
from pages.cui_news_hub import render_cui_news_hub_page
from pages.dashboard import render_dashboard_page
from pages.document_reader import render_document_reader_page
from pages.expert_system import render_expert_system_page
from pages.knowledge_base import render_knowledge_base_page
from pages.notifications import render_notifications_page
from pages.settings import render_settings_page
from pages.study_planner import render_study_planner_page
from services.course_service import get_primary_student
from services.cui_news_service import migrate_existing_news_baseline
from services.news_monitor import start_background_news_monitor
from services.notification_service import get_unread_count
from services.ui_helpers import apply_custom_theme


st.set_page_config(
    page_title="CampusMind - AI University Assistant",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Auto-create SQLite tables and sample data on a clean install.
initialize_database()
migrate_existing_news_baseline()
apply_custom_theme()


@st.cache_resource
def _init_background_monitor():
    """Start the independent CUI News & Updates background thread once per server process."""
    if not os.environ.get("PYTEST_CURRENT_TEST"):
        return start_background_news_monitor()
    return None


_init_background_monitor()

NAVIGATION_ITEMS = [
    ("Dashboard", "📊"),
    ("My Courses", "📚"),
    ("CUI News & Updates", "📰"),
    ("Smart Document Reader", "📄"),
    ("Campus Navigator", "🗺️"),
    ("Study Planner", "📅"),
    ("University Knowledge Base", "🧠"),
    ("Expert System", "⚖️"),
    ("AI Lab Centre", "🧪"),
    ("Notifications", "🔔"),
    ("Settings", "⚙️"),
]

PAGE_HANDLERS = {
    "Dashboard": render_dashboard_page,
    "My Courses": render_courses_page,
    "CUI News & Updates": render_cui_news_hub_page,
    "Smart Document Reader": render_document_reader_page,
    "Campus Navigator": render_campus_navigator_page,
    "Study Planner": render_study_planner_page,
    "University Knowledge Base": render_knowledge_base_page,
    "Expert System": render_expert_system_page,
    "AI Lab Centre": render_ai_lab_centre_page,
    "Notifications": render_notifications_page,
    "Settings": render_settings_page,
}


def main():
    """Render sidebar navigation and route to the active CampusMind module."""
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

        selected_label = st.radio("Navigation", labels, label_visibility="collapsed", key="campusmind_nav")
        selected_page = selected_label.split("  ", 1)[1].split(" (")[0]

        st.markdown("---")
        if student:
            st.caption(f"**{student['name']}**")
            st.caption(f"{student['registration_number']} • Sem {student['semester']}")
        st.caption("COMSATS Islamabad (CUI) • v1.0")

    PAGE_HANDLERS[selected_page]()


if __name__ == "__main__":
    main()
