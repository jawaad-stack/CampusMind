"""Database service functions for student profile, courses, marks, assignments, and attendance."""

from database.db import execute_query, fetch_all, fetch_one, get_connection


def get_primary_student(db_path=None):
    """Return the active sample student record."""
    return fetch_one("SELECT * FROM students ORDER BY id ASC LIMIT 1", db_path=db_path)


def update_student_profile(student_id, name, registration_number, department, semester, email, db_path=None):
    """Validate and update the student profile in SQLite."""
    clean_name = name.strip()
    clean_reg = registration_number.strip()
    clean_dept = department.strip()
    clean_email = email.strip()

    if not clean_name or not clean_reg or not clean_dept:
        return False, "Name, registration number, and department are required."
    if int(semester) < 1 or int(semester) > 12:
        return False, "Semester must be between 1 and 12."

    execute_query(
        """
        UPDATE students
        SET name = ?, registration_number = ?, department = ?, semester = ?, email = ?
        WHERE id = ?
        """,
        (clean_name, clean_reg, clean_dept, int(semester), clean_email, student_id),
        db_path=db_path,
    )
    return True, "Student profile updated successfully."


def get_all_courses_summary(student_id=1, db_path=None):
    """Return all courses with attendance percentage, average marks, and pending assignments count."""
    query = """
        SELECT
            c.id,
            c.course_code,
            c.course_name,
            c.instructor_name,
            c.credit_hours,
            c.department,
            c.semester,
            COALESCE(a.total_classes, 0) AS total_classes,
            COALESCE(a.attended_classes, 0) AS attended_classes,
            COALESCE(a.missed_classes, 0) AS missed_classes,
            CASE
                WHEN COALESCE(a.total_classes, 0) > 0
                THEN ROUND((CAST(a.attended_classes AS REAL) / a.total_classes) * 100.0, 1)
                ELSE 0.0
            END AS attendance_percentage,
            (
                SELECT COUNT(*)
                FROM assignments asg
                WHERE asg.course_id = c.id AND asg.status != 'Submitted'
            ) AS pending_assignments,
            (
                SELECT ROUND(AVG((m.obtained_marks / m.total_marks) * 100.0), 1)
                FROM marks m
                WHERE m.course_id = c.id AND m.student_id = ? AND m.total_marks > 0
            ) AS average_marks_pct
        FROM courses c
        LEFT JOIN attendance a ON a.course_id = c.id AND a.student_id = ?
        ORDER BY c.course_code ASC
    """
    return fetch_all(query, (student_id, student_id), db_path=db_path)


def get_course_by_id(course_id, db_path=None):
    """Fetch a single course record by its ID."""
    return fetch_one("SELECT * FROM courses WHERE id = ?", (course_id,), db_path=db_path)


