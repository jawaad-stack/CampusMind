"""Unit and UI integration tests for Stage 7 Intelligent Agent and AI Lab Centre."""

import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.init_db import initialize_database
from pages.ai_lab_centre import LAB_TOPICS
from services.course_service import add_assignment, get_all_courses_summary, update_course
from services.document_service import save_document_and_info
from services.monitoring_agent import initialize_agent_baseline, run_monitoring_cycle
from services.notification_service import get_notifications


def test_monitoring_agent_detects_new_assignment_and_avoids_duplicates(tmp_path):
    """Scenario H: Adding a new assignment triggers an agent notification once without duplicates."""
    test_db = tmp_path / "stage7_agent.db"
    initialize_database(db_path=test_db)

    # First baseline check
    initialize_agent_baseline(db_path=test_db)

    courses = get_all_courses_summary(db_path=test_db)
    ai_course = [c for c in courses if c["course_name"] == "Artificial Intelligence"][0]

    # Add a brand new assignment
    ok, _ = add_assignment(
        ai_course["id"],
        "Agent Detected Project",
        "Build intelligent monitoring cycle.",
        "2026-12-30",
        priority="High",
        db_path=test_db,
    )
    assert ok is True

    report1 = run_monitoring_cycle(db_path=test_db)
    assert report1["analyzed"]["new_assignments_found"] == 1
    assert len(report1["actions_taken"]) == 1
    assert report1["actions_taken"][0]["type"] == "New assignment"

    notifs = get_notifications(category="New assignment", db_path=test_db)
    assert any("Agent Detected Project" in n["title"] for n in notifs)

    # Running again immediately without changes must not duplicate the alert
    report2 = run_monitoring_cycle(db_path=test_db)
    assert report2["analyzed"]["new_assignments_found"] == 0
    assert report2["actions_taken"] == []


def test_monitoring_agent_detects_attendance_drop_and_confirmed_ocr_doc(tmp_path):
    """Agent detects newly dropped attendance below threshold and confirmed OCR deadlines."""
    test_db = tmp_path / "stage7_agent_changes.db"
    initialize_database(db_path=test_db)
    initialize_agent_baseline(db_path=test_db)

    courses = get_all_courses_summary(db_path=test_db)
    ds_course = [c for c in courses if c["course_name"] == "Data Structures"][0]

    # Drop Data Structures attendance below 75% (e.g., 10 / 20 = 50%)
    ok, _ = update_course(
        ds_course["id"],
        ds_course["course_code"],
        ds_course["course_name"],
        ds_course["instructor_name"],
        ds_course["credit_hours"],
        ds_course["department"],
        ds_course["semester"],
        20,
        10,
        db_path=test_db,
    )
    assert ok is True

    # Add a confirmed OCR document notice
    save_document_and_info(
        filename="exam_notice.png",
        file_type="PNG",
        raw_text="Data Structures exam on 30 December 2026.",
        course_name="Data Structures",
        info_type="Examination",
        title="Final Exam Notice",
        detected_date="30 December 2026",
        summary="Exam scheduled.",
        is_confirmed=True,
        db_path=test_db,
    )

    report = run_monitoring_cycle(db_path=test_db)
    assert report["analyzed"]["new_low_attendance_found"] == 1
    assert report["analyzed"]["new_confirmed_docs_found"] == 1
    assert len(report["actions_taken"]) == 2


def test_ai_lab_centre_loads_and_executes_topics():
    """Verify AI Lab Centre lists all 14 topics and executes selected labs without errors."""
    assert len(LAB_TOPICS) == 14

    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception

    radio = at.sidebar.radio[0]
    lab_opt = [o for o in radio.options if "AI Lab Centre" in o][0]
    radio.set_value(lab_opt).run()
    assert not at.exception

    # Run Lab 1 (Python Fundamentals)
    at.button[0].click().run()
    assert not at.exception
    assert len(at.success) >= 1

    # Switch through several topics and execute their Run buttons to verify zero UI errors
    for topic in [
        "2. Python Collections",
        "3. Breadth-First Search (BFS)",
        "8. Hill Climbing",
        "10. Constraint Satisfaction Problem (CSP)",
        "11. Introduction to Prolog",
        "13. Expert System",
        "14. Intelligent Agent & First-Order Logic",
    ]:
        at.selectbox(key="ai_lab_topic").set_value(topic).run()
        assert not at.exception, f"Exception in AI Lab topic '{topic}': {at.exception}"
        at.button[-1].click().run()
        assert not at.exception, f"Execution error in AI Lab topic '{topic}': {at.exception}"
