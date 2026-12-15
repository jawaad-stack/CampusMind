"""Unit and UI integration tests for Stage 6 SWI-Prolog KB and Academic Expert System."""

import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.init_db import initialize_database
from prolog.prolog_interface import check_course_eligibility, run_prolog_query
from services.course_service import update_setting
from services.expert_engine import (
    add_kb_rule,
    collect_live_facts_for_course,
    run_backward_chaining,
    run_forward_chaining,
)


def test_prolog_ground_facts_true_and_false():
    """Verify real SWI-Prolog queries return True for valid facts and False otherwise."""
    res_true = run_prolog_query("student(jawad)")
    assert res_true["success"] is True
    assert res_true["is_ground"] is True

    res_false = run_prolog_query("student(nonexistent_student)")
    assert res_false["success"] is False


def test_prolog_rules_recursion_and_complex_queries():
    """Verify eligibility rules, recursive depends_on, conjunction, and disjunction in Prolog."""
    # Ayesha completed artificial_intelligence, so she is eligible for machine_learning
    ayesha_elig = check_course_eligibility("ayesha", "machine_learning")
    assert ayesha_elig["eligible"] is True
    assert ayesha_elig["missing_prerequisites"] == []

    # Jawad has not completed artificial_intelligence yet, so he is ineligible for machine_learning
    jawad_elig = check_course_eligibility("jawad", "machine_learning")
    assert jawad_elig["eligible"] is False
    assert "artificial_intelligence" in jawad_elig["missing_prerequisites"]

    # Recursive prerequisite dependency chain: machine_learning -> AI -> data_structures -> OOP -> PF
    rec_res = run_prolog_query("depends_on(machine_learning, programming_fundamentals)")
    assert rec_res["success"] is True

    # Complex variable query (conjunction)
    inst_res = run_prolog_query("student_instructor(jawad, Instructor, Course)")
    assert inst_res["success"] is True
    assert any(r["Course"] == "artificial_intelligence" and r["Instructor"] == "dr_ayesha_khan" for r in inst_res["results"])

    # First-Order Logic disjunction query
    fol_res = run_prolog_query("academic_relationship(jawad, Course)")
    courses_related = {r["Course"] for r in fol_res["results"]}
    assert "artificial_intelligence" in courses_related  # enrolled
    assert "data_structures" in courses_related  # completed


def test_expert_system_forward_and_backward_chaining(tmp_path):
    """Verify Forward Chaining, Backward Chaining, composite rules, and configurable thresholds."""
    test_db = tmp_path / "stage6_expert.db"
    initialize_database(db_path=test_db)

    risky_facts = {
        "attendance_pct": 68.0,
        "marks_pct": 52.0,
        "days_to_deadline": 2,
        "planned_study_sessions": 1,
        "exam_approaching": True,
        "prerequisites_completed": False,
        "missing_prerequisites": ["artificial_intelligence"],
    }

    fc = run_forward_chaining(risky_facts, db_path=test_db)
    assert "attendance_warning" in fc["derived_conclusions"]
    assert "low_performance_review" in fc["derived_conclusions"]
    assert "urgent_assignment" in fc["derived_conclusions"]
    assert "exam_prep_needed" in fc["derived_conclusions"]
    assert "course_ineligible" in fc["derived_conclusions"]
    assert "high_academic_risk" in fc["derived_conclusions"]
    assert len(fc["recommendations"]) == 6

    # Backward chaining should prove high_academic_risk via subgoals
    bc_proven = run_backward_chaining("high_academic_risk", risky_facts, db_path=test_db)
    assert bc_proven["goal_proven"] is True
    assert len(bc_proven["proof_trace"]) >= 3

    # With healthy facts, attendance_warning and high_academic_risk must NOT be proven
    healthy_facts = {
        "attendance_pct": 92.0,
        "marks_pct": 88.0,
        "days_to_deadline": 15,
        "planned_study_sessions": 3,
        "exam_approaching": True,
        "prerequisites_completed": True,
    }
    bc_safe = run_backward_chaining("high_academic_risk", healthy_facts, db_path=test_db)
    assert bc_safe["goal_proven"] is False

    # Configurable threshold test: raise attendance threshold to 95 -> 92% now triggers warning!
    update_setting("min_attendance_percentage", "95", db_path=test_db)
    bc_strict = run_backward_chaining("attendance_warning", healthy_facts, db_path=test_db)
    assert bc_strict["goal_proven"] is True


def test_knowledge_acquisition_custom_rule_executes(tmp_path):
    """Verify a rule added through Knowledge Acquisition actually executes in Forward Chaining."""
    test_db = tmp_path / "stage6_ka.db"
    initialize_database(db_path=test_db)

    ok, _ = add_kb_rule(
        "honor_roll_attendance",
        "attendance_pct >= 90",
        "Excellent attendance! Eligible for attendance appreciation.",
        threshold_value=90.0,
        db_path=test_db,
    )
    assert ok is True

    facts = collect_live_facts_for_course("Artificial Intelligence", db_path=test_db)
    fc = run_forward_chaining(facts, db_path=test_db)
    assert "honor_roll_attendance" in fc["derived_conclusions"]


def test_stage6_pages_render_without_exceptions():
    """Verify University Knowledge Base and Expert System render cleanly in Streamlit AppTest."""
    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception

    radio = at.sidebar.radio[0]
    for target in ["University Knowledge Base", "Expert System"]:
        opt = [o for o in radio.options if target in o][0]
        radio.set_value(opt).run()
        assert not at.exception, f"Exception on {target}: {at.exception}"
