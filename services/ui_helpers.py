"""Shared UI styling and helper components for CampusMind."""

import streamlit as st


CUSTOM_CSS = """
<style>
/* Main app background */
.stApp {
    background-color: #F4F6FA;
}

/* Dark navy sidebar styling */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0B1F3A 0%, #102A4C 100%);
    color: #F8FAFC;
}

section[data-testid="stSidebar"] * {
    color: #E2E8F0;
}

section[data-testid="stSidebar"] .stRadio label {
    padding: 0.35rem 0.5rem;
    border-radius: 8px;
}

/* Header banner */
.campus-header {
    background: linear-gradient(135deg, #0B1F3A 0%, #1E3A8A 100%);
    color: #FFFFFF;
    padding: 1.35rem 1.6rem;
    border-radius: 12px;
    margin-bottom: 1.2rem;
    box-shadow: 0 4px 12px rgba(11, 31, 58, 0.12);
}

.campus-header h1 {
    margin: 0;
    font-size: 1.7rem;
    font-weight: 700;
    color: #FFFFFF;
}

.campus-header p {
    margin: 0.35rem 0 0 0;
    color: #CBD5E1;
    font-size: 0.95rem;
}

/* Clean card container */
.cm-card {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 1.1rem 1.25rem;
    margin-bottom: 1rem;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
}

.cm-badge-green {
    display: inline-block;
    background-color: #DCFCE7;
    color: #166534;
    padding: 0.2rem 0.6rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
}

.cm-badge-blue {
    display: inline-block;
    background-color: #DBEAFE;
    color: #1E40AF;
    padding: 0.2rem 0.6rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
}
</style>
"""


def apply_custom_theme():
    """Inject CampusMind CSS styling into the current Streamlit page."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_page_header(title, subtitle):
    """Render a consistent academic header banner at the top of a page."""
    st.markdown(
        f"""
        <div class="campus-header">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
