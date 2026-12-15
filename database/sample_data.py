"""Insert realistic fictional sample university data for CampusMind."""

from database.db import get_connection


def insert_sample_data(db_path=None):
    """Populate the database with sample data only when it is empty."""
    conn = get_connection(db_path)
    try:
        existing_student = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        if existing_student > 0:
            return False

        # 1. Sample student profile
        cursor = conn.execute(
            """
            INSERT INTO students (name, registration_number, department, semester, email)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "Jawad Ullah",
                "SP25-BSE-022",
                "Software Engineering",
                4,
                "jawad.ullah@campusmind.edu.pk",
            ),
        )
        student_id = cursor.lastrowid

        # 2. Sample courses
        sample_courses = [
            ("CSC462", "Artificial Intelligence", "Dr. Ayesha Khan", 3, "Computer Science", 4),
            ("CSC211", "Data Structures", "Prof. Bilal Ahmed", 3, "Computer Science", 4),
            ("CSC301", "Database Systems", "Dr. Sana Tariq", 3, "Computer Science", 4),
            ("SEN310", "Software Engineering", "Engr. Usman Malik", 3, "Software Engineering", 4),
            ("CSC342", "Computer Networks", "Dr. Kamran Siddiqui", 3, "Computer Science", 4),
        ]

        course_ids = {}
        for code, name, instructor, credits, dept, sem in sample_courses:
            c_cur = conn.execute(
                """
                INSERT INTO courses (course_code, course_name, instructor_name, credit_hours, department, semester)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (code, name, instructor, credits, dept, sem),
            )
            c_id = c_cur.lastrowid
            course_ids[name] = c_id

            # 3. Enroll sample student in each course
            conn.execute(
                """
                INSERT INTO enrollments (student_id, course_id, status)
                VALUES (?, ?, ?)
                """,
                (student_id, c_id, "enrolled"),
            )

        # 4. Sample assignments
        sample_assignments = [
            (
                course_ids["Artificial Intelligence"],
                "Assignment 1: Search Algorithms",
                "Implement BFS, DFS, UCS, and A* on a campus graph.",
                "2026-12-18",
                "Pending",
                "High",
            ),
            (
                course_ids["Data Structures"],
                "Assignment 2: Binary Search Trees",
                "Implement insertion, deletion, and traversal in Python.",
                "2026-12-20",
                "Pending",
                "High",
            ),
            (
                course_ids["Database Systems"],
                "Lab Task 4: SQL Normalization",
                "Normalize university schema up to 3NF.",
                "2026-12-22",
                "Pending",
                "Medium",
            ),
            (
                course_ids["Software Engineering"],
                "SRS Document Draft",
                "Prepare software requirements specification for CampusMind.",
                "2026-12-12",
                "Submitted",
                "Medium",
            ),
            (
                course_ids["Computer Networks"],
                "Subnetting Worksheet",
                "Calculate IPv4 subnets for campus labs.",
                "2026-12-24",
                "Pending",
                "Low",
            ),
        ]
        conn.executemany(
            """
            INSERT INTO assignments (course_id, title, description, due_date, status, priority)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            sample_assignments,
        )

        # 5. Sample marks
        sample_marks = [
            (student_id, course_ids["Artificial Intelligence"], "Quiz 1", 18, 20, "2026-11-20"),
            (student_id, course_ids["Artificial Intelligence"], "Midterm Exam", 26, 30, "2026-12-02"),
            (student_id, course_ids["Data Structures"], "Quiz 1", 14, 20, "2026-11-18"),
            (student_id, course_ids["Data Structures"], "Midterm Exam", 21, 30, "2026-12-04"),
            (student_id, course_ids["Database Systems"], "Midterm Exam", 25, 30, "2026-12-05"),
            (student_id, course_ids["Software Engineering"], "Assignment 1", 9, 10, "2026-11-25"),
            (student_id, course_ids["Computer Networks"], "Quiz 1", 11, 20, "2026-11-28"),
        ]
        conn.executemany(
            """
            INSERT INTO marks (student_id, course_id, assessment_name, obtained_marks, total_marks, recorded_date)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            sample_marks,
        )

        # 6. Sample attendance (Computer Networks is intentionally < 75% to demo Expert System warnings)
        sample_attendance = [
            (student_id, course_ids["Artificial Intelligence"], 24, 22, 2),
            (student_id, course_ids["Data Structures"], 26, 21, 5),
            (student_id, course_ids["Database Systems"], 22, 19, 3),
            (student_id, course_ids["Software Engineering"], 20, 18, 2),
            (student_id, course_ids["Computer Networks"], 20, 14, 6),
        ]
        conn.executemany(
            """
            INSERT INTO attendance (student_id, course_id, total_classes, attended_classes, missed_classes)
            VALUES (?, ?, ?, ?, ?)
            """,
            sample_attendance,
        )

        # 7. Sample study sessions
        sample_sessions = [
            (student_id, course_ids["Artificial Intelligence"], "Artificial Intelligence", "Tuesday", "16:00 - 17:30", 1.5, "Sample", "High"),
            (student_id, course_ids["Data Structures"], "Data Structures", "Tuesday", "18:00 - 19:30", 1.5, "Sample", "High"),
            (student_id, course_ids["Database Systems"], "Database Systems", "Wednesday", "17:00 - 18:00", 1.0, "Sample", "Medium"),
            (student_id, course_ids["Computer Networks"], "Computer Networks", "Thursday", "16:00 - 17:30", 1.5, "Sample", "Medium"),
            (student_id, course_ids["Software Engineering"], "Software Engineering", "Friday", "15:00 - 16:00", 1.0, "Sample", "Low"),
        ]
        conn.executemany(
            """
            INSERT INTO study_sessions (student_id, course_id, subject_name, day_of_week, time_slot, duration_hours, method, priority)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            sample_sessions,
        )

        # 8. Sample notifications
        sample_notifications = [
            (
                "Attendance warning",
                "Low Attendance in Computer Networks",
                "Your attendance in Computer Networks (CSC342) is 70.0%, which is below the 75% university requirement.",
                0,
                "Expert System",
            ),
            (
                "Upcoming assignment deadline",
                "AI Assignment 1 Due Soon",
                "Artificial Intelligence - Assignment 1: Search Algorithms is due on 2026-12-18.",
                0,
                "Academic Monitor",
            ),
            (
                "New assignment",
                "Data Structures Assignment 2 Posted",
                "Assignment 2: Binary Search Trees is due on 2026-12-20.",
                0,
                "System",
            ),
            (
                "Marks update",
                "Artificial Intelligence Midterm Marks Updated",
                "Midterm Exam score recorded: 26 / 30 (86.7%).",
                1,
                "System",
            ),
            (
                "Important university notice",
                "Winter Semester Final Exam Schedule Notice",
                "Final examinations will begin in early January. Check course announcements regularly.",
                0,
                "University Notice",
            ),
        ]
        conn.executemany(
            """
            INSERT INTO notifications (category, title, message, is_read, source)
            VALUES (?, ?, ?, ?, ?)
            """,
            sample_notifications,
        )

        # 9. Sample knowledge-base rules for the academic expert system
        sample_rules = [
            (
                "attendance_warning_rule",
                "rule",
                "attendance_percentage < min_attendance_threshold",
                "Issue attendance warning and advise attending upcoming lectures.",
                75.0,
                1,
            ),
            (
                "low_marks_review_rule",
                "rule",
                "average_marks_percentage < low_marks_threshold",
                "Recommend reviewing weak topics and scheduling extra study hours.",
                60.0,
                1,
            ),
            (
                "urgent_deadline_rule",
                "rule",
                "assignment_days_remaining <= deadline_warning_days",
                "Prioritize pending assignment in the next available study slots.",
                5.0,
                1,
            ),
            (
                "prerequisite_eligibility_rule",
                "rule",
                "all_prerequisites_completed == true",
                "Student is eligible to enroll in the target course.",
                None,
                1,
            ),
        ]
        conn.executemany(
            """
            INSERT INTO knowledge_base_records (rule_name, rule_type, condition_text, conclusion_text, threshold_value, is_active)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            sample_rules,
        )

        # 10. Default application settings
        default_settings = [
            ("min_attendance_percentage", "75", "Minimum required attendance percentage before warning"),
            ("low_marks_threshold", "60", "Marks percentage threshold for academic performance advice"),
            ("deadline_warning_days", "5", "Days ahead to flag upcoming assignment deadlines"),
            ("university_name", "CampusMind Sample University", "Display name shown in reports"),
        ]
        conn.executemany(
            """
            INSERT INTO app_settings (setting_key, setting_value, description)
            VALUES (?, ?, ?)
            """,
            default_settings,
        )

        conn.commit()
        return True
    finally:
        conn.close()
