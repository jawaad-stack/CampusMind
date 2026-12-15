"""Academic document parsing (regex) and SQLite storage service."""

import re

from database.db import execute_query, fetch_all, get_connection


MONTH_PATTERN = (
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
)

DATE_REGEXES = [
    re.compile(rf"\b\d{{1,2}}\s+{MONTH_PATTERN}\s+\d{{4}}\b", re.IGNORECASE),
    re.compile(rf"\b{MONTH_PATTERN}\s+\d{{1,2}},?\s+\d{{4}}\b", re.IGNORECASE),
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{4}\b"),
]

TITLE_REGEX = re.compile(
    r"\b((?:Assignment|Lab\s*Task|Homework|Quiz|Project|Midterm\s*(?:Exam(?:ination)?)?|"
    r"Final\s*(?:Exam(?:ination)?)?)\s*(?:#?\d+)?)\b",
    re.IGNORECASE,
)

PERCENTAGE_REGEX = re.compile(r"\b\d{1,3}(?:\.\d+)?\s*%")
MARKS_REGEX = re.compile(r"\b\d{1,3}(?:\.\d+)?\s*/\s*\d{1,3}(?:\.\d+)?\b")
GRADE_REGEX = re.compile(r"\bGrade\s*[:\-]?\s*([A-F][+-]?)\b", re.IGNORECASE)


def _get_known_courses(db_path=None):
    """Fetch course names and codes from SQLite, with core fallbacks."""
    rows = fetch_all("SELECT course_code, course_name FROM courses", db_path=db_path)
    if rows:
        return rows
    return [
        {"course_code": "CSC462", "course_name": "Artificial Intelligence"},
        {"course_code": "CSC211", "course_name": "Data Structures"},
        {"course_code": "CSC301", "course_name": "Database Systems"},
        {"course_code": "SEN310", "course_name": "Software Engineering"},
        {"course_code": "CSC342", "course_name": "Computer Networks"},
    ]


def detect_course_name(text, db_path=None):
    """Match a known course name or course code in extracted text."""
    lower_text = text.lower()
    for course in _get_known_courses(db_path=db_path):
        name = course["course_name"]
        code = course["course_code"]
        if name.lower() in lower_text or code.lower() in lower_text:
            return name
    return "General / Unspecified"


def detect_info_type(text):
    """Classify the academic notice category from keywords."""
    lower = text.lower()
    if any(word in lower for word in ["assignment", "homework", "submission", "submit", "lab task"]):
        return "Assignment"
    if any(word in lower for word in ["exam", "examination", "midterm", "final", "date sheet", "viva"]):
        return "Examination"
    if "attendance" in lower:
        return "Attendance"
    if any(word in lower for word in ["marks", "score", "grade", "gpa", "result"]):
        return "Marks / Grade"
    if any(word in lower for word in ["notice", "circular", "announcement", "holiday", "schedule"]):
        return "University Notice"
    return "Announcement"


def extract_all_dates(text):
    """Find all date strings in extracted text while preserving order."""
    found = []
    for pattern in DATE_REGEXES:
        for match in pattern.findall(text):
            clean = " ".join(match.split())
            if clean not in found:
                found.append(clean)
    return found


def parse_academic_text(text, db_path=None):
    """
    Parse extracted document text using Python string processing and regular expressions.
    Returns structured fields for user review and editing before database saving.
    """
    clean_text = " ".join(text.split())
    course_name = detect_course_name(text, db_path=db_path)
    info_type = detect_info_type(text)

    title_match = TITLE_REGEX.search(text)
    if title_match:
        title = " ".join(title_match.group(1).split()).title()
    else:
        first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
        title = first_line[:80] if first_line else f"{info_type} Notice"

    dates_found = extract_all_dates(text)
    primary_date = dates_found[0] if dates_found else ""

    percentages = PERCENTAGE_REGEX.findall(text)
    marks_found = MARKS_REGEX.findall(text)
    grades_found = GRADE_REGEX.findall(text)

    highlights = []
    if percentages:
        highlights.append(f"Percentages: {', '.join(percentages)}")
    if marks_found:
        highlights.append(f"Scores: {', '.join(marks_found)}")
    if grades_found:
        highlights.append(f"Grades: {', '.join(grades_found)}")
    if len(dates_found) > 1:
        highlights.append(f"All detected dates: {', '.join(dates_found)}")

    summary = clean_text[:240] + ("..." if len(clean_text) > 240 else "")

    return {
        "course_name": course_name,
        "info_type": info_type,
        "title": title,
        "detected_date": primary_date,
        "all_dates": dates_found,
        "percentages": percentages,
        "marks_found": marks_found,
        "grades_found": grades_found,
        "highlights": highlights,
        "summary": summary,
    }


def save_document_and_info(
    filename,
    file_type,
    raw_text,
    course_name,
    info_type,
    title,
    detected_date,
    summary,
    is_confirmed=False,
    file_path="",
    db_path=None,
):
    """Save the uploaded document and user-verified academic metadata into SQLite."""
    conn = get_connection(db_path)
    try:
        doc_cur = conn.execute(
            """
            INSERT INTO documents (filename, file_type, file_path, raw_text)
            VALUES (?, ?, ?, ?)
            """,
            (filename, file_type, file_path, raw_text),
        )
        document_id = doc_cur.lastrowid

        conn.execute(
            """
            INSERT INTO extracted_document_info
            (document_id, course_name, info_type, title, detected_date, summary, is_confirmed)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                document_id,
                course_name.strip(),
                info_type.strip(),
                title.strip(),
                detected_date.strip(),
                summary.strip(),
                1 if is_confirmed else 0,
            ),
        )
        conn.commit()
        return document_id
    finally:
        conn.close()


def get_saved_documents(db_path=None):
    """Fetch all saved documents along with their extracted academic metadata."""
    return fetch_all(
        """
        SELECT
            d.id AS document_id,
            d.filename,
            d.file_type,
            d.raw_text,
            d.uploaded_at,
            e.course_name,
            e.info_type,
            e.title,
            e.detected_date,
            e.summary,
            e.is_confirmed
        FROM documents d
        LEFT JOIN extracted_document_info e ON e.document_id = d.id
        ORDER BY d.id DESC
        """,
        db_path=db_path,
    )


def delete_saved_document(document_id, db_path=None):
    """Delete a saved document (and its linked extracted info via cascade)."""
    execute_query("DELETE FROM documents WHERE id = ?", (document_id,), db_path=db_path)
