"""Module 8/12: Simple Intelligent Academic Monitoring Agent (Observe -> Analyze -> Decide -> Act)."""

import json

from database.db import fetch_all, get_connection
from services.course_service import get_all_courses_summary, get_setting_value
from services.notification_service import create_notification


SNAPSHOT_SETTING_KEY = "agent_last_snapshot"

AGENT_DESIGN = {
    "Agent Type": "Model-Based / Goal-Based Academic Monitoring Agent",
    "Environment": "Local CampusMind SQLite academic database (courses, assignments, attendance, marks, scanned documents).",
    "Percepts": "Current assignment IDs, course attendance percentages, course average marks, and confirmed document notices.",
    "Actions": "Generate categorized notifications in SQLite (New assignment, Attendance warning, Marks update, Important university notice).",
    "Goal": "Detect important academic changes early and alert the student without creating duplicate alerts.",
}


def capture_current_percepts(db_path=None):
    """Observe step: read current academic state from SQLite."""
    assignments = fetch_all(
        """
        SELECT a.id, a.title, a.due_date, a.status, c.course_code, c.course_name
        FROM assignments a
        JOIN courses c ON c.id = a.course_id
        ORDER BY a.id ASC
        """,
        db_path=db_path,
    )
    courses = get_all_courses_summary(db_path=db_path)
    confirmed_docs = fetch_all(
        """
        SELECT d.id, d.filename, e.course_name, e.title, e.detected_date
        FROM documents d
        JOIN extracted_document_info e ON e.document_id = d.id
        WHERE e.is_confirmed = 1
        ORDER BY d.id ASC
        """,
        db_path=db_path,
    )

    min_att = float(get_setting_value("min_attendance_percentage", "75", db_path=db_path))
    low_marks = float(get_setting_value("low_marks_threshold", "60", db_path=db_path))

    low_attendance_courses = [
        {
            "course_id": c["id"],
            "course_code": c["course_code"],
            "course_name": c["course_name"],
            "attendance_percentage": c["attendance_percentage"],
        }
        for c in courses
        if c["total_classes"] > 0 and c["attendance_percentage"] < min_att
    ]

    low_marks_courses = [
        {
            "course_id": c["id"],
            "course_code": c["course_code"],
            "course_name": c["course_name"],
            "average_marks_pct": c["average_marks_pct"],
        }
        for c in courses
        if c["average_marks_pct"] is not None and c["average_marks_pct"] < low_marks
    ]

    return {
        "assignment_ids": [a["id"] for a in assignments],
        "assignments_by_id": {str(a["id"]): a for a in assignments},
        "low_attendance_ids": [c["course_id"] for c in low_attendance_courses],
        "low_attendance_by_id": {str(c["course_id"]): c for c in low_attendance_courses},
        "low_marks_ids": [c["course_id"] for c in low_marks_courses],
        "low_marks_by_id": {str(c["course_id"]): c for c in low_marks_courses},
        "confirmed_doc_ids": [d["id"] for d in confirmed_docs],
        "confirmed_docs_by_id": {str(d["id"]): d for d in confirmed_docs},
        "min_attendance_threshold": min_att,
        "low_marks_threshold": low_marks,
    }


def _save_snapshot(snapshot_data, db_path=None):
    """Persist the agent's observed baseline snapshot inside app_settings."""
    payload = json.dumps(
        {
            "assignment_ids": snapshot_data["assignment_ids"],
            "low_attendance_ids": snapshot_data["low_attendance_ids"],
            "low_marks_ids": snapshot_data["low_marks_ids"],
            "confirmed_doc_ids": snapshot_data["confirmed_doc_ids"],
        }
    )
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO app_settings (setting_key, setting_value, description)
            VALUES (?, ?, ?)
            ON CONFLICT(setting_key) DO UPDATE SET
                setting_value = excluded.setting_value,
                updated_at = CURRENT_TIMESTAMP
            """,
            (SNAPSHOT_SETTING_KEY, payload, "Last academic state snapshot observed by monitoring agent"),
        )
        conn.commit()
    finally:
        conn.close()


def _load_previous_snapshot(db_path=None):
    """Load the previous snapshot JSON from SQLite, or None if not yet initialized."""
    raw = get_setting_value(SNAPSHOT_SETTING_KEY, db_path=db_path)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def initialize_agent_baseline(db_path=None):
    """Record the current database state as the agent's known baseline."""
    current = capture_current_percepts(db_path=db_path)
    _save_snapshot(current, db_path=db_path)
    return current


