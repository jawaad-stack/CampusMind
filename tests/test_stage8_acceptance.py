"""End-to-end acceptance tests for Stage 8 verifying Scenarios A-H and clean startup."""

import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from algorithms.astar import astar_search
from algorithms.bfs import bfs_search
from algorithms.csp import solve_csp_timetable
from algorithms.dfs import dfs_search
from algorithms.genetic_algorithm import run_genetic_algorithm
from algorithms.hill_climbing import run_hill_climbing
from algorithms.ids import ids_search
from algorithms.ucs import ucs_search
from database.init_db import initialize_database
from pages.ai_lab_centre import LAB_TOPICS
from prolog.prolog_interface import check_course_eligibility
from services.campus_graph import get_campus_graph, get_campus_positions
from services.course_service import add_assignment, get_all_courses_summary
from services.document_service import parse_academic_text
from services.expert_engine import run_backward_chaining, run_forward_chaining
from services.monitoring_agent import initialize_agent_baseline, run_monitoring_cycle
from services.ocr_service import extract_document_content


def test_all_eight_demonstration_scenarios_end_to_end(tmp_path):
    """Verify Scenarios A through H required by Section 17 work end-to-end."""
    test_db = tmp_path / "clean_install.db"
    initialize_database(db_path=test_db)
    initialize_agent_baseline(db_path=test_db)

    # Scenario A: OCR on scanned sample notice
    notice_path = PROJECT_ROOT / "assets" / "sample_documents" / "sample_assignment_notice.png"
    ocr_res = extract_document_content(notice_path.name, notice_path.read_bytes())
    parsed = parse_academic_text(ocr_res["text"], db_path=test_db)
    assert parsed["course_name"] == "Data Structures"
    assert parsed["info_type"] == "Assignment"

    # Scenario B: Campus Navigation (Main Gate -> Library across all 5 search algorithms)
    graph = get_campus_graph()
    positions = get_campus_positions()
    start, goal = "Gate 1 (Main Gate)", "Junaid Zaidi Library"
    for search_res in [
        bfs_search(graph, start, goal),
        dfs_search(graph, start, goal),
        ids_search(graph, start, goal),
        ucs_search(graph, start, goal),
        astar_search(graph, positions, start, goal),
    ]:
        assert search_res["found"] is True
        assert search_res["path"][0] == start
        assert search_res["path"][-1] == goal

    # Scenario C: Study Planning (CSP)
    subjects = [
        {"name": "Artificial Intelligence", "required_sessions": 2, "priority": "High", "difficulty": "Hard", "max_day_index": 5},
        {"name": "Data Structures", "required_sessions": 2, "priority": "High", "difficulty": "Hard", "max_day_index": 6},
    ]
    csp_res = solve_csp_timetable(subjects)
    assert csp_res["found"] is True
    assert csp_res["breakdown"]["is_valid"] is True

    # Scenario D: Hill Climbing
    hc_res = run_hill_climbing(subjects, variant="Steepest-Ascent Hill Climbing", seed=42)
    assert hc_res["final_score"] >= hc_res["initial_score"]

    # Scenario E: Genetic Algorithm
    ga_res = run_genetic_algorithm(subjects, population_size=10, generations=15, seed=42)
    assert ga_res["is_valid"] is True
    assert len(ga_res["generation_history"]) == 15

    # Scenario F: Prolog eligibility query
    elig = check_course_eligibility("jawad", "machine_learning")
    assert elig["eligible"] is False
    assert "artificial_intelligence" in elig["missing_prerequisites"]

    # Scenario G: Expert System attendance warning + explanation
    facts = {
        "attendance_pct": 65.0,
        "marks_pct": 78.0,
        "days_to_deadline": 10,
        "planned_study_sessions": 2,
        "exam_approaching": True,
        "prerequisites_completed": True,
    }
    fc_res = run_forward_chaining(facts, db_path=test_db)
    assert "attendance_warning" in fc_res["derived_conclusions"]
    assert any("attendance_warning_rule" in r["explanation"] for r in fc_res["recommendations"])
    bc_res = run_backward_chaining("attendance_warning", facts, db_path=test_db)
    assert bc_res["goal_proven"] is True

    # Scenario H: Intelligent Agent detects newly added assignment
    courses = get_all_courses_summary(db_path=test_db)
    add_assignment(courses[0]["id"], "Final Acceptance Task", "Verify agent cycle.", "2026-12-31", db_path=test_db)
    agent_rep = run_monitoring_cycle(db_path=test_db)
    assert agent_rep["analyzed"]["new_assignments_found"] == 1
    assert len(agent_rep["actions_taken"]) == 1


def test_all_14_ai_lab_topics_render_without_error():
    """Verify every single one of the 14 AI Lab Centre topics loads cleanly."""
    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=25)
    at.run()
    assert not at.exception

    radio = at.sidebar.radio[0]
    lab_opt = [o for o in radio.options if "AI Lab Centre" in o][0]
    radio.set_value(lab_opt).run()
    assert not at.exception

    for topic in LAB_TOPICS:
        at.selectbox(key="ai_lab_topic").set_value(topic).run()
        assert not at.exception, f"Error loading AI Lab topic: {topic}"