def add_course(
    course_code,
    course_name,
    instructor_name,
    credit_hours,
    department="Computer Science",
    semester=4,
    total_classes=0,
    attended_classes=0,
    student_id=1,
    db_path=None,
):
    """Add a new course, enroll the primary student, and create its initial attendance row."""
    code = course_code.strip().upper()
    name = course_name.strip()
    instructor = instructor_name.strip()
    dept = department.strip() or "Computer Science"

    if not code or not name or not instructor:
        return False, "Course code, course name, and instructor name are required.", None
    if int(credit_hours) < 1 or int(credit_hours) > 6:
        return False, "Credit hours must be between 1 and 6.", None
    if int(total_classes) < 0 or int(attended_classes) < 0:
        return False, "Class counts cannot be negative.", None
    if int(attended_classes) > int(total_classes):
        return False, "Attended classes cannot exceed total classes.", None

    existing = fetch_one("SELECT id FROM courses WHERE UPPER(course_code) = ?", (code,), db_path=db_path)
    if existing:
        return False, f"A course with code '{code}' already exists.", None

    missed = int(total_classes) - int(attended_classes)
    conn = get_connection(db_path)
    try:
        cur = conn.execute(
            """
            INSERT INTO courses (course_code, course_name, instructor_name, credit_hours, department, semester)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (code, name, instructor, int(credit_hours), dept, int(semester)),
        )
        course_id = cur.lastrowid

        if student_id:
            conn.execute(
                "INSERT OR IGNORE INTO enrollments (student_id, course_id, status) VALUES (?, ?, 'enrolled')",
                (student_id, course_id),
            )
            conn.execute(
                """
                INSERT INTO attendance (student_id, course_id, total_classes, attended_classes, missed_classes)
                VALUES (?, ?, ?, ?, ?)
                """,
                (student_id, course_id, int(total_classes), int(attended_classes), missed),
            )
        conn.commit()
        return True, f"Course '{code} - {name}' added successfully.", course_id
    finally:
        conn.close()


def update_course(
    course_id,
    course_code,
    course_name,
    instructor_name,
    credit_hours,
    department,
    semester,
    total_classes,
    attended_classes,
    student_id=1,
    db_path=None,
):
    """Update an existing course and its attendance counts."""
    code = course_code.strip().upper()
    name = course_name.strip()
    instructor = instructor_name.strip()
    dept = department.strip() or "Computer Science"

    if not code or not name or not instructor:
        return False, "Course code, course name, and instructor name are required."
    if int(credit_hours) < 1 or int(credit_hours) > 6:
        return False, "Credit hours must be between 1 and 6."
    if int(total_classes) < 0 or int(attended_classes) < 0:
        return False, "Class counts cannot be negative."
    if int(attended_classes) > int(total_classes):
        return False, "Attended classes cannot exceed total classes."

    duplicate = fetch_one(
        "SELECT id FROM courses WHERE UPPER(course_code) = ? AND id != ?",
        (code, course_id),
        db_path=db_path,
    )
    if duplicate:
        return False, f"Another course already uses code '{code}'."

    missed = int(total_classes) - int(attended_classes)
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            UPDATE courses
            SET course_code = ?, course_name = ?, instructor_name = ?, credit_hours = ?, department = ?, semester = ?
            WHERE id = ?
            """,
            (code, name, instructor, int(credit_hours), dept, int(semester), course_id),
        )
        existing_att = conn.execute(
            "SELECT id FROM attendance WHERE student_id = ? AND course_id = ?",
            (student_id, course_id),
        ).fetchone()
        if existing_att:
            conn.execute(
                """
                UPDATE attendance
                SET total_classes = ?, attended_classes = ?, missed_classes = ?, last_updated = CURRENT_TIMESTAMP
                WHERE student_id = ? AND course_id = ?
                """,
                (int(total_classes), int(attended_classes), missed, student_id, course_id),
            )
        else:
            conn.execute(
                """
                INSERT INTO attendance (student_id, course_id, total_classes, attended_classes, missed_classes)
                VALUES (?, ?, ?, ?, ?)
                """,
                (student_id, course_id, int(total_classes), int(attended_classes), missed),
            )
        conn.commit()
        return True, f"Course '{code} - {name}' updated successfully."
    finally:
        conn.close()


def delete_course(course_id, db_path=None):
    """Delete a course (cascades to enrollments, assignments, marks, and attendance)."""
    course = get_course_by_id(course_id, db_path=db_path)
    if not course:
        return False, "Selected course was not found."
    execute_query("DELETE FROM courses WHERE id = ?", (course_id,), db_path=db_path)
    return True, f"Course '{course['course_code']} - {course['course_name']}' deleted."


def get_course_assignments(course_id=None, db_path=None):
    """Return assignments for one course or across all courses."""
    if course_id is not None:
        return fetch_all(
            """
            SELECT a.*, c.course_code, c.course_name
            FROM assignments a
            JOIN courses c ON c.id = a.course_id
            WHERE a.course_id = ?
            ORDER BY a.due_date ASC
            """,
            (course_id,),
            db_path=db_path,
        )
    return fetch_all(
        """
        SELECT a.*, c.course_code, c.course_name
        FROM assignments a
        JOIN courses c ON c.id = a.course_id
        ORDER BY a.due_date ASC
        """,
        db_path=db_path,
    )


