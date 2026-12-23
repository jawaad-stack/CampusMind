"""Module 9 (Section 16): AI Lab Centre demonstrating all 14 CSC462 AI Lab concepts independently."""

from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from algorithms.astar import astar_search
from algorithms.bfs import bfs_search
from algorithms.csp import solve_csp_timetable, solve_n_queens_csp
from algorithms.dfs import dfs_recursive_search, dfs_search, find_connected_components
from algorithms.genetic_algorithm import run_genetic_algorithm, solve_n_queens_ga
from algorithms.hill_climbing import run_hill_climbing
from algorithms.ids import ids_search
from algorithms.ucs import ucs_search
from pages.campus_navigator import _build_campus_graph_figure
from prolog.prolog_interface import check_course_eligibility, run_prolog_query
from services.campus_graph import CAMPUS_LOCATIONS, get_campus_graph, get_campus_positions
from services.course_service import add_assignment, get_all_courses_summary
from services.expert_engine import BACKWARD_GOALS, run_backward_chaining, run_forward_chaining
from services.monitoring_agent import AGENT_DESIGN, run_monitoring_cycle
from services.timetable_service import assignment_to_rows
from services.ui_helpers import render_page_header


LAB_TOPICS = [
    "1. Python Fundamentals",
    "2. Python Collections",
    "3. Breadth-First Search (BFS)",
    "4. Depth-First Search (DFS)",
    "5. Iterative Deepening Search (IDS)",
    "6. Uniform Cost Search (UCS)",
    "7. A* Search",
    "8. Hill Climbing",
    "9. Genetic Algorithm",
    "10. Constraint Satisfaction Problem (CSP)",
    "11. Introduction to Prolog",
    "12. Complex Knowledge Base",
    "13. Expert System",
    "14. Intelligent Agent & First-Order Logic",
]

DEFAULT_LAB_SUBJECTS = [
    {"name": "Artificial Intelligence", "required_sessions": 2, "priority": "High", "difficulty": "Hard", "max_day_index": 4},
    {"name": "Data Structures", "required_sessions": 2, "priority": "High", "difficulty": "Hard", "max_day_index": 6},
    {"name": "Database Systems", "required_sessions": 1, "priority": "Medium", "difficulty": "Medium", "max_day_index": 6},
]


def _calculate_grade_helper(obtained, total):
    """Sample Python function matching the CSC462 Lab 01 Task 4 grade scale (A–F)."""
    pct = round((obtained / total) * 100.0, 2) if total > 0 else 0.0
    if pct >= 91:
        grade = "A"
    elif pct >= 81:
        grade = "B"
    elif pct >= 71:
        grade = "C"
    elif pct >= 61:
        grade = "D"
    elif pct >= 50:
        grade = "E"
    else:
        grade = "F"
    return pct, grade


def _render_lab_1_python_fundamentals():
    st.subheader("Lab 1: Python Fundamentals")
    st.info(
        "Demonstrates variables, data types (`str`, `int`, `float`, `bool`), basic arithmetic, "
        "conditionals (`if/elif/else`), `for` loops, `while` loops, and custom functions."
    )

    c1, c2, c3, c4 = st.columns(4)
    student_name = c1.text_input("Student Name (str)", value="Jawad Ullah")
    obtained = c2.number_input("Obtained Marks (float)", min_value=0.0, max_value=100.0, value=82.0)
    total = c3.number_input("Total Marks (int)", min_value=1, max_value=100, value=100)
    loop_n = c4.slider("Loop Limit (N)", min_value=1, max_value=10, value=5)

    if st.button("Run Python Fundamentals Demo", type="primary"):
        is_passing = obtained >= (total * 0.5)
        pct, grade = _calculate_grade_helper(obtained, total)

        # Arithmetic operations
        bonus_total = obtained + 5
        remainder = int(obtained) % 10

        # For loop: compute squares of 1..N
        for_squares = [i * i for i in range(1, loop_n + 1)]

        # While loop: sum 1..N
        counter = 1
        while_sum = 0
        while counter <= loop_n:
            while_sum += counter
            counter += 1

        st.success(f"Hello, `{student_name.strip()}`! Score: `{pct}%` -> Grade: `{grade}` (Passing: `{is_passing}`)")
        st.markdown(
            f"""
            **Step-by-Step Output:**
            1. **Data Types:** `student_name` is `{type(student_name).__name__}`, `obtained` is `{type(obtained).__name__}`, `total` is `{type(total).__name__}`, `is_passing` is `{type(is_passing).__name__}`.
            2. **Basic Math:** `obtained + 5 = {bonus_total}`, `int(obtained) % 10 = {remainder}`, `pct = {pct}%`.
            3. **Conditional (`if/elif/else`):** Assigned grade **`{grade}`**.
            4. **`for` loop (`1..{loop_n}` squares):** `{for_squares}`
            5. **`while` loop (sum `1..{loop_n}`):** `{while_sum}`
            """
        )


