"""Module 1 (Part 2): My Courses management page with full SQLite CRUD."""

from datetime import date

import pandas as pd
import streamlit as st

from services.course_service import (
    add_assignment,
    add_course,
    add_mark,
    delete_course,
    get_all_courses_summary,
    get_course_assignments,
    get_course_marks,
    get_primary_student,
    get_setting_value,
    update_assignment_status,
    update_course,
)
from services.ui_helpers import render_page_header


def render_courses_page():
    """Render course overview, detailed view, add, edit, and delete functionality."""
    render_page_header(
        "My Courses",
        "View course details, assignments, marks, attendance, and manage courses in SQLite.",
    )

    student = get_primary_student()
    student_id = student["id"] if student else 1
    min_attendance = float(get_setting_value("min_attendance_percentage", "75"))

    courses = get_all_courses_summary(student_id=student_id)

    tab_overview, tab_details, tab_add, tab_manage = st.tabs(
        ["All Courses", "Course Details", "Add Course", "Edit / Delete Course"]
    )

    # ------------------------------------------------------------------
    # Tab 1: Overview Table
    # ------------------------------------------------------------------
    with tab_overview:
        st.subheader("Enrolled Courses Summary")
        if courses:
            df = pd.DataFrame(courses)[
                [
                    "course_code",
                    "course_name",
                    "instructor_name",
                    "credit_hours",
                    "pending_assignments",
                    "average_marks_pct",
                    "attendance_percentage",
                    "total_classes",
                    "attended_classes",
                    "missed_classes",
                ]
            ]
            df.columns = [
                "Code",
                "Course Name",
                "Instructor",
                "Credits",
                "Pending Tasks",
                "Avg Marks (%)",
                "Attendance (%)",
                "Total Classes",
                "Attended",
                "Missed",
            ]
            st.dataframe(df, width="stretch", hide_index=True)
        else:
            st.info("No courses found. Use the 'Add Course' tab to create one.")

    # ------------------------------------------------------------------
    # Tab 2: Individual Course Details (Assignments, Marks, Attendance)
    # ------------------------------------------------------------------
    with tab_details:
        if not courses:
            st.info("Add a course first to view its details.")
        else:
            course_map = {f"{c['course_code']} - {c['course_name']}": c for c in courses}
            selected_label = st.selectbox("Select a course to inspect", list(course_map.keys()), key="details_select")
            course = course_map[selected_label]
            course_id = course["id"]

            st.markdown(f"### {course['course_code']}: {course['course_name']}")
            st.caption(
                f"Instructor: **{course['instructor_name']}**  |  "
                f"Credit Hours: **{course['credit_hours']}**  |  "
                f"Department: **{course['department']}**  |  "
                f"Semester: **{course['semester']}**"
            )

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total Classes", course["total_classes"])
            m2.metric("Attended Classes", course["attended_classes"])
            m3.metric("Missed Classes", course["missed_classes"])
            m4.metric("Attendance %", f"{course['attendance_percentage']}%")

            if course["total_classes"] > 0 and course["attendance_percentage"] < min_attendance:
                st.warning(
                    f"Attendance is {course['attendance_percentage']}%, below the {min_attendance:.0f}% minimum."
                )

            col_left, col_right = st.columns(2)

            with col_left:
                st.subheader("Assignments")
                course_assignments = get_course_assignments(course_id=course_id)
                if course_assignments:
                    for asg in course_assignments:
                        c_info, c_btn = st.columns([3, 1.3])
                        with c_info:
                            st.markdown(
                                f"**{asg['title']}** (`{asg['status']}` • Priority: {asg['priority']})  \n"
                                f"Due: `{asg['due_date']}` — {asg['description'] or 'No description'}"
                            )
                        with c_btn:
                            next_status = "Submitted" if asg["status"] != "Submitted" else "Pending"
                            btn_label = "Mark Done" if next_status == "Submitted" else "Reopen"
                            if st.button(btn_label, key=f"asg_toggle_{asg['id']}"):
                                update_assignment_status(asg["id"], next_status)
                                st.rerun()
                else:
                    st.caption("No assignments recorded for this course yet.")

                with st.expander("Add Assignment to This Course"):
                    with st.form(key=f"add_asg_form_{course_id}", clear_on_submit=True):
                        asg_title = st.text_input("Assignment Title")
                        asg_desc = st.text_area("Description", height=70)
                        asg_due = st.date_input("Due Date", value=date(2026, 12, 25))
                        asg_priority = st.selectbox("Priority", ["High", "Medium", "Low"], index=1)
                        if st.form_submit_button("Save Assignment"):
                            ok, msg = add_assignment(course_id, asg_title, asg_desc, asg_due, priority=asg_priority)
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)

            with col_right:
                st.subheader("Marks & Assessments")
                course_marks = get_course_marks(course_id=course_id, student_id=student_id)
                if course_marks:
                    marks_df = pd.DataFrame(course_marks)[
                        ["assessment_name", "obtained_marks", "total_marks", "percentage", "recorded_date"]
                    ]
                    marks_df.columns = ["Assessment", "Obtained", "Total", "Score (%)", "Date"]
                    st.dataframe(marks_df, width="stretch", hide_index=True)
                else:
                    st.caption("No marks recorded for this course yet.")

                with st.expander("Add Marks Entry"):
                    with st.form(key=f"add_mark_form_{course_id}", clear_on_submit=True):
                        assess_name = st.text_input("Assessment Name (e.g., Quiz 2)")
                        c_obt, c_tot = st.columns(2)
                        obtained = c_obt.number_input("Obtained Marks", min_value=0.0, value=15.0, step=0.5)
                        total = c_tot.number_input("Total Marks", min_value=1.0, value=20.0, step=1.0)
                        rec_date = st.date_input("Date", value=date(2026, 12, 15))
                        if st.form_submit_button("Save Marks"):
                            ok, msg = add_mark(student_id, course_id, assess_name, obtained, total, rec_date)
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)

    # ------------------------------------------------------------------
    # Tab 3: Add New Course
    # ------------------------------------------------------------------
    with tab_add:
        st.subheader("Add a New Course")
        with st.form("add_course_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            new_code = c1.text_input("Course Code *", placeholder="e.g., CSC415")
            new_name = c2.text_input("Course Name *", placeholder="e.g., Machine Learning")
            c3, c4 = st.columns(2)
            new_instructor = c3.text_input("Instructor Name *", placeholder="e.g., Dr. Hamza Raza")
            new_credits = c4.number_input("Credit Hours", min_value=1, max_value=6, value=3)
            c5, c6 = st.columns(2)
            new_dept = c5.text_input("Department", value="Computer Science")
            new_sem = c6.number_input("Semester", min_value=1, max_value=12, value=4)
            c7, c8 = st.columns(2)
            new_total_cls = c7.number_input("Total Classes Held", min_value=0, max_value=200, value=10)
            new_attended_cls = c8.number_input("Attended Classes", min_value=0, max_value=200, value=9)

            if st.form_submit_button("Add Course", type="primary"):
                ok, msg, _ = add_course(
                    new_code,
                    new_name,
                    new_instructor,
                    new_credits,
                    department=new_dept,
                    semester=new_sem,
                    total_classes=new_total_cls,
                    attended_classes=new_attended_cls,
                    student_id=student_id,
                )
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    # ------------------------------------------------------------------
    # Tab 4: Edit or Delete Existing Course
    # ------------------------------------------------------------------
    with tab_manage:
        if not courses:
            st.info("No courses available to edit or delete.")
        else:
            manage_map = {f"{c['course_code']} - {c['course_name']}": c for c in courses}
            selected_manage = st.selectbox("Select course to edit or delete", list(manage_map.keys()), key="manage_select")
            target = manage_map[selected_manage]

            st.subheader(f"Edit {target['course_code']}")
            with st.form(f"edit_course_form_{target['id']}"):
                e1, e2 = st.columns(2)
                ed_code = e1.text_input("Course Code *", value=target["course_code"])
                ed_name = e2.text_input("Course Name *", value=target["course_name"])
                e3, e4 = st.columns(2)
                ed_instructor = e3.text_input("Instructor Name *", value=target["instructor_name"])
                ed_credits = e4.number_input("Credit Hours", min_value=1, max_value=6, value=int(target["credit_hours"]))
                e5, e6 = st.columns(2)
                ed_dept = e5.text_input("Department", value=target["department"])
                ed_sem = e6.number_input("Semester", min_value=1, max_value=12, value=int(target["semester"]))
                e7, e8 = st.columns(2)
                ed_total = e7.number_input("Total Classes", min_value=0, max_value=300, value=int(target["total_classes"]))
                ed_attended = e8.number_input("Attended Classes", min_value=0, max_value=300, value=int(target["attended_classes"]))

                if st.form_submit_button("Save Changes", type="primary"):
                    ok, msg = update_course(
                        target["id"],
                        ed_code,
                        ed_name,
                        ed_instructor,
                        ed_credits,
                        ed_dept,
                        ed_sem,
                        ed_total,
                        ed_attended,
                        student_id=student_id,
                    )
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

            st.divider()
            st.subheader("Delete Course")
            confirm_del = st.checkbox(
                f"Confirm permanent deletion of {target['course_code']} ({target['course_name']}) and its linked assignments/marks.",
                key=f"confirm_del_{target['id']}",
            )
            if st.button("Delete Selected Course", disabled=not confirm_del, key=f"del_btn_{target['id']}"):
                ok, msg = delete_course(target["id"])
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
