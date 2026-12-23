"""Modules 5 & 6 + FOL: University Knowledge Base powered by real SWI-Prolog."""

import pandas as pd
import streamlit as st

from prolog.prolog_interface import (
    KB_PATH,
    check_course_eligibility,
    run_prolog_query,
)
from services.ui_helpers import render_page_header


STUDENTS = ["jawad", "ayesha", "ali", "zainab"]
COURSES = [
    "programming_fundamentals",
    "object_oriented_programming",
    "discrete_structures",
    "data_structures",
    "database_systems",
    "software_engineering_core",
    "computer_networks",
    "artificial_intelligence",
    "machine_learning",
    "digital_logic_design",
]
DEPARTMENTS = ["computer_science", "software_engineering", "electrical_engineering"]
INSTRUCTORS = [
    "dr_ayesha_khan",
    "prof_bilal_ahmed",
    "dr_sana_tariq",
    "engr_usman_malik",
    "dr_kamran_siddiqui",
    "dr_hamza_raza",
]


def render_knowledge_base_page():
    """Render the SWI-Prolog Knowledge Base, Complex Queries, and First-Order Logic tabs."""
    render_page_header(
        "University Knowledge Base (SWI-Prolog)",
        "Execute real SWI-Prolog queries over university facts, recursive prerequisites, eligibility, and First-Order Logic.",
    )

    tab_predefined, tab_elig, tab_fol, tab_custom = st.tabs(
        [
            "Predefined Queries",
            "Eligibility & Prerequisites",
            "First-Order Logic & Inference",
            "Custom Query & KB File",
        ]
    )

    # ------------------------------------------------------------------
    # Tab 1: Predefined Prolog Queries
    # ------------------------------------------------------------------
    with tab_predefined:
        st.subheader("Run Predefined SWI-Prolog Queries")

        query_templates = {
            "Which courses are offered by a department?": ("department", "offered_by({val}, Course)"),
            "Which students are enrolled in a course?": ("course", "enrolled(Student, {val})"),
            "Who teaches a particular course?": ("course", "teaches(Instructor, {val})"),
            "All courses taught by an instructor?": ("instructor", "teaches({val}, Course)"),
            "All courses a student is eligible to take?": ("student", "eligible_for({val}, Course)"),
            "All instructors teaching a student's enrolled courses?": ("student", "student_instructor({val}, Instructor, Course)"),
            "All direct & indirect (recursive) prerequisites for a course?": ("course", "depends_on({val}, Prerequisite)"),
            "Courses needing academic attention (attendance < 75% OR missing prereq)?": ("student", "needs_academic_attention({val}, Course)"),
            "Classmates sharing a course with a student? (Lab 13 multi-hop)": ("student", "classmate({val}, Peer, Course)"),
            "Peers sharing an instructor with a student? (Lab 13 multi-hop)": ("student", "shared_instructor({val}, Peer, Instructor)"),
            "Semester standing via arithmetic `is` (Lab 13 constant+variable)?": ("static", "semester_standing(4, Status)"),
            "Total credits of a course list via recursive arithmetic (Lab 13)?": ("static", "total_credits_list([artificial_intelligence, database_systems, software_engineering_core], Total)"),
            "Prolog study plan advisor (Lab 14 checkpackage style)?": ("static", "study_package_advice(5, 3, Plan)"),
        }

        chosen_question = st.selectbox("Select a question", list(query_templates.keys()))
        param_kind, template = query_templates[chosen_question]

        if param_kind == "static":
            param_val = ""
        elif param_kind == "department":
            param_val = st.selectbox("Select Department", DEPARTMENTS)
        elif param_kind == "course":
            param_val = st.selectbox("Select Course", COURSES, index=COURSES.index("artificial_intelligence"))
        elif param_kind == "instructor":
            param_val = st.selectbox("Select Instructor", INSTRUCTORS)
        else:
            param_val = st.selectbox("Select Student", STUDENTS)

        prolog_query = template if param_kind == "static" else template.format(val=param_val)
        st.code(f"?- {prolog_query}.", language="prolog")

        try:
            res = run_prolog_query(prolog_query)
            if res["success"]:
                st.success(f"SWI-Prolog returned {res['count']} solution(s).")
                if res["results"]:
                    st.dataframe(pd.DataFrame(res["results"]), width="stretch", hide_index=True)
                else:
                    st.write("**Result:** `true`")
            else:
                st.warning("SWI-Prolog returned `false` (no matching facts/rules found).")
        except Exception as exc:
            st.error(f"SWI-Prolog query error: {exc}")

        with st.expander("How Prolog Derives This Answer (Unification, Backtracking & Modus Ponens)"):
            st.markdown(
                """
                1. **Facts & Rules:** SWI-Prolog loads all facts (`student/1`, `prerequisite/2`, `completed/2`, `enrolled/2`, `teaches/2`) and rules from `prolog/university_kb.pl`.
                2. **Unification:** Capitalized identifiers (`Course`, `Student`, `Instructor`) are Prolog variables that unify (bind) with matching lowercase atoms in the knowledge base.
                3. **Modus Ponens:** If rule `A :- B, C.` holds and both `B` and `C` unify with known facts, Prolog infers `A`.
                4. **Backtracking:** After returning one solution, Prolog automatically backtracks to search for additional matching combinations.
                """
            )

    # ------------------------------------------------------------------
    # Tab 2: Course Eligibility & Prerequisite Checker (Scenario F)
    # ------------------------------------------------------------------
    with tab_elig:
        st.subheader("Course Eligibility & Prerequisite Reasoning")
        c1, c2 = st.columns(2)
        with c1:
            e_student = st.selectbox("Student", STUDENTS, key="elig_student")
        with c2:
            e_course = st.selectbox("Target Course", COURSES, index=COURSES.index("machine_learning"), key="elig_course")

        try:
            elig_info = check_course_eligibility(e_student, e_course)
            completed_q = run_prolog_query(f"completed({e_student}, Course)")
            prereq_q = run_prolog_query(f"depends_on({e_course}, Prereq)")

            st.code(f"?- eligible_for({e_student}, {e_course}).", language="prolog")

            if elig_info["already_completed"]:
                st.info(f"`{e_student}` has **already completed** `{e_course}`.")
            elif elig_info["eligible"]:
                st.success(f"`true` — `{e_student}` is **eligible** to take `{e_course}` (all prerequisites satisfied).")
            else:
                missing = ", ".join(elig_info["missing_prerequisites"]) or "None"
                st.error(
                    f"`false` — `{e_student}` is **not eligible** for `{e_course}`. "
                    f"Missing direct prerequisite(s): `{missing}`."
                )

            col_a, col_b = st.columns(2)
            with col_a:
                st.markdown(f"**Courses Completed by `{e_student}`**")
                if completed_q["results"]:
                    st.dataframe(pd.DataFrame(completed_q["results"]), width="stretch", hide_index=True)
                else:
                    st.caption("None recorded.")
            with col_b:
                st.markdown(f"**Full Prerequisite Chain for `{e_course}` (Recursive `depends_on/2`)**")
                if prereq_q["results"]:
                    st.dataframe(pd.DataFrame(prereq_q["results"]), width="stretch", hide_index=True)
                else:
                    st.caption("No prerequisites required.")
        except Exception as exc:
            st.error(f"SWI-Prolog error: {exc}")

    # ------------------------------------------------------------------
    # Tab 3: First-Order Logic & Inference Demonstration
    # ------------------------------------------------------------------
    with tab_fol:
        st.subheader("First-Order Logic (FOL) & Logical Inference")
        st.markdown(
            """
            | FOL Concept | University Representation in `university_kb.pl` |
            | :--- | :--- |
            | **Objects (Constants)** | `jawad`, `ayesha`, `artificial_intelligence`, `dr_ayesha_khan` |
            | **Predicates** | `student(X)`, `course(C)`, `enrolled(S, C)`, `completed(S, C)` |
            | **Variables** | `Student`, `Course`, `Instructor`, `Prereq` |
            | **Conjunction (AND `,`)** | `student_instructor(S, I, C) :- enrolled(S, C), teaches(I, C).` |
            | **Disjunction (OR `;`)** | `academic_relationship(S, C) :- enrolled(S, C) ; completed(S, C).` |
            | **Universal Rule** | *"Every student enrolled in or who completed a course has an academic relationship with that course."* |
            """
        )

        fol_student = st.selectbox("Select Student for FOL Inference", STUDENTS, key="fol_student")
        fol_query = f"academic_relationship({fol_student}, Course)"
        st.code(f"?- {fol_query}.", language="prolog")
        try:
            fol_res = run_prolog_query(fol_query)
            if fol_res["success"]:
                st.success(f"Derived {fol_res['count']} academic relationship(s) for `{fol_student}` via logical disjunction (OR):")
                st.dataframe(pd.DataFrame(fol_res["results"]), width="stretch", hide_index=True)
            else:
                st.warning("No academic relationships inferred.")
        except Exception as exc:
            st.error(f"FOL query error: {exc}")

    # ------------------------------------------------------------------
    # Tab 4: Custom Prolog Query & Knowledge Base Viewer
    # ------------------------------------------------------------------
    with tab_custom:
        st.subheader("Custom SWI-Prolog Query")
        st.caption("Enter any valid Prolog query against `university_kb.pl` (without a trailing period or with one).")
        custom_q = st.text_input("Prolog Query", value="eligible_for(jawad, Course)")
        if st.button("Execute Prolog Query", type="primary"):
            try:
                res = run_prolog_query(custom_q)
                if res["success"]:
                    st.success(f"Query succeeded ({res['count']} result(s)).")
                    if res["results"]:
                        st.dataframe(pd.DataFrame(res["results"]), width="stretch", hide_index=True)
                    else:
                        st.write("**Result:** `true`")
                else:
                    st.warning("Query returned `false`.")
            except Exception as exc:
                st.error(f"Prolog error: {exc}")

        with st.expander("View `prolog/university_kb.pl` Source"):
            st.code(KB_PATH.read_text(encoding="utf-8"), language="prolog")
