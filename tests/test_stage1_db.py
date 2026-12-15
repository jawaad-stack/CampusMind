"""Unit and integration tests for Stage 1 database and setup."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db import execute_query, fetch_all, fetch_one, get_table_counts
from database.init_db import initialize_database
from database.sample_data import insert_sample_data


def test_initialize_database_creates_tables_and_sample_data(tmp_path):
    """Verify database initializes cleanly with expected sample records."""
    test_db = tmp_path / "test_campusmind.db"

    initialize_database(db_path=test_db)
    counts = get_table_counts(db_path=test_db)

    assert counts["students"] == 1
    assert counts["courses"] == 5
    assert counts["enrollments"] == 5
    assert counts["assignments"] == 5
    assert counts["marks"] == 7
    assert counts["attendance"] == 5
    assert counts["study_sessions"] == 5
    assert counts["notifications"] == 5
    assert counts["knowledge_base_records"] == 4
    assert counts["app_settings"] == 4

    student = fetch_one("SELECT * FROM students WHERE registration_number = ?", ("SP25-BSE-022",), db_path=test_db)
    assert student is not None
    assert student["name"] == "Jawad Ullah"
    assert student["department"] == "Software Engineering"
    assert student["semester"] == 4


def test_sample_data_insertion_is_idempotent(tmp_path):
    """Calling initialize_database twice must not duplicate sample rows."""
    test_db = tmp_path / "test_idempotent.db"

    initialize_database(db_path=test_db)
    inserted_again = insert_sample_data(db_path=test_db)
    counts = get_table_counts(db_path=test_db)

    assert inserted_again is False
    assert counts["students"] == 1
    assert counts["courses"] == 5


def test_basic_crud_persistence(tmp_path):
    """Verify inserting, reading, updating, and deleting a course persists in SQLite."""
    test_db = tmp_path / "test_crud.db"
    initialize_database(db_path=test_db)

    new_id = execute_query(
        "INSERT INTO courses (course_code, course_name, instructor_name, credit_hours) VALUES (?, ?, ?, ?)",
        ("CSC499", "Final Year Project", "Dr. Nadia Hussain", 3),
        db_path=test_db,
    )
    assert new_id > 0

    row = fetch_one("SELECT * FROM courses WHERE course_code = ?", ("CSC499",), db_path=test_db)
    assert row is not None
    assert row["course_name"] == "Final Year Project"

    execute_query("UPDATE courses SET instructor_name = ? WHERE id = ?", ("Dr. Tariq Mehmood", new_id), db_path=test_db)
    updated = fetch_one("SELECT * FROM courses WHERE id = ?", (new_id,), db_path=test_db)
    assert updated["instructor_name"] == "Dr. Tariq Mehmood"

    execute_query("DELETE FROM courses WHERE id = ?", (new_id,), db_path=test_db)
    courses = fetch_all("SELECT * FROM courses WHERE course_code = ?", ("CSC499",), db_path=test_db)
    assert courses == []