def _render_lab_2_python_collections():
    st.subheader("Lab 2: Python Collections (List, Tuple, Set, Dictionary)")
    st.info(
        "Demonstrates Lists (mutable ordered sequences), Tuples (immutable records), "
        "Sets (unique items & set operations), and Dictionaries (key-value pairs)."
    )

    new_course = st.text_input("Course to add to sample List", value="Machine Learning")
    remove_course = st.selectbox("Course to remove from List (if present)", ["None", "Computer Networks", "Data Structures"])

    if st.button("Run Python Collections Demo", type="primary"):
        # 1. List
        course_list = ["Artificial Intelligence", "Data Structures", "Computer Networks"]
        if new_course.strip():
            course_list.append(new_course.strip())
        if remove_course != "None" and remove_course in course_list:
            course_list.remove(remove_course)

        # 2. Tuple
        student_tuple = ("Jawad Ullah", "SP25-BSE-022", 4)
        name_val, reg_val, sem_val = student_tuple

        # 3. Set
        enrolled_set = set(course_list)
        lab_set = {"Artificial Intelligence", "Database Systems"}
        common_courses = enrolled_set.intersection(lab_set)
        sym_diff = enrolled_set ^ lab_set

        # 4. Dictionary & Tuple-key Dictionary (Lab 02 Activity 6)
        credits_dict = {course: 3 for course in course_list}
        room_lookup = {
            ("CSC462", "BSE-4A"): "Academic Block 2 - Room 204",
            ("CSC211", "BSE-4A"): "Academic Block 1 - Room 108",
            ("CSC301", "BSE-4A"): "Academic Block 2 - Lab 3",
        }

        # 5. List Slicing & Reversal (Lab 02)
        first_two = course_list[:2]
        reversed_list = course_list[::-1]

        st.success("Executed List, Slicing, Tuple, Set (intersection & symmetric difference), and Dictionary operations!")
        st.markdown(
            f"""
            - **List (indexing `course_list[0]` & slicing):** First=`{course_list[0]}`, Last=`{course_list[-1]}`, Slice `[:2]`=`{first_two}`, Reversed `[::-1]`=`{reversed_list}`
            - **Tuple (unpacked):** Name=`{name_val}`, Reg=`{reg_val}`, Semester=`{sem_val}`
            - **Set (intersection & symmetric difference `A ^ B` with `{lab_set}`):** Common=`{common_courses}`, Symmetric Diff=`{sym_diff}`
            - **Dictionary (`course: credit_hours`):** `{credits_dict}` (Total Credits: `{sum(credits_dict.values())}`)
            - **Tuple-Key Dictionary (Lab 02 Activity 6):** `room_lookup[("CSC462", "BSE-4A")]` = `{room_lookup[("CSC462", "BSE-4A")]}`
            """
        )


