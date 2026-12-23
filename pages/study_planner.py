"""Module 4: Intelligent Study Planner using CSP, Hill Climbing, and Genetic Algorithm."""

import pandas as pd
import plotly.express as px
import streamlit as st

from algorithms.csp import solve_csp_timetable
from algorithms.genetic_algorithm import run_genetic_algorithm
from algorithms.hill_climbing import run_hill_climbing
from services.course_service import get_all_courses_summary, get_primary_student
from services.timetable_service import (
    DAYS_OF_WEEK,
    DAY_INDEX,
    TIME_SLOTS,
    assignment_to_rows,
    save_timetable_to_db,
)
from services.ui_helpers import render_page_header


def _default_subjects_df():
    """Load starter subject configuration from enrolled SQLite courses."""
    courses = get_all_courses_summary()
    if not courses:
        return pd.DataFrame(
            [
                {"Subject": "Artificial Intelligence", "Required Sessions": 2, "Priority": "High", "Difficulty": "Hard", "Exam Cutoff": "Sunday"},
                {"Subject": "Data Structures", "Required Sessions": 2, "Priority": "High", "Difficulty": "Hard", "Exam Cutoff": "Sunday"},
            ]
        )

    defaults = []
    for idx, c in enumerate(courses):
        defaults.append(
            {
                "Subject": c["course_name"],
                "Required Sessions": 2 if idx < 3 else 1,
                "Priority": "High" if idx < 2 else ("Medium" if idx < 4 else "Low"),
                "Difficulty": "Hard" if idx < 2 else "Medium",
                "Exam Cutoff": "Friday" if idx == 0 else "Sunday",
            }
        )
    return pd.DataFrame(defaults)


def _df_to_subject_list(df):
    """Convert editable DataFrame into validated subject dictionaries."""
    subjects = []
    for _, row in df.iterrows():
        name = str(row.get("Subject", "")).strip()
        if not name:
            continue
        req = int(row.get("Required Sessions", 1) or 0)
        if req <= 0:
            continue
        cutoff_day = str(row.get("Exam Cutoff", "Sunday"))
        subjects.append(
            {
                "name": name,
                "required_sessions": req,
                "priority": str(row.get("Priority", "Medium")),
                "difficulty": str(row.get("Difficulty", "Medium")),
                "max_day_index": DAY_INDEX.get(cutoff_day, 6),
            }
        )
    return subjects


def _render_timetable_views(assignment, variables, method_name):
    """Display weekly timetable as both a Day x Slot matrix and a sorted session table."""
    rows = assignment_to_rows(assignment, variables, method_name)
    if not rows:
        st.info("No timetable sessions to display.")
        return

    grid = {day: {slot: "—" for slot in TIME_SLOTS} for day in DAYS_OF_WEEK}
    for r in rows:
        label = f"{r['Subject']} (#{r['Session']}, {r['Priority']})"
        existing = grid[r["Day"]][r["Time Slot"]]
        grid[r["Day"]][r["Time Slot"]] = label if existing == "—" else f"{existing} / {label}"

    grid_df = pd.DataFrame(grid).reindex(TIME_SLOTS)
    st.markdown("**Weekly Timetable Grid**")
    st.dataframe(grid_df, width="stretch")

    st.markdown("**Scheduled Sessions List**")
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)