def run_monitoring_cycle(db_path=None):
    """
    Execute one full Observe -> Analyze -> Decide -> Act cycle of the Intelligent Agent.

    Returns a detailed report dict with stage logs and any generated notifications.
    """
    # 1. OBSERVE
    current = capture_current_percepts(db_path=db_path)
    previous = _load_previous_snapshot(db_path=db_path)

    # Fallback baseline if an older DB file predates Stage 7
    if previous is None:
        previous = {
            "assignment_ids": [aid for aid in current["assignment_ids"] if aid <= 5],
            "low_attendance_ids": current["low_attendance_ids"],
            "low_marks_ids": current["low_marks_ids"],
            "confirmed_doc_ids": [],
        }

    # 2. ANALYZE
    prev_asg_set = set(previous.get("assignment_ids", []))
    prev_att_set = set(previous.get("low_attendance_ids", []))
    prev_marks_set = set(previous.get("low_marks_ids", []))
    prev_doc_set = set(previous.get("confirmed_doc_ids", []))

    new_assignments = [
        current["assignments_by_id"][str(aid)]
        for aid in current["assignment_ids"]
        if aid not in prev_asg_set
    ]
    new_low_att = [
        current["low_attendance_by_id"][str(cid)]
        for cid in current["low_attendance_ids"]
        if cid not in prev_att_set
    ]
    new_low_marks = [
        current["low_marks_by_id"][str(cid)]
        for cid in current["low_marks_ids"]
        if cid not in prev_marks_set
    ]
    new_confirmed_docs = [
        current["confirmed_docs_by_id"][str(did)]
        for did in current["confirmed_doc_ids"]
        if did not in prev_doc_set
    ]

    # 3. DECIDE & 4. ACT
    actions_taken = []

    for asg in new_assignments:
        title = f"New Assignment Detected: {asg['title']}"
        msg = f"{asg['course_code']} ({asg['course_name']}) has a new assignment due on {asg['due_date']}."
        ok, _, nid = create_notification("New assignment", title, msg, source="Monitoring Agent", db_path=db_path)
        if ok:
            actions_taken.append({"type": "New assignment", "notification_id": nid, "title": title, "message": msg})

    for course in new_low_att:
        title = f"Attendance Warning: {course['course_code']}"
        msg = (
            f"Attendance in {course['course_name']} dropped to {course['attendance_percentage']}% "
            f"(below {current['min_attendance_threshold']:.0f}% minimum)."
        )
        ok, _, nid = create_notification("Attendance warning", title, msg, source="Monitoring Agent", db_path=db_path)
        if ok:
            actions_taken.append({"type": "Attendance warning", "notification_id": nid, "title": title, "message": msg})

    for course in new_low_marks:
        title = f"Low Marks Alert: {course['course_code']}"
        msg = (
            f"Average marks in {course['course_name']} are {course['average_marks_pct']}% "
            f"(below {current['low_marks_threshold']:.0f}% threshold)."
        )
        ok, _, nid = create_notification("Marks update", title, msg, source="Monitoring Agent", db_path=db_path)
        if ok:
            actions_taken.append({"type": "Marks update", "notification_id": nid, "title": title, "message": msg})

    for doc in new_confirmed_docs:
        title = f"Confirmed Notice Deadline: {doc['title'] or doc['filename']}"
        msg = (
            f"Confirmed academic notice for {doc['course_name']} "
            f"(date: {doc['detected_date'] or 'N/A'}) from '{doc['filename']}'."
        )
        ok, _, nid = create_notification("Important university notice", title, msg, source="Monitoring Agent", db_path=db_path)
        if ok:
            actions_taken.append({"type": "Important university notice", "notification_id": nid, "title": title, "message": msg})

    # Update stored snapshot for next monitoring cycle (Repeat step)
    _save_snapshot(current, db_path=db_path)

    return {
        "observed": {
            "total_assignments": len(current["assignment_ids"]),
            "low_attendance_courses": len(current["low_attendance_ids"]),
            "low_marks_courses": len(current["low_marks_ids"]),
            "confirmed_documents": len(current["confirmed_doc_ids"]),
        },
        "analyzed": {
            "new_assignments_found": len(new_assignments),
            "new_low_attendance_found": len(new_low_att),
            "new_low_marks_found": len(new_low_marks),
            "new_confirmed_docs_found": len(new_confirmed_docs),
        },
        "decided": f"{len(actions_taken)} important academic change(s) require notification."
        if actions_taken
        else "No new academic changes detected since the previous check.",
        "actions_taken": actions_taken,
    }