def _render_lab_search(algo_key, title, explanation):
    st.subheader(title)
    st.info(explanation)

    locs = list(CAMPUS_LOCATIONS.keys())
    c1, c2 = st.columns(2)
    start = c1.selectbox("Start Location", locs, index=locs.index("Gate 1 (Main Gate)"), key=f"lab_{algo_key}_start")
    goal = c2.selectbox("Goal Location", locs, index=locs.index("Junaid Zaidi Library"), key=f"lab_{algo_key}_goal")

    metric = "euclidean"
    dfs_mode = "Iterative (Stack)"
    if algo_key == "astar":
        metric = st.radio(
            "Heuristic Metric (Lab 07)",
            ["euclidean", "manhattan", "diagonal", "dijkstra"],
            horizontal=True,
            key="lab_astar_metric",
        )
    elif algo_key == "dfs":
        dfs_mode = st.radio(
            "DFS Variant (Lab 04)",
            ["Iterative (Stack)", "Recursive"],
            horizontal=True,
            key="lab_dfs_mode",
        )

    if st.button(f"Run {title}", type="primary", key=f"run_lab_{algo_key}"):
        graph = get_campus_graph()
        positions = get_campus_positions()
        if algo_key == "bfs":
            res = bfs_search(graph, start, goal)
        elif algo_key == "dfs":
            res = dfs_recursive_search(graph, start, goal) if dfs_mode == "Recursive" else dfs_search(graph, start, goal)
        elif algo_key == "ids":
            res = ids_search(graph, start, goal)
        elif algo_key == "ucs":
            res = ucs_search(graph, start, goal)
        else:
            res = astar_search(graph, positions, start, goal, metric=metric)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Found?", "Yes" if res["found"] else "No")
        m2.metric("Hops", res["hops"])
        m3.metric("Cost", res["total_cost"])
        m4.metric("Explored", res["nodes_explored"])

        st.success("Route: " + (" -> ".join(res["path"]) if res["found"] else "Not reachable"))
        st.caption("Visited/Explored Order: " + " -> ".join(res["visited_order"]))

        if algo_key == "bfs" and res.get("node_levels"):
            st.markdown("**BFS Node Levels (Lab 03: `level[child] = level[parent] + 1`)**")
            lvl_df = pd.DataFrame(
                [{"Location": n, "Level": l} for n, l in res["node_levels"].items()]
            ).sort_values(["Level", "Location"])
            st.dataframe(lvl_df, width="stretch", hide_index=True)
        if algo_key == "dfs":
            comp_info = find_connected_components(graph)
            st.info(f"**Connected Components (Lab 04 application):** Found `{comp_info['count']}` component(s) (Fully connected: `{'Yes' if comp_info['is_fully_connected'] else 'No'}`).")
        if algo_key == "ids" and res.get("iterations"):
            st.dataframe(pd.DataFrame(res["iterations"]), width="stretch", hide_index=True)
        if algo_key == "astar" and res.get("node_metrics"):
            st.dataframe(pd.DataFrame(res["node_metrics"]), width="stretch", hide_index=True)

        fig = _build_campus_graph_figure(positions, start, goal, res)
        st.plotly_chart(fig, width="stretch")


def _render_lab_8_hill_climbing():
    st.subheader("Lab 8: Hill Climbing")
    st.info(
        "Improves an initial weekly timetable iteratively by moving to higher-scoring neighbor states. "
        "May stop in a local optimum without guaranteeing a global optimum."
    )
    variant = st.selectbox(
        "Variant",
        ["Steepest-Ascent Hill Climbing", "Simple Hill Climbing", "Stochastic Hill Climbing"],
        key="lab_hc_var",
    )
    if st.button("Run Hill Climbing Demo", type="primary"):
        res = run_hill_climbing(DEFAULT_LAB_SUBJECTS, variant=variant, seed=42)
        c1, c2, c3 = st.columns(3)
        c1.metric("Initial Score", res["initial_score"])
        c2.metric("Final Score", res["final_score"], delta=round(res["final_score"] - res["initial_score"], 2))
        c3.metric("Local Optimum?", "Yes" if res["reached_local_optimum"] else "No")
        st.write(res["explanation"])
        fig = px.line(pd.DataFrame(res["score_history"]), x="Iteration", y="Score", markers=True, title="Score Progression")
        st.plotly_chart(fig, width="stretch")
        st.dataframe(pd.DataFrame(assignment_to_rows(res["final_assignment"], res["variables"], variant)), width="stretch", hide_index=True)


