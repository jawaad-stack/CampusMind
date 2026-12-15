"""Application settings and configurable academic thresholds page."""

import os

import streamlit as st

from services.course_service import (
    get_all_settings,
    get_primary_student,
    reset_database_to_sample,
    update_setting,
    update_student_profile,
)
from services.ui_helpers import render_page_header


def render_settings_page():
    """Render student profile editor, policy thresholds, SMTP env check, and database reset."""
    render_page_header(
        "Settings & Policies",
        "Configure student profile details and university policy thresholds stored in SQLite.",
    )

    student = get_primary_student()
    settings = get_all_settings()

    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Student Profile")
        if student:
            with st.form("student_profile_form"):
                name = st.text_input("Student Name *", value=student["name"])
                reg_no = st.text_input("Registration Number *", value=student["registration_number"])
                dept = st.text_input("Department *", value=student["department"])
                semester = st.number_input("Semester", min_value=1, max_value=12, value=int(student["semester"]))
                email = st.text_input("Email", value=student["email"] or "")
                if st.form_submit_button("Save Profile", type="primary"):
                    ok, msg = update_student_profile(student["id"], name, reg_no, dept, semester, email)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    with col_right:
        st.subheader("Academic Policy Thresholds")
        min_att = float(settings.get("min_attendance_percentage", {}).get("setting_value", "75"))
        low_marks = float(settings.get("low_marks_threshold", {}).get("setting_value", "60"))
        warn_days = int(float(settings.get("deadline_warning_days", {}).get("setting_value", "5")))
        uni_name = settings.get("university_name", {}).get("setting_value", "CampusMind Sample University")

        with st.form("policy_settings_form"):
            new_uni = st.text_input("Institution Display Name", value=uni_name)
            new_att = st.slider("Minimum Attendance Threshold (%)", min_value=50, max_value=95, value=int(min_att))
            new_marks = st.slider("Low Marks Warning Threshold (%)", min_value=30, max_value=85, value=int(low_marks))
            new_days = st.number_input("Upcoming Deadline Warning Window (Days)", min_value=1, max_value=30, value=warn_days)

            if st.form_submit_button("Save Policy Settings", type="primary"):
                update_setting("university_name", new_uni or "CampusMind Sample University")
                update_setting("min_attendance_percentage", str(new_att))
                update_setting("low_marks_threshold", str(new_marks))
                update_setting("deadline_warning_days", str(new_days))
                st.success("Policy settings updated in SQLite.")
                st.rerun()

    st.divider()
    c_smtp, c_reset = st.columns(2)

    with c_smtp:
        st.subheader("Optional Email Notification Status")
        smtp_host = os.environ.get("CAMPUSMIND_SMTP_HOST")
        smtp_user = os.environ.get("CAMPUSMIND_SMTP_USER")
        if smtp_host and smtp_user:
            st.success(f"SMTP configured via environment variables ({smtp_host}).")
        else:
            st.info(
                "SMTP email alerts are optional and currently disabled. "
                "Set `CAMPUSMIND_SMTP_HOST`, `CAMPUSMIND_SMTP_PORT`, `CAMPUSMIND_SMTP_USER`, "
                "and `CAMPUSMIND_SMTP_PASSWORD` as Windows environment variables to enable them without hardcoding secrets."
            )

    with c_reset:
        st.subheader("Restore Sample Database")
        st.caption("Useful after testing course edits/deletes or demo runs.")
        confirm_reset = st.checkbox("Confirm resetting all tables back to starter sample data")
        if st.button("Reset to Sample Data", disabled=not confirm_reset):
            reset_database_to_sample()
            st.success("Database reset to clean starter sample data.")
            st.rerun()
