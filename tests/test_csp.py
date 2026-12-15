"""Unit tests for Stage 5 Constraint Satisfaction Problem (CSP) study scheduler."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from algorithms.csp import solve_csp_timetable
from services.timetable_service import DAY_INDEX


SAMPLE_SUBJECTS = [
    {"name": "Artificial Intelligence", "required_sessions": 2, "priority": "High", "difficulty": "Hard", "max_day_index": 3},
    {"name": "Data Structures", "required_sessions": 2, "priority": "High", "difficulty": "Hard", "max_day_index": 6},
    {"name": "Database Systems", "required_sessions": 2, "priority": "Medium", "difficulty": "Medium", "max_day_index": 6},
]


def test_csp_finds_valid_conflict_free_timetable():
    """Verify CSP assigns all sessions without slot conflicts and respects exam cutoffs."""
    unavailable = [("Monday", "Morning (09:00 - 10:30)"), ("Tuesday", "Night (20:00 - 21:30)")]
    result = solve_csp_timetable(
        SAMPLE_SUBJECTS,
        unavailable_slots=unavailable,
        max_consecutive_per_day=2,
    )

    assert result["found"] is True
    assert result["breakdown"]["is_valid"] is True
    assert result["breakdown"]["conflicts"] == 0
    assert result["breakdown"]["unavailable_violations"] == 0
    assert result["breakdown"]["deadline_violations"] == 0
    assert len(result["assignment"]) == 6

    # Check no two sessions share the same slot and no unavailable slot is used
    used_slots = list(result["assignment"].values())
    assert len(used_slots) == len(set(used_slots))
    for slot in used_slots:
        assert slot not in unavailable

    # Check AI exam cutoff (max_day_index = 3 -> Mon..Thu)
    for var_id, (day, _slot) in result["assignment"].items():
        if var_id.startswith("Artificial Intelligence"):
            assert DAY_INDEX[day] <= 3


def test_csp_handles_no_solution_when_slots_insufficient():
    """Verify CSP detects unsatisfiable constraints and returns a clear explanation."""
    too_many = [
        {"name": "AI", "required_sessions": 3, "priority": "High", "difficulty": "Hard", "max_day_index": 0},
    ]
    # Only Monday allowed (max_day_index=0) with 2 active slots -> 3 sessions cannot fit!
    result = solve_csp_timetable(
        too_many,
        active_days=["Monday"],
        active_slots=["Morning (09:00 - 10:30)", "Afternoon (14:00 - 15:30)"],
        max_consecutive_per_day=2,
    )

    assert result["found"] is False
    assert result["assignment"] == {}
    assert "Global constraint failed" in result["reason"] or "No valid" in result["reason"]


def test_csp_backtracks_when_consecutive_limit_is_tight():
    """Verify CSP backtracks and still solves or reports accurately under tight consecutive limits."""
    subjects = [
        {"name": "Math", "required_sessions": 2, "priority": "High", "difficulty": "Hard", "max_day_index": 0},
    ]
    # Monday has 3 slots: Morning, Afternoon, Evening. With max_consecutive=1, Morning+Evening works, Morning+Afternoon does not!
    result = solve_csp_timetable(
        subjects,
        active_days=["Monday"],
        active_slots=[
            "Morning (09:00 - 10:30)",
            "Afternoon (14:00 - 15:30)",
            "Evening (17:00 - 18:30)",
        ],
        preferred_time="Morning (09:00 - 10:30)",
        max_consecutive_per_day=1,
    )

    assert result["found"] is True
    assert result["breakdown"]["consecutive_excess"] == 0
    chosen_slots = {slot for (_d, slot) in result["assignment"].values()}
    assert chosen_slots == {"Morning (09:00 - 10:30)", "Evening (17:00 - 18:30)"}
