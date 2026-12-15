"""Shared study timetable data structures, fitness evaluation, and SQLite saving."""

from collections import Counter

from database.db import get_connection


DAYS_OF_WEEK = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

DAY_INDEX = {day: idx for idx, day in enumerate(DAYS_OF_WEEK)}

TIME_SLOTS = [
    "Morning (09:00 - 10:30)",
    "Afternoon (14:00 - 15:30)",
    "Evening (17:00 - 18:30)",
    "Night (20:00 - 21:30)",
]

SLOT_INDEX = {slot: idx for idx, slot in enumerate(TIME_SLOTS)}

PRIORITY_WEIGHT = {"High": 3, "Medium": 2, "Low": 1}


def build_session_variables(subjects):
    """
    Expand subject requirements into individual study session variables.

    Each subject dict may contain:
      - name (str)
      - required_sessions (int)
      - priority ('High' | 'Medium' | 'Low')
      - difficulty ('Hard' | 'Medium' | 'Easy')
      - max_day_index (int, 0..6, optional exam deadline cutoff)
    """
    variables = []
    for subj in subjects:
        count = max(0, int(subj.get("required_sessions", 1)))
        for idx in range(1, count + 1):
            variables.append(
                {
                    "var_id": f"{subj['name']} (Session {idx})",
                    "subject": subj["name"],
                    "session_num": idx,
                    "priority": subj.get("priority", "Medium"),
                    "difficulty": subj.get("difficulty", "Medium"),
                    "max_day_index": int(subj.get("max_day_index", 6)),
                }
            )
    return variables


def get_valid_slots(unavailable_slots=None, active_days=None, active_slots=None):
    """Return ordered list of (day, time_slot) tuples excluding unavailable slots."""
    blocked = set(unavailable_slots or [])
    days = active_days if active_days else DAYS_OF_WEEK
    slots = active_slots if active_slots else TIME_SLOTS
    return [
        (day, slot)
        for day in days
        for slot in slots
        if (day, slot) not in blocked
    ]


def evaluate_timetable(
    assignment,
    variables,
    unavailable_slots=None,
    preferred_time="Evening (17:00 - 18:30)",
    max_consecutive_per_day=2,
):
    """
    Evaluate a timetable assignment {var_id: (day, time_slot)}.

    Returns (score, breakdown_dict) where higher score is better:
    - Hard penalties:
      * Slot conflict (two sessions in same day+slot): -30 each
      * Unavailable slot used: -30 each
      * Exam deadline violation (day_index > max_day_index): -25 each
    - Soft penalties & bonuses:
      * Exceeding max consecutive sessions on a day: -10 per excess
      * Repeating same subject on the same day: -8 per extra session
      * Preferred study time match: +4 per session
      * High-priority subject scheduled early (Mon-Wed): +3 per session
    """
    blocked = set(unavailable_slots or [])
    var_lookup = {v["var_id"]: v for v in variables}

    slot_counts = Counter(assignment.values())
    conflicts = sum(count - 1 for count in slot_counts.values() if count > 1)

    unavailable_violations = 0
    deadline_violations = 0
    preferred_matches = 0
    early_priority_bonus = 0

    day_slots = {day: [] for day in DAYS_OF_WEEK}
    day_subjects = {day: Counter() for day in DAYS_OF_WEEK}

    for var_id, (day, slot) in assignment.items():
        if (day, slot) in blocked:
            unavailable_violations += 1

        var_info = var_lookup.get(var_id, {})
        max_day = var_info.get("max_day_index", 6)
        if DAY_INDEX.get(day, 6) > max_day:
            deadline_violations += 1

        if slot == preferred_time:
            preferred_matches += 1

        if var_info.get("priority") == "High" and DAY_INDEX.get(day, 6) <= 2:
            early_priority_bonus += 1

        if day in day_slots:
            day_slots[day].append(SLOT_INDEX.get(slot, 0))
            day_subjects[day][var_info.get("subject", var_id)] += 1

    # Check consecutive sessions per day
    consecutive_excess = 0
    for day, indices in day_slots.items():
        if not indices:
            continue
        ordered = sorted(set(indices))
        streak = 1
        for i in range(1, len(ordered)):
            if ordered[i] == ordered[i - 1] + 1:
                streak += 1
                if streak > max_consecutive_per_day:
                    consecutive_excess += 1
            else:
                streak = 1

    # Check unbalanced distribution (same subject multiple times on one day)
    same_day_repeats = 0
    for day, subj_counts in day_subjects.items():
        for count in subj_counts.values():
            if count > 1:
                same_day_repeats += count - 1

    base_score = 100.0
    penalty = (
        conflicts * 30.0
        + unavailable_violations * 30.0
        + deadline_violations * 25.0
        + consecutive_excess * 10.0
        + same_day_repeats * 8.0
    )
    bonus = preferred_matches * 4.0 + early_priority_bonus * 3.0
    final_score = round(base_score - penalty + bonus, 2)

    is_valid = (
        len(assignment) == len(variables)
        and conflicts == 0
        and unavailable_violations == 0
        and deadline_violations == 0
    )

    breakdown = {
        "score": final_score,
        "is_valid": is_valid,
        "conflicts": conflicts,
        "unavailable_violations": unavailable_violations,
        "deadline_violations": deadline_violations,
        "consecutive_excess": consecutive_excess,
        "same_day_repeats": same_day_repeats,
        "preferred_matches": preferred_matches,
        "early_priority_bonus": early_priority_bonus,
    }
    return final_score, breakdown


def assignment_to_rows(assignment, variables, method_name):
    """Convert a timetable dictionary into sorted display rows."""
    var_lookup = {v["var_id"]: v for v in variables}
    rows = []
    for var_id, (day, slot) in assignment.items():
        info = var_lookup.get(var_id, {})
        rows.append(
            {
                "Day": day,
                "Time Slot": slot,
                "Subject": info.get("subject", var_id),
                "Session": info.get("session_num", 1),
                "Priority": info.get("priority", "Medium"),
                "Difficulty": info.get("difficulty", "Medium"),
                "Method": method_name,
            }
        )
    rows.sort(key=lambda r: (DAY_INDEX.get(r["Day"], 99), SLOT_INDEX.get(r["Time Slot"], 99)))
    return rows


def save_timetable_to_db(assignment, variables, method_name, student_id=1, db_path=None):
    """Save generated study sessions into SQLite (replacing prior generated sessions for this student)."""
    rows = assignment_to_rows(assignment, variables, method_name)
    conn = get_connection(db_path)
    try:
        courses = conn.execute("SELECT id, course_name FROM courses").fetchall()
        course_id_map = {c["course_name"].lower(): c["id"] for c in courses}

        conn.execute("DELETE FROM study_sessions WHERE student_id = ?", (student_id,))
        for row in rows:
            c_id = course_id_map.get(row["Subject"].lower())
            conn.execute(
                """
                INSERT INTO study_sessions
                (student_id, course_id, subject_name, day_of_week, time_slot, duration_hours, method, priority)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    student_id,
                    c_id,
                    row["Subject"],
                    row["Day"],
                    row["Time Slot"],
                    1.5,
                    method_name,
                    row["Priority"],
                ),
            )
        conn.commit()
        return len(rows)
    finally:
        conn.close()