def _render_lab_9_genetic_algorithm():
    st.subheader("Lab 9: Genetic Algorithm (Roulette Wheel & Tournament Selection)")
    st.info(
        "Evolves a population of timetable chromosomes using fitness evaluation, **Roulette Wheel** or "
        "Tournament selection, single-point crossover, mutation, and elitism."
    )
    c1, c2, c3 = st.columns(3)
    pop = c1.slider("Population Size", 6, 24, 12, step=2, key="lab_ga_pop")
    gens = c2.slider("Generations", 5, 35, 20, step=5, key="lab_ga_gen")
    sel_lbl = c3.selectbox("Selection Operator (Lab 10)", ["Roulette Wheel", "Tournament"], key="lab_ga_sel")
    sel_key = "roulette" if "Roulette" in sel_lbl else "tournament"
    if st.button("Run Genetic Algorithm Demo", type="primary"):
        res = run_genetic_algorithm(
            DEFAULT_LAB_SUBJECTS,
            population_size=pop,
            generations=gens,
            selection_method=sel_key,
            seed=42,
        )
        st.metric("Final Best Fitness", res["final_score"])
        fig = px.line(
            pd.DataFrame(res["generation_history"]),
            x="Generation",
            y=["Best Fitness", "Average Fitness"],
            markers=True,
            title=f"GA Fitness Across Generations ({sel_lbl})",
        )
        st.plotly_chart(fig, width="stretch")
        st.dataframe(pd.DataFrame(assignment_to_rows(res["final_assignment"], res["variables"], "GA")), width="stretch", hide_index=True)

    with st.expander("Classic Lab 10 Graded Task: 8-Queens Problem via Genetic Algorithm"):
        if st.button("Solve 8-Queens with GA (Roulette Wheel)", key="lab_8q_ga_btn"):
            q_res = solve_n_queens_ga(n=8, population_size=60, generations=250, seed=42)
            st.write(f"**Solved?** `{q_res['solved']}` | **Generations:** `{q_res['generations_run']}` | **Conflicts:** `{q_res['conflicts']}` | **Chromosome (col → row):** `{q_res['chromosome']}`")
            if q_res["chromosome"]:
                board = [["Q" if q_res["chromosome"][c] == r else "." for c in range(8)] for r in range(8)]
                st.code("\n".join(" ".join(row) for row in board))


def _render_lab_10_csp():
    st.subheader("Lab 10: Constraint Satisfaction Problem (CSP + AC-3)")
    st.info(
        "Assigns study session variables to (Day, Time Slot) domains using **Node Consistency**, "
        "**Arc Consistency (AC-3)**, Backtracking with MRV ordering, and **Forward Checking**."
    )
    max_consec = st.slider("Max Consecutive Sessions / Day", 1, 3, 2, key="lab_csp_consec")
    if st.button("Run CSP Backtracking Solver", type="primary"):
        res = solve_csp_timetable(DEFAULT_LAB_SUBJECTS, max_consecutive_per_day=max_consec, use_ac3=True)
        prop = res.get("propagation_summary", {})
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Solved?", "Yes" if res["found"] else "No")
        c2.metric("Score", res["score"])
        c3.metric("Node/AC-3 Pruned", f"{prop.get('node_consistency_pruned', 0)}/{prop.get('ac3_pruned', 0)}")
        c4.metric("Backtracks", res["backtracks"])
        if res["found"]:
            st.success(res["reason"])
            st.dataframe(pd.DataFrame(assignment_to_rows(res["assignment"], res["variables"], "CSP")), width="stretch", hide_index=True)
            st.markdown("**Forward Checking Trace (First Steps)**")
            st.dataframe(pd.DataFrame(res["trace_steps"][:15]), width="stretch", hide_index=True)
        else:
            st.error(res["reason"])

    with st.expander("Classic Lab 11 Graded Task: 4-Queens Problem via CSP"):
        if st.button("Solve 4-Queens as CSP", key="lab_4q_csp_btn"):
            q_res = solve_n_queens_csp(n=4)
            st.write(f"**Solved?** `{q_res['found']}` | **Backtracks:** `{q_res['backtracks']}` | **Assignment (col → row):** `{q_res['assignment']}`")
            if q_res["found"]:
                board = [["Q" if q_res["assignment"][c] == r else "." for c in range(4)] for r in range(4)]
                st.code("\n".join(" ".join(row) for row in board))


def _render_lab_11_intro_prolog():
    st.subheader("Lab 11: Introduction to Prolog (SWI-Prolog)")
    st.info("Executes basic facts and single-rule queries on `prolog/university_kb.pl` using SWI-Prolog.")
    q_choice = st.selectbox(
        "Sample Prolog Query",
        [
            "student(jawad)",
            "teaches(dr_ayesha_khan, Course)",
            "enrolled(jawad, Course)",
            "offered_by(computer_science, Course)",
        ],
    )
    if st.button("Run Basic Prolog Query", type="primary"):
        res = run_prolog_query(q_choice)
        st.code(f"?- {res['query']}", language="prolog")
        if res["success"]:
            st.success(f"SWI-Prolog succeeded ({res['count']} solution(s)).")
            if res["results"]:
                st.dataframe(pd.DataFrame(res["results"]), width="stretch", hide_index=True)
            else:
                st.write("**Result:** `true`")
        else:
            st.warning("Result: `false`")