def render_study_planner_page():
    """Render the Study Planner page demonstrating CSP, Hill Climbing, and Genetic Algorithm."""
    render_page_header(
        "Intelligent Study Planner",
        "Generate and optimize weekly study timetables using CSP, Hill Climbing, and Genetic Algorithm.",
    )

    student = get_primary_student()
    student_id = student["id"] if student else 1

    with st.expander("Study Subjects, Availability & Preferences", expanded=True):
        st.caption("Edit subject hours, priorities, difficulty, and exam cutoffs below:")
        edited_df = st.data_editor(
            _default_subjects_df(),
            num_rows="dynamic",
            width="stretch",
            column_config={
                "Subject": st.column_config.TextColumn("Subject", required=True),
                "Required Sessions": st.column_config.NumberColumn("Required Sessions", min_value=1, max_value=6, step=1),
                "Priority": st.column_config.SelectboxColumn("Priority", options=["High", "Medium", "Low"]),
                "Difficulty": st.column_config.SelectboxColumn("Difficulty", options=["Hard", "Medium", "Easy"]),
                "Exam Cutoff": st.column_config.SelectboxColumn("Exam Cutoff Day", options=DAYS_OF_WEEK),
            },
            key="study_subjects_editor",
        )

        c1, c2, c3 = st.columns([1.1, 0.9, 1.5])
        with c1:
            preferred_time = st.selectbox("Preferred Study Time", TIME_SLOTS, index=2)
        with c2:
            max_consecutive = st.slider("Max Consecutive Sessions / Day", min_value=1, max_value=4, value=2)
        with c3:
            all_slot_labels = [f"{d} | {s}" for d in DAYS_OF_WEEK for s in TIME_SLOTS]
            default_unavail = ["Sunday | Night (20:00 - 21:30)", "Friday | Afternoon (14:00 - 15:30)"]
            selected_unavail = st.multiselect(
                "Unavailable Time Slots",
                all_slot_labels,
                default=[u for u in default_unavail if u in all_slot_labels],
            )

    unavailable_slots = [tuple(item.split(" | ", 1)) for item in selected_unavail]
    subjects = _df_to_subject_list(edited_df)

    if not subjects:
        st.warning("Add at least one subject with >= 1 required session above.")
        return

    tab_csp, tab_hc, tab_ga, tab_compare = st.tabs(
        ["1. CSP (Backtracking)", "2. Hill Climbing", "3. Genetic Algorithm", "4. Compare All 3"]
    )

    # ------------------------------------------------------------------
    # Tab 1: Constraint Satisfaction Problem (CSP)
    # ------------------------------------------------------------------
    with tab_csp:
        st.subheader("Constraint Satisfaction Problem (CSP) with AC-3 & Forward Checking")
        use_ac3 = st.checkbox("Enable AC-3 Arc Consistency Propagation before Backtracking (Lab 11)", value=True, key="csp_ac3_toggle")
        csp_res = solve_csp_timetable(
            subjects,
            unavailable_slots=unavailable_slots,
            preferred_time=preferred_time,
            max_consecutive_per_day=max_consecutive,
            use_ac3=use_ac3,
        )
        prop = csp_res.get("propagation_summary", {})

        with st.expander("CSP Problem Formulation (Variables, Domains, Constraints)", expanded=False):
            st.write(f"**Variables ({len(csp_res['variables'])} study sessions):**", [v["var_id"] for v in csp_res["variables"]])
            st.write("**Domains:** `(Day, Time Slot)` pairs remaining after unary constraints.")
            for c_type, rules in csp_res["constraints_summary"].items():
                st.markdown(f"**{c_type}:**")
                for rule in rules:
                    st.markdown(f"- {rule}")
            st.info(
                f"**Constraint Propagation (Lab 11):** Node Consistency pruned **{prop.get('node_consistency_pruned', 0)}** unary-invalid slot(s); "
                f"AC-3 Arc Consistency pruned **{prop.get('ac3_pruned', 0)}** binary-incompatible value(s) before backtracking. "
                "During search, **Forward Checking** removes newly conflicting values from remaining variables' domains and backtracks immediately if any domain empties."
            )

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Valid Solution?", "Yes" if csp_res["found"] else "No")
        m2.metric("Quality Score", csp_res["score"])
        m3.metric("Backtracks", csp_res["backtracks"])
        m4.metric("Time (ms)", csp_res["execution_time_ms"])

        if csp_res["found"]:
            st.success(csp_res["reason"])
            _render_timetable_views(csp_res["assignment"], csp_res["variables"], "CSP")
            if st.button("Save CSP Timetable to Database", key="save_csp_btn", type="primary"):
                saved_count = save_timetable_to_db(csp_res["assignment"], csp_res["variables"], "CSP", student_id=student_id)
                st.success(f"Saved {saved_count} study session(s) to SQLite! They now appear on the Dashboard.")
        else:
            st.error(csp_res["reason"])

        if csp_res["trace_steps"]:
            with st.expander("CSP Backtracking & Forward-Checking Trace"):
                st.dataframe(pd.DataFrame(csp_res["trace_steps"]), width="stretch", hide_index=True)

    # ------------------------------------------------------------------
    # Tab 2: Hill Climbing Optimization
    # ------------------------------------------------------------------
    with tab_hc:
        st.subheader("Hill Climbing Timetable Optimization")
        hc_col1, hc_col2 = st.columns([1.4, 1])
        with hc_col1:
            hc_variant = st.selectbox(
                "Hill Climbing Variant",
                ["Steepest-Ascent Hill Climbing", "Simple Hill Climbing", "Stochastic Hill Climbing"],
            )
        with hc_col2:
            hc_seed = st.number_input("Random Initial Seed", min_value=1, max_value=999, value=42)

        hc_res = run_hill_climbing(
            subjects,
            variant=hc_variant,
            unavailable_slots=unavailable_slots,
            preferred_time=preferred_time,
            max_consecutive_per_day=max_consecutive,
            seed=int(hc_seed),
        )

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Initial Score", hc_res["initial_score"])
        k2.metric("Final Score", hc_res["final_score"], delta=round(hc_res["final_score"] - hc_res["initial_score"], 2))
        k3.metric("Valid Timetable?", "Yes" if hc_res["is_valid"] else "No")
        k4.metric("Local Optimum?", "Yes" if hc_res["reached_local_optimum"] else "No")

        st.info(hc_res["explanation"])

        if hc_res["score_history"]:
            hist_df = pd.DataFrame(hc_res["score_history"])
            fig_hc = px.line(hist_df, x="Iteration", y="Score", markers=True, title=f"{hc_variant} Score Progression")
            fig_hc.update_layout(height=280, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_hc, width="stretch")

        _render_timetable_views(hc_res["final_assignment"], hc_res["variables"], hc_variant)

        if hc_res["is_valid"]:
            if st.button("Save Hill Climbing Timetable to Database", key="save_hc_btn", type="primary"):
                saved_count = save_timetable_to_db(hc_res["final_assignment"], hc_res["variables"], hc_variant, student_id=student_id)
                st.success(f"Saved {saved_count} study session(s) to SQLite!")
        else:
            st.warning("Hill Climbing stopped at a local optimum with remaining hard-constraint penalties (demonstrating why HC is not guaranteed globally optimal). Try another seed or use CSP.")

    # ------------------------------------------------------------------
    # Tab 3: Genetic Algorithm
    # ------------------------------------------------------------------
    with tab_ga:
        st.subheader("Genetic Algorithm (GA) Timetable Evolution")
        g1, g2, g3, g4 = st.columns([1, 1, 1, 1.2])
        pop_size = g1.slider("Population Size", min_value=6, max_value=30, value=14, step=2)
        generations = g2.slider("Generations", min_value=5, max_value=50, value=25, step=5)
        mut_rate = g3.slider("Mutation Rate", min_value=0.05, max_value=0.40, value=0.15, step=0.05)
        selection_label = g4.selectbox(
            "Parent Selection (Lab 10)",
            ["Roulette Wheel (Lab 10)", "Tournament Selection"],
            key="ga_selection_method",
        )
        selection_key = "roulette" if "Roulette" in selection_label else "tournament"

        ga_res = run_genetic_algorithm(
            subjects,
            unavailable_slots=unavailable_slots,
            preferred_time=preferred_time,
            max_consecutive_per_day=max_consecutive,
            population_size=pop_size,
            generations=generations,
            mutation_rate=mut_rate,
            selection_method=selection_key,
        )

        gm1, gm2, gm3, gm4 = st.columns(4)
        initial_best = ga_res["initial_population_table"][0]["Fitness Score"] if ga_res["initial_population_table"] else 0.0
        gm1.metric("Initial Best Fitness", initial_best)
        gm2.metric("Final Best Fitness", ga_res["final_score"], delta=round(ga_res["final_score"] - initial_best, 2))
        gm3.metric("Valid Timetable?", "Yes" if ga_res["is_valid"] else "No")
        gm4.metric("Time (ms)", ga_res["execution_time_ms"])

        if ga_res["generation_history"]:
            ga_df = pd.DataFrame(ga_res["generation_history"])
            fig_ga = px.line(
                ga_df,
                x="Generation",
                y=["Best Fitness", "Average Fitness"],
                markers=True,
                title="Genetic Algorithm Fitness Across Generations",
            )
            fig_ga.update_layout(height=300, margin=dict(l=10, r=10, t=40, b=10), legend_title_text="")
            st.plotly_chart(fig_ga, width="stretch")

        with st.expander("GA Internals: Initial Population, Selection, Crossover & Mutation"):
            st.markdown("**Initial Population (Top 10 Chromosomes)**")
            st.dataframe(pd.DataFrame(ga_res["initial_population_table"]), width="stretch", hide_index=True)

            if ga_res["sample_crossover_demo"]:
                demo = ga_res["sample_crossover_demo"]
                st.markdown(f"**Sample Crossover & Mutation (Generation {demo['generation']}, Cut Point = {demo['crossover_point']})**")
                st.write(f"- Parent 1: `{demo['parent_1_preview']}`")
                st.write(f"- Parent 2: `{demo['parent_2_preview']}`")
                st.write(f"- Offspring (after crossover): `{demo['child_1_preview']}`")
                st.write(f"- Offspring (after mutation): `{demo['mutated_child_1_preview']}`")

            st.markdown("**Generation-by-Generation Log**")
            st.dataframe(pd.DataFrame(ga_res["generation_history"]), width="stretch", hide_index=True)

        _render_timetable_views(ga_res["final_assignment"], ga_res["variables"], "Genetic Algorithm")

        if ga_res["is_valid"]:
            if st.button("Save Genetic Algorithm Timetable to Database", key="save_ga_btn", type="primary"):
                saved_count = save_timetable_to_db(ga_res["final_assignment"], ga_res["variables"], "Genetic Algorithm", student_id=student_id)
                st.success(f"Saved {saved_count} study session(s) to SQLite!")

    # ------------------------------------------------------------------
    # Tab 4: Side-by-Side Comparison
    # ------------------------------------------------------------------
    with tab_compare:
        st.subheader("CSP vs Hill Climbing vs Genetic Algorithm Comparison")
        comp_rows = [
            {
                "Algorithm": "CSP (Backtracking + Forward Checking)",
                "Valid Timetable?": "Yes" if csp_res["found"] else "No",
                "Fitness Score": csp_res["score"] if csp_res["found"] else 0.0,
                "Slot Conflicts": csp_res["breakdown"].get("conflicts", "-") if csp_res["found"] else "-",
                "Preferred Matches": csp_res["breakdown"].get("preferred_matches", "-") if csp_res["found"] else "-",
                "Time (ms)": csp_res["execution_time_ms"],
            },
            {
                "Algorithm": hc_res["algorithm"],
                "Valid Timetable?": "Yes" if hc_res["is_valid"] else "No",
                "Fitness Score": hc_res["final_score"],
                "Slot Conflicts": hc_res["final_breakdown"]["conflicts"],
                "Preferred Matches": hc_res["final_breakdown"]["preferred_matches"],
                "Time (ms)": hc_res["execution_time_ms"],
            },
            {
                "Algorithm": "Genetic Algorithm (GA)",
                "Valid Timetable?": "Yes" if ga_res["is_valid"] else "No",
                "Fitness Score": ga_res["final_score"],
                "Slot Conflicts": ga_res["final_breakdown"]["conflicts"],
                "Preferred Matches": ga_res["final_breakdown"]["preferred_matches"],
                "Time (ms)": ga_res["execution_time_ms"],
            },
        ]
        comp_df = pd.DataFrame(comp_rows)
        st.dataframe(comp_df, width="stretch", hide_index=True)

        fig_comp = px.bar(comp_df, x="Algorithm", y="Fitness Score", color="Algorithm", title="Timetable Quality Score Comparison")
        fig_comp.update_layout(showlegend=False, height=320, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig_comp, width="stretch")
