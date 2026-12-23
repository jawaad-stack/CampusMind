"""Module 1: Centralized Student Dashboard page."""

from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

from services.course_service import (
    get_all_courses_summary,
    get_course_assignments,
    get_course_marks,
    get_primary_student,
    get_setting_value,
    get_study_schedule,
)
from services.cui_news_service import get_news_items
from services.notification_service import get_notifications, get_unread_count
from services.ui_helpers import render_page_header


def render_dashboard_page():
    """Render the main academic dashboard using live SQLite records."""
    student = get_primary_student()
    if not student:
        st.error("No student profile found in SQLite. Please reset sample data in Settings.")
        return

    student_id = student["id"]
    min_attendance = float(get_setting_value("min_attendance_percentage", "75"))

    courses = get_all_courses_summary(student_id=student_id)
    assignments = get_course_assignments()
    marks = get_course_marks(student_id=student_id)
    unread_count = get_unread_count()
    recent_notifications = get_notifications()[:5]

    render_page_header(
        f"Welcome back, {student['name']}",
        f"Registration No: {student['registration_number']}  |  "
        f"Department: {student['department']}  |  Semester {student['semester']}",
    )

    # Top KPI row
    pending_assignments = [a for a in assignments if a["status"] != "Submitted"]
    avg_attendance = (
        round(sum(c["attendance_percentage"] for c in courses) / len(courses), 1)
        if courses
        else 0.0
    )
    low_attendance_courses = [
        c for c in courses if c["total_classes"] > 0 and c["attendance_percentage"] < min_attendance
    ]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Enrolled Courses", len(courses))
    col2.metric("Upcoming Assignments", len(pending_assignments))
    col3.metric(
        "Average Attendance",
        f"{avg_attendance}%",
        delta=f"{len(low_attendance_courses)} below {min_attendance:.0f}%" if low_attendance_courses else "All on track",
        delta_color="inverse" if low_attendance_courses else "normal",
    )
    col4.metric("Unread Notifications", unread_count)

    if low_attendance_courses:
        names = ", ".join(f"{c['course_code']} ({c['attendance_percentage']}%)" for c in low_attendance_courses)
        st.warning(f"Attendance Alert: {names} below the {min_attendance:.0f}% threshold.")

    # Row 2: Attendance Overview Chart + Today's Study Schedule
    left_col, right_col = st.columns([1.3, 1])

    with left_col:
        st.subheader("Attendance Overview")
        if courses:
            att_df = pd.DataFrame(courses)[["course_code", "course_name", "attendance_percentage", "attended_classes", "total_classes"]]
            att_df["Status"] = att_df["attendance_percentage"].apply(
                lambda pct: "Warning" if pct < min_attendance else "Satisfactory"
            )
            fig = px.bar(
                att_df,
                x="course_code",
                y="attendance_percentage",
                color="Status",
                text="attendance_percentage",
                hover_data=["course_name", "attended_classes", "total_classes"],
                color_discrete_map={"Satisfactory": "#16A34A", "Warning": "#DC2626"},
                labels={"course_code": "Course", "attendance_percentage": "Attendance (%)"},
            )
            fig.add_hline(
                y=min_attendance,
                line_dash="dash",
                line_color="#1E3A8A",
                annotation_text=f"Required: {min_attendance:.0f}%",
            )
            fig.update_layout(
                yaxis_range=[0, 105],
                height=320,
                margin=dict(l=10, r=10, t=25, b=10),
                legend_title_text="",
            )
            fig.update_traces(texttemplate="%{text}%", textposition="outside")
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("No courses available yet. Add courses in My Courses.")

    with right_col:
        today_name = datetime.now().strftime("%A")
        st.subheader(f"Today's Study Schedule ({today_name})")
        today_sessions = get_study_schedule(day_of_week=today_name, student_id=student_id)
        if today_sessions:
            sched_df = pd.DataFrame(today_sessions)[["subject_name", "time_slot", "duration_hours", "priority"]]
            sched_df.columns = ["Subject", "Time Slot", "Hours", "Priority"]
            st.dataframe(sched_df, width="stretch", hide_index=True)
        else:
            st.info(f"No sessions scheduled specifically for {today_name}. Showing upcoming weekly plan:")
            weekly_sessions = get_study_schedule(student_id=student_id)
            if weekly_sessions:
                sched_df = pd.DataFrame(weekly_sessions)[["day_of_week", "subject_name", "time_slot", "duration_hours"]]
                sched_df.columns = ["Day", "Subject", "Time Slot", "Hours"]
                st.dataframe(sched_df, width="stretch", hide_index=True)

    # Row 3: Upcoming Deadlines & Assignments + Recent Marks
    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("Upcoming Assignments & Deadlines")
        if pending_assignments:
            asg_df = pd.DataFrame(pending_assignments)[["course_code", "title", "due_date", "priority", "status"]]
            asg_df.columns = ["Course", "Assignment", "Due Date", "Priority", "Status"]
            st.dataframe(asg_df, width="stretch", hide_index=True)
        else:
            st.success("All assignments are marked as submitted!")

    with col_b:
        st.subheader("Recent Marks")
        if marks:
            marks_df = pd.DataFrame(marks[:6])[["course_code", "assessment_name", "obtained_marks", "total_marks", "percentage"]]
            marks_df.columns = ["Course", "Assessment", "Obtained", "Total", "Score (%)"]
            st.dataframe(marks_df, width="stretch", hide_index=True)
        else:
            st.info("No marks recorded yet.")

    # Row 4: Recent Notifications
    st.subheader("Recent Notifications")
    if recent_notifications:
        for item in recent_notifications:
            badge = "🔴 Unread" if item["is_read"] == 0 else "✅ Read"
            st.markdown(
                f"**{badge} | [{item['category']}] {item['title']}** — {item['message']} "
                f"*({item['created_at']})*"
            )
    else:
        st.info("No notifications yet.")

    # Row 5: Latest Official CUI News Preview
    st.subheader("Latest CUI News & Updates (Official Sources)")
    official_news = get_news_items(real_only=True)[:3]
    if official_news:
        for n_item in official_news:
            link_part = f" ([Read]({n_item['url']}))" if n_item.get("url") else ""
            st.markdown(
                f"- **🟢 [{n_item['source_name']}] {n_item['title']}** "
                f"• `{n_item['category']}` ({n_item['published_date'] or 'Latest'}){link_part}"
            )
    else:
        st.caption("No official announcements cached yet. Open **CUI News & Updates** or wait for the background monitor.")


if __name__ == "__main__":
    st.switch_page("app.py")
