"""Unit and UI tests for Stage 5 Hill Climbing, Genetic Algorithm, and Study Planner."""

import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from algorithms.genetic_algorithm import run_genetic_algorithm
from algorithms.hill_climbing import run_hill_climbing
from database.init_db import initialize_database
from services.course_service import get_study_schedule
from services.timetable_service import (
    build_session_variables,
    evaluate_timetable,
    save_timetable_to_db,
)


SUBJECTS = [
    {"name": "Artificial Intelligence", "required_sessions": 2, "priority": "High", "difficulty": "Hard", "max_day_index": 5},
    {"name": "Data Structures", "required_sessions": 2, "priority": "High", "difficulty": "Hard", "max_day_index": 6},
    {"name": "Database Systems", "required_sessions": 1, "priority": "Medium", "difficulty": "Medium", "max_day_index": 6},
    {"name": "Computer Networks", "required_sessions": 1, "priority": "Low", "difficulty": "Easy", "max_day_index": 6},
]


def test_fitness_penalizes_conflicts_and_unavailable_slots():
    """Verify evaluate_timetable scores valid schedules strictly higher than invalid ones."""
    variables = build_session_variables(SUBJECTS[:2])  # 4 sessions
    unavailable = [("Monday", "Morning (09:00 - 10:30)")]

    valid_assign = {
        variables[0]["var_id"]: ("Monday", "Evening (17:00 - 18:30)"),
        variables[1]["var_id"]: ("Tuesday", "Evening (17:00 - 18:30)"),
        variables[2]["var_id"]: ("Wednesday", "Evening (17:00 - 18:30)"),
        variables[3]["var_id"]: ("Thursday", "Evening (17:00 - 18:30)"),
    }
    invalid_assign = {
        variables[0]["var_id"]: ("Monday", "Morning (09:00 - 10:30)"),  # unavailable
        variables[1]["var_id"]: ("Monday", "Morning (09:00 - 10:30)"),  # conflict + unavailable
        variables[2]["var_id"]: ("Tuesday", "Afternoon (14:00 - 15:30)"),
        variables[3]["var_id"]: ("Tuesday", "Afternoon (14:00 - 15:30)"),  # conflict
    }

    valid_score, valid_bd = evaluate_timetable(valid_assign, variables, unavailable_slots=unavailable)
    invalid_score, invalid_bd = evaluate_timetable(invalid_assign, variables, unavailable_slots=unavailable)

    assert valid_bd["is_valid"] is True
    assert invalid_bd["is_valid"] is False
    assert valid_score > invalid_score


def test_all_three_hill_climbing_variants_improve_and_preserve_sessions():
    """Verify Simple, Steepest-Ascent, and Stochastic Hill Climbing improve scores without dropping sessions."""
    unavailable = [("Monday", "Morning (09:00 - 10:30)")]
    expected_session_count = sum(s["required_sessions"] for s in SUBJECTS)

    for variant in ["Simple Hill Climbing", "Steepest-Ascent Hill Climbing", "Stochastic Hill Climbing"]:
        res = run_hill_climbing(SUBJECTS, variant=variant, unavailable_slots=unavailable, seed=7)
        assert len(res["final_assignment"]) == expected_session_count
        assert res["final_score"] >= res["initial_score"]
        assert len(res["score_history"]) >= 1


def test_genetic_algorithm_evolves_valid_timetable():
    """Verify GA improves/maintains fitness across generations and preserves mandatory sessions."""
    unavailable = [("Sunday", "Night (20:00 - 21:30)")]
    res = run_genetic_algorithm(
        SUBJECTS,
        unavailable_slots=unavailable,
        population_size=14,
        generations=25,
        seed=42,
    )

    expected_count = sum(s["required_sessions"] for s in SUBJECTS)
    assert len(res["final_assignment"]) == expected_count
    assert res["is_valid"] is True
    assert len(res["generation_history"]) == 25
    assert res["sample_crossover_demo"] is not None
    initial_best = res["initial_population_table"][0]["Fitness Score"]
    assert res["final_score"] >= initial_best


def test_save_timetable_to_sqlite_persists(tmp_path):
    """Verify saving a generated timetable stores all sessions in SQLite."""
    test_db = tmp_path / "stage5_tt.db"
    initialize_database(db_path=test_db)

    res = run_genetic_algorithm(SUBJECTS, population_size=10, generations=15, seed=11)
    saved_count = save_timetable_to_db(res["final_assignment"], res["variables"], "Genetic Algorithm", db_path=test_db)
    assert saved_count == 6

    rows = get_study_schedule(db_path=test_db)
    assert len(rows) == 6
    assert all(r["method"] == "Genetic Algorithm" for r in rows)


def test_study_planner_ui_renders_without_exceptions():
    """Verify Study Planner page loads all tabs (CSP, HC, GA, Compare) cleanly in AppTest."""
    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception

    radio = at.sidebar.radio[0]
    planner_opt = [opt for opt in radio.options if "Study Planner" in opt][0]
    radio.set_value(planner_opt).run()
    assert not at.exception
    assert len(at.metric) >= 4
