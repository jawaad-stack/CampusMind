"""Module 7: Rule-Based Academic Expert System page."""

import pandas as pd
import streamlit as st

from services.course_service import get_all_courses_summary, get_setting_value
from services.expert_engine import (
    BACKWARD_GOALS,
    add_kb_rule,
    collect_live_facts_for_course,
    get_kb_rules,
    run_backward_chaining,
    run_forward_chaining,
    update_kb_rule,
)
from services.ui_helpers import render_page_header


def render_expert_system_page():
    """Render the rule-based Academic Expert System with Forward/Backward Chaining and Knowledge Acquisition."""
    render_page_header(
        "Academic Expert System",
        "Rule-based academic advisory system with Forward Chaining, Backward Chaining, Knowledge Acquisition, and Explanations.",
    )

    min_att = float(get_setting_value("min_attendance_percentage", "75"))
    low_marks = float(get_setting_value("low_marks_threshold", "60"))
    warn_days = int(float(get_setting_value("deadline_warning_days", "5")))

    # Input mode selector: Live Student DB vs Interactive Viva Scenario
    mode = st.radio(
        "Fact Source Mode",
        ["Analyze Live SQLite & Prolog Profile", "Interactive What-If / Viva Scenario (Scenario G)"],
        horizontal=True,
    )

    if mode == "Analyze Live SQLite & Prolog Profile":
        courses = get_all_courses_summary()
        course_names = [c["course_name"] for c in courses] if courses else ["Computer Networks"]
        default_idx = course_names.index("Computer Networks") if "Computer Networks" in course_names else 0
        c_sel1, c_sel2 = st.columns(2)
        with c_sel1:
            chosen_course = st.selectbox("Select Enrolled Course", course_names, index=default_idx)
        with c_sel2:
            target_prolog_course = st.selectbox(
                "Target Next Course (checked via SWI-Prolog)",
                ["machine_learning", "artificial_intelligence", "database_systems", "data_structures"],
                index=0,
            )
        facts = collect_live_facts_for_course(
            course_name=chosen_course,
            student_atom="jawad",
            target_course_atom=target_prolog_course,
        )
    else:
        st.caption("Enter custom student metrics below to test any scenario (e.g., low attendance for Scenario G):")
        i1, i2, i3 = st.columns(3)
        att_val = i1.slider("Attendance (%)", min_value=0, max_value=100, value=68)
        marks_val = i2.slider("Average Marks (%)", min_value=0, max_value=100, value=55)
        days_val = i3.number_input("Days Until Next Deadline", min_value=0, max_value=60, value=3)

        i4, i5 = st.columns(2)
        sessions_val = i4.number_input("Planned Study Sessions This Week", min_value=0, max_value=10, value=1)
        prereq_ok = i5.checkbox("All Course Prerequisites Completed?", value=False)
        facts = {
            "course_name": "Custom Scenario",
            "attendance_pct": float(att_val),
            "marks_pct": float(marks_val),
            "days_to_deadline": int(days_val),
            "planned_study_sessions": int(sessions_val),
            "exam_approaching": True,
            "prerequisites_completed": bool(prereq_ok),
            "missing_prerequisites": ["artificial_intelligence"] if not prereq_ok else [],
        }

    # Display working memory (Known Facts)
    f1, f2, f3, f4, f5 = st.columns(5)
    f1.metric("Attendance", f"{facts['attendance_pct']}%", help=f"Policy min: {min_att:.0f}%")
    f2.metric("Avg Marks", f"{facts['marks_pct']}%", help=f"Low threshold: {low_marks:.0f}%")
    f3.metric("Next Deadline", f"{facts['days_to_deadline']} day(s)", help=f"Warn window: <= {warn_days}d")
    f4.metric("Planned Study", f"{facts['planned_study_sessions']} session(s)")
    f5.metric("Prerequisites", "Complete" if facts["prerequisites_completed"] else "Incomplete")

    tab_fc, tab_bc, tab_ka, tab_arch = st.tabs(
        ["Forward Chaining (Data-Driven)", "Backward Chaining (Goal-Driven)", "Knowledge Acquisition", "System Architecture"]
    )

    # ------------------------------------------------------------------
    # Tab 1: Forward Chaining
    # ------------------------------------------------------------------
    with tab_fc:
        st.subheader("Forward Chaining Inference & Recommendations")
        st.caption("Starts from known facts above and fires all matching IF-THEN rules to derive conclusions.")
        fc_res = run_forward_chaining(facts)

        if fc_res["recommendations"]:
            for rec in fc_res["recommendations"]:
                if rec["severity"] == "Warning":
                    st.error(f"**[{rec['conclusion']}]** {rec['message']}")
                else:
                    st.warning(f"**[{rec['conclusion']}]** {rec['message']}")
                st.caption(f"Explanation Module: {rec['explanation']}")
        else:
            st.success("No risk warnings triggered! All observed metrics satisfy current academic thresholds.")

        with st.expander("Forward Chaining Rule Evaluation Trace", expanded=True):
            st.dataframe(pd.DataFrame(fc_res["trace"]), width="stretch", hide_index=True)

    # ------------------------------------------------------------------
    # Tab 2: Backward Chaining
    # ------------------------------------------------------------------
    with tab_bc:
        st.subheader("Backward Chaining (Goal-Driven Verification)")
        st.caption("Starts from a question/hypothesis and checks supporting rules & facts backward.")

        goal_options = {question: key for key, question in BACKWARD_GOALS.items()}
        chosen_question = st.selectbox("Select Hypothesis / Question to Verify", list(goal_options.keys()))
        goal_key = goal_options[chosen_question]

        bc_res = run_backward_chaining(goal_key, facts)
        if bc_res["goal_proven"]:
            st.warning(f"**Conclusion: PROVEN (Yes)** — {bc_res['explanation']}")
        else:
            st.success(f"**Conclusion: NOT PROVEN (No)** — {bc_res['explanation']}")

        st.markdown("**Backward Chaining Proof Trace**")
        st.dataframe(pd.DataFrame(bc_res["proof_trace"]), width="stretch", hide_index=True)

    # ------------------------------------------------------------------
    # Tab 3: Knowledge Acquisition Module
    # ------------------------------------------------------------------
    with tab_ka:
        st.subheader("Knowledge Base & Knowledge Acquisition Module")
        st.caption("View, toggle, or add executable academic IF-THEN rules stored in SQLite.")

        rules = get_kb_rules()
        if rules:
            rules_df = pd.DataFrame(rules)[
                ["id", "rule_name", "condition_text", "conclusion_text", "threshold_value", "is_active"]
            ]
            rules_df["is_active"] = rules_df["is_active"].apply(lambda x: "Active" if x == 1 else "Disabled")
            rules_df.columns = ["ID", "Rule Name", "Condition", "Conclusion / Advice", "Threshold", "Status"]
            st.dataframe(rules_df, width="stretch", hide_index=True)

            with st.expander("Enable / Disable or Adjust Existing Rule Threshold"):
                rule_map = {r["rule_name"]: r for r in rules}
                target_name = st.selectbox("Select Rule", list(rule_map.keys()), key="ka_edit_rule")
                target_rule = rule_map[target_name]
                new_active = st.checkbox("Rule Active", value=bool(target_rule["is_active"]), key="ka_active_cb")
                cur_thresh = float(target_rule["threshold_value"]) if target_rule["threshold_value"] is not None else 0.0
                new_thresh = st.number_input("Threshold Value", value=cur_thresh, step=1.0, key="ka_thresh_num")
                if st.button("Update Rule in Knowledge Base"):
                    update_kb_rule(
                        target_rule["id"],
                        None if target_rule["threshold_value"] is None else new_thresh,
                        new_active,
                    )
                    st.success(f"Updated rule `{target_name}`.")
                    st.rerun()

        st.markdown("#### Add a New Custom Rule")
        with st.form("add_kb_rule_form", clear_on_submit=True):
            r_name = st.text_input("Rule Name *", placeholder="e.g., merit_scholarship_check")
            c_col1, c_col2, c_col3 = st.columns(3)
            fact_choice = c_col1.selectbox(
                "Fact Metric",
                ["attendance_pct", "marks_pct", "days_to_deadline", "planned_study_sessions"],
            )
            op_choice = c_col2.selectbox("Operator", ["<", "<=", ">", ">=", "=="])
            thresh_choice = c_col3.number_input("Threshold", value=85.0, step=1.0)
            r_conclusion = st.text_area(
                "Advice / Conclusion *",
                placeholder="e.g., Student qualifies for high-attendance appreciation.",
            )
            if st.form_submit_button("Add Rule to Knowledge Base", type="primary"):
                cond_str = f"{fact_choice} {op_choice} {thresh_choice}"
                ok, msg = add_kb_rule(r_name, cond_str, r_conclusion, threshold_value=thresh_choice)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    # ------------------------------------------------------------------
    # Tab 4: 5-Component Architecture Explanation
    # ------------------------------------------------------------------
    with tab_arch:
        st.subheader("Expert System Architecture (Lab Manual Alignment)")
        st.markdown(
            """
            1. **Knowledge Base:** Stores IF-THEN academic rules (`knowledge_base_records`) and university thresholds (`app_settings`) in SQLite, plus prerequisite facts in `prolog/university_kb.pl`.
            2. **Inference Engine (`services/expert_engine.py`):** Evaluates rules via **Forward Chaining** (data-driven) and **Backward Chaining** (goal-driven).
            3. **Knowledge Acquisition Module:** Allows adding new IF-THEN rules and toggling/adjusting thresholds in the Knowledge Acquisition tab.
            4. **User Interface:** Lets the student analyze live database records or test custom what-if scenarios.
            5. **Explanation Module:** Explains *why* every recommendation or hypothesis result was produced by showing the exact rule, observed fact values, and threshold.
            """
        )