def _render_lab_12_complex_kb():
    st.subheader("Lab 12: Complex Knowledge Base (Recursion, Conjunction & Eligibility)")
    st.info("Demonstrates recursive prerequisite chains (`depends_on/2`), negation-as-failure, and eligibility inference in SWI-Prolog.")
    c1, c2 = st.columns(2)
    stud = c1.selectbox("Student", ["jawad", "ayesha", "ali", "zainab"], key="lab12_stud")
    course = c2.selectbox("Course", ["machine_learning", "artificial_intelligence", "database_systems"], key="lab12_course")
    if st.button("Check Eligibility & Recursive Chain", type="primary"):
        elig = check_course_eligibility(stud, course)
        chain = run_prolog_query(f"depends_on({course}, Prereq)")
        if elig["eligible"]:
            st.success(f"`{stud}` is ELIGIBLE for `{course}`.")
        elif elig["already_completed"]:
            st.info(f"`{stud}` already completed `{course}`.")
        else:
            st.error(f"`{stud}` is NOT eligible for `{course}`. Missing: `{elig['missing_prerequisites']}`.")
        st.markdown(f"**Recursive Prerequisites (`depends_on({course}, Prereq)`)**")
        st.dataframe(pd.DataFrame(chain["results"]), width="stretch", hide_index=True)


    with st.expander("Lab 13/14 Prolog Extensions (Multi-hop, Arithmetic & Study Advisor)"):
        ext_q = st.selectbox(
            "Select Extension Query",
            [
                f"classmate({stud}, Peer, Course)",
                "semester_standing(4, Status)",
                "total_credits_list([artificial_intelligence, database_systems, software_engineering_core], Total)",
                "study_package_advice(5, 3, Plan)",
            ],
            key="lab12_ext_q",
        )
        if st.button("Run Lab 13/14 Prolog Query", key="lab12_ext_btn"):
            ext_res = run_prolog_query(ext_q)
            st.code(f"?- {ext_res['query']}", language="prolog")
            if ext_res["success"] and ext_res["results"]:
                st.dataframe(pd.DataFrame(ext_res["results"]), width="stretch", hide_index=True)
            elif ext_res["success"]:
                st.write("**Result:** `true`")
            else:
                st.warning("Result: `false`")


def _render_lab_13_expert_system():
    st.subheader("Lab 13: Academic Expert System (Forward & Backward Chaining)")
    st.info("Applies IF-THEN academic rules to student facts and explains every derived conclusion.")
    c1, c2, c3 = st.columns(3)
    att = c1.slider("Attendance (%)", 0, 100, 65, key="lab13_att")
    marks = c2.slider("Marks (%)", 0, 100, 52, key="lab13_marks")
    days = c3.number_input("Days to Deadline", 0, 30, 3, key="lab13_days")
    method = st.radio("Inference Method", ["Forward Chaining", "Backward Chaining"], horizontal=True)
    goal_key = st.selectbox("Hypothesis (for Backward Chaining)", list(BACKWARD_GOALS.keys()), disabled=(method == "Forward Chaining"))

    if st.button("Run Expert System", type="primary"):
        facts = {
            "attendance_pct": float(att),
            "marks_pct": float(marks),
            "days_to_deadline": int(days),
            "planned_study_sessions": 1,
            "exam_approaching": True,
            "prerequisites_completed": True,
        }
        if method == "Forward Chaining":
            res = run_forward_chaining(facts)
            st.write("**Derived Conclusions:**", res["derived_conclusions"] or ["None"])
            st.dataframe(pd.DataFrame(res["trace"]), width="stretch", hide_index=True)
        else:
            res = run_backward_chaining(goal_key, facts)
            if res["goal_proven"]:
                st.warning(res["explanation"])
            else:
                st.success(res["explanation"])
            st.dataframe(pd.DataFrame(res["proof_trace"]), width="stretch", hide_index=True)


