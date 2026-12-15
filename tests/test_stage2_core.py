"""Unit and UI integration tests for Stage 2 core university modules."""

import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.init_db import initialize_database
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
    reset_database_to_sample,
    update_assignment_status,
    update_course,
    update_setting,
    update_student_profile,
)
from services.notification_service import (
    create_notification,
    delete_notification,
    delete_read_notifications,
    get_notifications,
    get_unread_count,
    mark_all_notifications_read,
    mark_notification_read,
)


def test_course_crud_and_validation(tmp_path):
    """Test adding, editing, deleting courses and input validation in SQLite."""
    test_db = tmp_path / "stage2_courses.db"
    initialize_database(db_path=test_db)

    # Duplicate code should fail
    ok, msg, _ = add_course("csc462", "Dup Course", "Dr. X", 3, db_path=test_db)
    assert ok is False
    assert "already exists" in msg

    # Invalid attendance (> total) should fail
    ok, msg, _ = add_course("CSC499", "Test Course", "Dr. X", 3, total_classes=5, attended_classes=6, db_path=test_db)
    assert ok is False

    # Valid add
    ok, msg, new_id = add_course(
        "CSC415", "Machine Learning", "Dr. Hamza", 3, total_classes=10, attended_classes=8, db_path=test_db
    )
    assert ok is True
    assert new_id is not None

    courses = get_all_courses_summary(db_path=test_db)
    added = [c for c in courses if c["course_code"] == "CSC415"][0]
    assert added["attendance_percentage"] == 80.0
    assert added["missed_classes"] == 2

    # Update course
    ok, _ = update_course(
        new_id, "CSC415", "Applied Machine Learning", "Dr. Hamza", 4, "CS", 5, 10, 9, db_path=test_db
    )
    assert ok is True
    updated = [c for c in get_all_courses_summary(db_path=test_db) if c["id"] == new_id][0]
    assert updated["course_name"] == "Applied Machine Learning"
    assert updated["credit_hours"] == 4
    assert updated["attendance_percentage"] == 90.0

    # Delete course
    ok, _ = delete_course(new_id, db_path=test_db)
    assert ok is True
    assert all(c["id"] != new_id for c in get_all_courses_summary(db_path=test_db))


def test_assignments_and_marks_management(tmp_path):
    """Test adding assignments, toggling completion, and adding validated marks."""
    test_db = tmp_path / "stage2_tasks.db"
    initialize_database(db_path=test_db)
    courses = get_all_courses_summary(db_path=test_db)
    course_id = courses[0]["id"]

    ok, _ = add_assignment(course_id, "Lab 5", "Build minimax game", "2026-12-28", "High", db_path=test_db)
    assert ok is True
    asgs = get_course_assignments(course_id=course_id, db_path=test_db)
    lab5 = [a for a in asgs if a["title"] == "Lab 5"][0]
    assert lab5["status"] == "Pending"

    update_assignment_status(lab5["id"], "Submitted", db_path=test_db)
    asgs_after = get_course_assignments(course_id=course_id, db_path=test_db)
    assert [a for a in asgs_after if a["id"] == lab5["id"]][0]["status"] == "Submitted"

    # Invalid marks (> total) must fail
    ok, _ = add_mark(1, course_id, "Quiz 9", 25, 20, "2026-12-15", db_path=test_db)
    assert ok is False

    # Valid marks
    ok, _ = add_mark(1, course_id, "Quiz 9", 17, 20, "2026-12-15", db_path=test_db)
    assert ok is True
    marks = get_course_marks(course_id=course_id, db_path=test_db)
    assert any(m["assessment_name"] == "Quiz 9" and m["percentage"] == 85.0 for m in marks)


def test_notifications_and_settings_persistence(tmp_path):
    """Test notification filtering, read/delete actions, settings updates, and reset."""
    test_db = tmp_path / "stage2_notif.db"
    initialize_database(db_path=test_db)

    initial_unread = get_unread_count(db_path=test_db)
    assert initial_unread == 4

    ok, _, nid = create_notification("Marks update", "Quiz 2 Graded", "Scored 18/20", source="Test", db_path=test_db)
    assert ok is True
    assert get_unread_count(db_path=test_db) == 5

    filtered = get_notifications(category="Marks update", read_filter="Unread", db_path=test_db)
    assert any(n["id"] == nid for n in filtered)

    mark_notification_read(nid, is_read=True, db_path=test_db)
    assert get_unread_count(db_path=test_db) == 4

    mark_all_notifications_read(db_path=test_db)
    assert get_unread_count(db_path=test_db) == 0

    delete_notification(nid, db_path=test_db)
    assert all(n["id"] != nid for n in get_notifications(db_path=test_db))

    delete_read_notifications(db_path=test_db)
    assert get_notifications(db_path=test_db) == []

    # Update profile & policy settings
    student = get_primary_student(db_path=test_db)
    ok, _ = update_student_profile(
        student["id"], "Jawad Ullah", "SP25-BSE-022", "Software Engineering", 5, "jawad@example.com", db_path=test_db
    )
    assert ok is True
    assert get_primary_student(db_path=test_db)["semester"] == 5

    update_setting("min_attendance_percentage", "80", db_path=test_db)
    assert get_setting_value("min_attendance_percentage", db_path=test_db) == "80"

    # Reset restores sample data cleanly
    reset_database_to_sample(db_path=test_db)
    assert get_primary_student(db_path=test_db)["semester"] == 4
    assert get_setting_value("min_attendance_percentage", db_path=test_db) == "75"
    assert get_unread_count(db_path=test_db) == 4


def test_stage2_pages_render_without_exceptions():
    """Verify Dashboard, My Courses, Notifications, and Settings pages render cleanly in Streamlit."""
    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=15)
    at.run()
    assert not at.exception

    # Check Dashboard metrics
    assert any(m.label == "Enrolled Courses" and str(m.value) == "5" for m in at.metric)

    radio = at.sidebar.radio[0]
    for target_prefix in ["📚  My Courses", "🔔  Notifications", "⚙️  Settings", "📊  Dashboard"]:
        matching = [opt for opt in radio.options if opt.startswith(target_prefix)]
        assert matching, f"Missing sidebar option starting with {target_prefix}"
        radio.set_value(matching[0]).run()
        assert not at.exception, f"Exception on {target_prefix}: {at.exception}"