def add_assignment(course_id, title, description, due_date, priority="Medium", status="Pending", db_path=None):
    """Create a new assignment for a course."""
    clean_title = title.strip()
    if not clean_title:
        return False, "Assignment title is required."
    execute_query(
        """
        INSERT INTO assignments (course_id, title, description, due_date, status, priority)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (course_id, clean_title, description.strip(), str(due_date), status, priority),
        db_path=db_path,
    )
    return True, f"Assignment '{clean_title}' added."


def update_assignment_status(assignment_id, new_status, db_path=None):
    """Update assignment status (Pending / Submitted / Graded)."""
    execute_query("UPDATE assignments SET status = ? WHERE id = ?", (new_status, assignment_id), db_path=db_path)


def get_course_marks(course_id=None, student_id=1, db_path=None):
    """Return marks records for one course or all courses."""
    if course_id is not None:
        return fetch_all(
            """
            SELECT m.*, c.course_code, c.course_name,
                   ROUND((m.obtained_marks / m.total_marks) * 100.0, 1) AS percentage
            FROM marks m
            JOIN courses c ON c.id = m.course_id
            WHERE m.course_id = ? AND m.student_id = ?
            ORDER BY m.recorded_date DESC, m.id DESC
            """,
            (course_id, student_id),
            db_path=db_path,
        )
    return fetch_all(
        """
        SELECT m.*, c.course_code, c.course_name,
               ROUND((m.obtained_marks / m.total_marks) * 100.0, 1) AS percentage
        FROM marks m
        JOIN courses c ON c.id = m.course_id
        WHERE m.student_id = ?
        ORDER BY m.recorded_date DESC, m.id DESC
        """,
        (student_id,),
        db_path=db_path,
    )


def add_mark(student_id, course_id, assessment_name, obtained_marks, total_marks, recorded_date, db_path=None):
    """Add a marks entry with simple bounds validation."""
    name = assessment_name.strip()
    if not name:
        return False, "Assessment name is required."
    if float(total_marks) <= 0:
        return False, "Total marks must be greater than 0."
    if float(obtained_marks) < 0 or float(obtained_marks) > float(total_marks):
        return False, "Obtained marks must be between 0 and total marks."

    execute_query(
        """
        INSERT INTO marks (student_id, course_id, assessment_name, obtained_marks, total_marks, recorded_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (student_id, course_id, name, float(obtained_marks), float(total_marks), str(recorded_date)),
        db_path=db_path,
    )
    return True, f"Marks added for '{name}'."


def get_study_schedule(day_of_week=None, student_id=1, db_path=None):
    """Return study sessions for a given day or all days."""
    if day_of_week:
        return fetch_all(
            """
            SELECT * FROM study_sessions
            WHERE student_id = ? AND LOWER(day_of_week) = LOWER(?)
            ORDER BY time_slot ASC
            """,
            (student_id, day_of_week),
            db_path=db_path,
        )
    return fetch_all(
        """
        SELECT * FROM study_sessions
        WHERE student_id = ?
        ORDER BY id ASC
        """,
        (student_id,),
        db_path=db_path,
    )


def get_all_settings(db_path=None):
    """Return application settings as a dictionary of key -> row dict."""
    rows = fetch_all("SELECT * FROM app_settings ORDER BY setting_key ASC", db_path=db_path)
    return {row["setting_key"]: row for row in rows}


def get_setting_value(key, default=None, db_path=None):
    """Return a single setting value string from SQLite."""
    row = fetch_one("SELECT setting_value FROM app_settings WHERE setting_key = ?", (key,), db_path=db_path)
    return row["setting_value"] if row else default


def update_setting(key, value, db_path=None):
    """Update a setting value in SQLite."""
    execute_query(
        """
        UPDATE app_settings
        SET setting_value = ?, updated_at = CURRENT_TIMESTAMP
        WHERE setting_key = ?
        """,
        (str(value).strip(), key),
        db_path=db_path,
    )


def reset_database_to_sample(db_path=None):
    """Delete and re-create sample data inside CampusMind tables."""
    from database.init_db import initialize_database

    conn = get_connection(db_path)
    try:
        tables = [
            "extracted_document_info",
            "documents",
            "study_sessions",
            "notifications",
            "knowledge_base_records",
            "app_settings",
            "attendance",
            "marks",
            "assignments",
            "enrollments",
            "courses",
            "students",
        ]
        for table in tables:
            conn.execute(f"DELETE FROM {table}")
        conn.commit()
    finally:
        conn.close()

    initialize_database(db_path=db_path)