def _render_lab_14_agent_and_fol():
    st.subheader("Lab 14: Intelligent Agent & First-Order Logic")
    st.info(
        "Demonstrates the Observe -> Analyze -> Decide -> Act Intelligent Monitoring Agent "
        "alongside First-Order Logic inference in SWI-Prolog."
    )

    st.markdown("#### Part A: Intelligent Monitoring Agent (Scenario H)")
    st.table(pd.DataFrame([{"Component": k, "Description": v} for k, v in AGENT_DESIGN.items()]))

    with st.expander("Quick Test (Scenario H): Add a Sample Assignment Then Run Agent"):
        courses = get_all_courses_summary()
        if courses:
            c_map = {f"{c['course_code']} - {c['course_name']}": c["id"] for c in courses}
            chosen_c = st.selectbox("Course", list(c_map.keys()), key="lab14_course")
            asg_title = st.text_input("New Assignment Title", value="Lab 14 Agent Demo Assignment", key="lab14_title")
            if st.button("Add Assignment to Database", key="lab14_add_asg"):
                ok, msg = add_assignment(c_map[chosen_c], asg_title, "Added from AI Lab Centre demo", date(2026, 12, 29))
                if ok:
                    st.success(msg + " Now click 'Run Monitoring Agent Cycle' below!")

    if st.button("Run Monitoring Agent Cycle", type="primary", key="lab14_run_agent"):
        rep = run_monitoring_cycle()
        st.write("**1. Observe:**", rep["observed"])
        st.write("**2. Analyze:**", rep["analyzed"])
        st.write("**3. Decide:**", rep["decided"])
        if rep["actions_taken"]:
            st.success("4. Act — Created notification(s) in SQLite!")
            st.dataframe(pd.DataFrame(rep["actions_taken"]), width="stretch", hide_index=True)
        else:
            st.info("4. Act — No new notifications needed.")

    st.divider()
    st.markdown("#### Part B: First-Order Logic (FOL) in SWI-Prolog")
    fol_stud = st.selectbox("Student", ["jawad", "ayesha", "ali"], key="lab14_fol_stud")
    if st.button("Run FOL Disjunction Query", key="lab14_run_fol"):
        q = f"academic_relationship({fol_stud}, Course)"
        res = run_prolog_query(q)
        st.code(f"?- {res['query']}", language="prolog")
        st.caption("Rule: `academic_relationship(S, C) :- enrolled(S, C) ; completed(S, C).`")
        st.dataframe(pd.DataFrame(res["results"]), width="stretch", hide_index=True)


def render_ai_lab_centre_page():
    """Render the AI Lab Centre covering all 14 CSC462 AI lab topics."""
    render_page_header(
        "AI Lab Centre (CSC462 Demonstration Hub)",
        "Independently test and explain all 14 Artificial Intelligence Lab Manual concepts.",
    )

    selected_topic = st.selectbox("Select AI Lab Topic (1 – 14)", LAB_TOPICS, key="ai_lab_topic")
    st.markdown("---")

    if selected_topic == LAB_TOPICS[0]:
        _render_lab_1_python_fundamentals()
    elif selected_topic == LAB_TOPICS[1]:
        _render_lab_2_python_collections()
    elif selected_topic == LAB_TOPICS[2]:
        _render_lab_search("bfs", "Lab 3: Breadth-First Search (BFS)", "Queue-based level-order search; finds fewest edges in unweighted graphs.")
    elif selected_topic == LAB_TOPICS[3]:
        _render_lab_search("dfs", "Lab 4: Depth-First Search (DFS)", "Stack-based deep exploration; explores one branch completely before backtracking.")
    elif selected_topic == LAB_TOPICS[4]:
        _render_lab_search("ids", "Lab 5: Iterative Deepening Search (IDS)", "Repeats depth-limited DFS from depth 0 upwards until destination is found.")
    elif selected_topic == LAB_TOPICS[5]:
        _render_lab_search("ucs", "Lab 6: Uniform Cost Search (UCS)", "Priority-queue search expanding the lowest cumulative cost path first.")
    elif selected_topic == LAB_TOPICS[6]:
        _render_lab_search("astar", "Lab 7: A* Search", "Informed search minimizing f(n) = g(n) + h(n) with admissible heuristic.")
    elif selected_topic == LAB_TOPICS[7]:
        _render_lab_8_hill_climbing()
    elif selected_topic == LAB_TOPICS[8]:
        _render_lab_9_genetic_algorithm()
    elif selected_topic == LAB_TOPICS[9]:
        _render_lab_10_csp()
    elif selected_topic == LAB_TOPICS[10]:
        _render_lab_11_intro_prolog()
    elif selected_topic == LAB_TOPICS[11]:
        _render_lab_12_complex_kb()
    elif selected_topic == LAB_TOPICS[12]:
        _render_lab_13_expert_system()
    elif selected_topic == LAB_TOPICS[13]:
        _render_lab_14_agent_and_fol()
