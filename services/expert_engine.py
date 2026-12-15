"""Rule-based Academic Expert System with Forward Chaining, Backward Chaining, Knowledge Acquisition, and Explanations."""

from datetime import date, datetime

from database.db import execute_query, fetch_all, fetch_one
from prolog.prolog_interface import check_course_eligibility
from services.course_service import (
    get_all_courses_summary,
    get_course_assignments,
    get_primary_student,
    get_setting_value,
    get_study_schedule,
)


# Core structured rules paired with configurable SQLite thresholds.
CORE_RULE_SPECS = [
    {
        "rule_name": "attendance_warning_rule",
        "fact_key": "attendance_pct",
        "operator": "<",
        "default_threshold": 75.0,
        "setting_key": "min_attendance_percentage",
        "conclusion": "attendance_warning",
        "severity": "Warning",
        "recommendation": "Attendance is below the required minimum. Attend upcoming lectures immediately to avoid exam debarment.",
    },
    {
        "rule_name": "urgent_deadline_rule",
        "fact_key": "days_to_deadline",
        "operator": "<=",
        "default_threshold": 5.0,
        "setting_key": "deadline_warning_days",
        "conclusion": "urgent_assignment",
        "severity": "Action",
        "recommendation": "An assignment deadline is approaching soon. Prioritize completing and submitting it before other tasks.",
    },
    {
        "rule_name": "exam_prep_rule",
        "fact_key": "planned_study_sessions",
        "operator": "<",
        "default_threshold": 2.0,
        "setting_key": None,
        "conclusion": "exam_prep_needed",
        "severity": "Action",
        "recommendation": "Exam preparation time is insufficient. Schedule additional focused study sessions in the Study Planner.",
    },
    {
        "rule_name": "low_marks_review_rule",
        "fact_key": "marks_pct",
        "operator": "<",
        "default_threshold": 60.0,
        "setting_key": "low_marks_threshold",
        "conclusion": "low_performance_review",
        "severity": "Warning",
        "recommendation": "Academic performance is below threshold. Review weak topics, revisit quizzes, and schedule extra study hours.",
    },
    {
        "rule_name": "prerequisite_eligibility_rule",
        "fact_key": "prerequisites_completed",
        "operator": "==",
        "default_threshold": 0.0,  # 0 means False (prerequisites incomplete)
        "setting_key": None,
        "conclusion": "course_ineligible",
        "severity": "Warning",
        "recommendation": "Prerequisites are incomplete. Complete the missing prerequisite course(s) before enrolling.",
    },
]

BACKWARD_GOALS = {
    "attendance_warning": "Is this student at risk due to low attendance?",
    "urgent_assignment": "Should the student prioritize an approaching assignment deadline?",
    "exam_prep_needed": "Does the student need extra study sessions for upcoming exams?",
    "course_ineligible": "Is the student ineligible for the target course due to missing prerequisites?",
    "low_performance_review": "Does the student need an academic review due to low marks?",
    "high_academic_risk": "Is the student at high overall academic risk (low attendance AND low marks)?",
}


def get_kb_rules(db_path=None):
    """Fetch all knowledge base rules stored in SQLite."""
    return fetch_all("SELECT * FROM knowledge_base_records ORDER BY id ASC", db_path=db_path)


def add_kb_rule(rule_name, condition_text, conclusion_text, threshold_value=None, db_path=None):
    """Knowledge Acquisition: add a new rule to SQLite."""
    clean_name = rule_name.strip().lower().replace(" ", "_")
    if not clean_name or not condition_text.strip() or not conclusion_text.strip():
        return False, "Rule name, condition, and conclusion are required."
    existing = fetch_one(
        "SELECT id FROM knowledge_base_records WHERE rule_name = ?", (clean_name,), db_path=db_path
    )
    if existing:
        return False, f"Rule '{clean_name}' already exists."

    execute_query(
        """
        INSERT INTO knowledge_base_records (rule_name, rule_type, condition_text, conclusion_text, threshold_value, is_active)
        VALUES (?, 'rule', ?, ?, ?, 1)
        """,
        (clean_name, condition_text.strip(), conclusion_text.strip(), threshold_value),
        db_path=db_path,
    )
    return True, f"Rule '{clean_name}' added to Knowledge Base."


def update_kb_rule(rule_id, threshold_value, is_active, db_path=None):
    """Update rule threshold and active flag in SQLite."""
    execute_query(
        "UPDATE knowledge_base_records SET threshold_value = ?, is_active = ? WHERE id = ?",
        (threshold_value, 1 if is_active else 0, rule_id),
        db_path=db_path,
    )


def _compare_values(actual, operator, threshold):
    """Evaluate a simple condition comparison cleanly."""
    if actual is None:
        return False
    if operator == "<":
        return float(actual) < float(threshold)
    if operator == "<=":
        return float(actual) <= float(threshold)
    if operator == ">":
        return float(actual) > float(threshold)
    if operator == ">=":
        return float(actual) >= float(threshold)
    if operator == "==":
        if isinstance(actual, bool):
            return (1.0 if actual else 0.0) == float(threshold)
        return float(actual) == float(threshold)
    return False


def _parse_custom_condition(condition_text):
    """Parse simple '<fact_key> <op> <number>' conditions entered via Knowledge Acquisition."""
    parts = condition_text.strip().split()
    if len(parts) != 3:
        return None
    fact_key, op, raw_val = parts
    if op not in {"<", "<=", ">", ">=", "=="}:
        return None
    if raw_val.lower() in {"true", "false"}:
        val = 1.0 if raw_val.lower() == "true" else 0.0
    else:
        try:
            val = float(raw_val)
        except ValueError:
            return None
    return fact_key, op, val


def _build_active_rules(db_path=None):
    """Combine core structured rules with configurable thresholds & custom SQLite rules."""
    db_rows = {row["rule_name"]: row for row in get_kb_rules(db_path=db_path)}
    active_rules = []

    core_names = set()
    for spec in CORE_RULE_SPECS:
        r_name = spec["rule_name"]
        core_names.add(r_name)
        db_row = db_rows.get(r_name)
        if db_row and db_row["is_active"] == 0:
            continue

        threshold = spec["default_threshold"]
        if spec["setting_key"]:
            setting_val = get_setting_value(spec["setting_key"], db_path=db_path)
            if setting_val is not None:
                threshold = float(setting_val)
        elif db_row and db_row["threshold_value"] is not None:
            threshold = float(db_row["threshold_value"])

        active_rules.append(
            {
                "rule_name": r_name,
                "fact_key": spec["fact_key"],
                "operator": spec["operator"],
                "threshold": threshold,
                "conclusion": spec["conclusion"],
                "severity": spec["severity"],
                "recommendation": spec["recommendation"],
                "condition_display": f"{spec['fact_key']} {spec['operator']} {threshold}",
            }
        )

    # Add any user-created rules from Knowledge Acquisition Module
    for r_name, db_row in db_rows.items():
        if r_name in core_names or db_row["is_active"] == 0:
            continue
        parsed = _parse_custom_condition(db_row["condition_text"])
        if parsed:
            f_key, op, val = parsed
            if db_row["threshold_value"] is not None:
                val = float(db_row["threshold_value"])
            active_rules.append(
                {
                    "rule_name": r_name,
                    "fact_key": f_key,
                    "operator": op,
                    "threshold": val,
                    "conclusion": r_name,
                    "severity": "Action",
                    "recommendation": db_row["conclusion_text"],
                    "condition_display": f"{f_key} {op} {val}",
                }
            )

    return active_rules


def collect_live_facts_for_course(course_name=None, student_atom="jawad", target_course_atom="machine_learning", reference_date=None, db_path=None):
    """Collect real academic facts from SQLite (and SWI-Prolog for prerequisites)."""
    ref_day = reference_date or date(2026, 12, 15)
    student = get_primary_student(db_path=db_path)
    student_id = student["id"] if student else 1

    courses = get_all_courses_summary(student_id=student_id, db_path=db_path)
    selected_course = None
    if course_name:
        for c in courses:
            if c["course_name"].lower() == course_name.lower():
                selected_course = c
                break
    if not selected_course and courses:
        selected_course = courses[0]

    attendance_pct = selected_course["attendance_percentage"] if selected_course else 100.0
    marks_pct = (
        selected_course["average_marks_pct"]
        if (selected_course and selected_course["average_marks_pct"] is not None)
        else 75.0
    )

    days_to_deadline = 99
    if selected_course:
        asgs = get_course_assignments(course_id=selected_course["id"], db_path=db_path)
        pending_days = []
        for a in asgs:
            if a["status"] != "Submitted":
                try:
                    due = datetime.strptime(a["due_date"], "%Y-%m-%d").date()
                    pending_days.append((due - ref_day).days)
                except ValueError:
                    pass
        if pending_days:
            days_to_deadline = min(pending_days)

    sessions = get_study_schedule(student_id=student_id, db_path=db_path)
    planned_sessions = (
        sum(1 for s in sessions if selected_course and s["subject_name"].lower() == selected_course["course_name"].lower())
        if selected_course
        else 0
    )

    try:
        elig = check_course_eligibility(student_atom, target_course_atom)
        prereqs_ok = elig["eligible"] or elig["already_completed"]
        missing_prereqs = elig["missing_prerequisites"]
    except Exception:
        prereqs_ok = True
        missing_prereqs = []

    return {
        "course_name": selected_course["course_name"] if selected_course else "General",
        "attendance_pct": float(attendance_pct),
        "marks_pct": float(marks_pct),
        "days_to_deadline": int(days_to_deadline),
        "planned_study_sessions": int(planned_sessions),
        "exam_approaching": True,
        "prerequisites_completed": bool(prereqs_ok),
        "missing_prerequisites": missing_prereqs,
    }


def run_forward_chaining(facts, db_path=None):
    """
    Forward Chaining Inference Engine:
    Start from known facts and repeatedly fire matching IF-THEN rules to derive conclusions.
    """
    rules = _build_active_rules(db_path=db_path)
    derived_conclusions = set()
    recommendations = []
    trace = []

    # Pass 1: Evaluate base fact rules
    for rule in rules:
        f_key = rule["fact_key"]
        actual_val = facts.get(f_key)
        # Exam prep rule only triggers if an exam is approaching (defaults True when unspecified)
        if rule["conclusion"] == "exam_prep_needed" and not facts.get("exam_approaching", True):
            continue

        matched = _compare_values(actual_val, rule["operator"], rule["threshold"])
        trace.append(
            {
                "Pass": 1,
                "Rule": rule["rule_name"],
                "Condition": rule["condition_display"],
                "Observed Fact": f"{f_key} = {actual_val}",
                "Fired?": "YES" if matched else "NO",
                "Derived Conclusion": rule["conclusion"] if matched else "—",
            }
        )

        if matched:
            derived_conclusions.add(rule["conclusion"])
            extra = ""
            if rule["conclusion"] == "course_ineligible" and facts.get("missing_prerequisites"):
                extra = f" Missing prerequisite(s): {', '.join(facts['missing_prerequisites'])}."
            recommendations.append(
                {
                    "rule_name": rule["rule_name"],
                    "conclusion": rule["conclusion"],
                    "severity": rule["severity"],
                    "message": rule["recommendation"] + extra,
                    "explanation": (
                        f"Rule `{rule['rule_name']}` fired because `{f_key}` ({actual_val}) "
                        f"satisfied `{rule['operator']} {rule['threshold']}`."
                    ),
                }
            )

    # Pass 2: Chained composite rule (derived facts triggering higher-level conclusion)
    high_risk = "attendance_warning" in derived_conclusions and "low_performance_review" in derived_conclusions
    trace.append(
        {
            "Pass": 2,
            "Rule": "high_academic_risk_rule",
            "Condition": "attendance_warning AND low_performance_review",
            "Observed Fact": f"attendance_warning={'attendance_warning' in derived_conclusions}, low_performance_review={'low_performance_review' in derived_conclusions}",
            "Fired?": "YES" if high_risk else "NO",
            "Derived Conclusion": "high_academic_risk" if high_risk else "—",
        }
    )
    if high_risk:
        derived_conclusions.add("high_academic_risk")
        recommendations.append(
            {
                "rule_name": "high_academic_risk_rule",
                "conclusion": "high_academic_risk",
                "severity": "Warning",
                "message": "High Academic Risk detected: both attendance and marks are below policy thresholds. Meet your course advisor.",
                "explanation": "Chained rule fired because both `attendance_warning` and `low_performance_review` were derived in Pass 1.",
            }
        )

    return {
        "derived_conclusions": sorted(derived_conclusions),
        "recommendations": recommendations,
        "trace": trace,
        "rules_evaluated": len(trace),
    }


def run_backward_chaining(goal_key, facts, db_path=None):
    """
    Backward Chaining Inference Engine:
    Start from a target hypothesis/goal and recursively verify supporting rules and facts.
    """
    rules = _build_active_rules(db_path=db_path)
    proof_trace = []

    def prove(target_goal, depth=0):
        indent = "  " * depth
        if target_goal == "high_academic_risk":
            proof_trace.append(
                {
                    "Step": len(proof_trace) + 1,
                    "Goal": f"{indent}Prove `high_academic_risk`",
                    "Rule Checked": "high_academic_risk_rule",
                    "Check": "Subgoals: `attendance_warning` AND `low_performance_review`",
                    "Result": "Checking subgoals...",
                }
            )
            sub1 = prove("attendance_warning", depth + 1)
            sub2 = prove("low_performance_review", depth + 1)
            proven = sub1 and sub2
            proof_trace.append(
                {
                    "Step": len(proof_trace) + 1,
                    "Goal": f"{indent}Conclude `high_academic_risk`",
                    "Rule Checked": "high_academic_risk_rule",
                    "Check": f"attendance_warning={sub1}, low_performance_review={sub2}",
                    "Result": "PROVEN" if proven else "NOT PROVEN",
                }
            )
            return proven

        matching_rules = [r for r in rules if r["conclusion"] == target_goal]
        if not matching_rules:
            proof_trace.append(
                {
                    "Step": len(proof_trace) + 1,
                    "Goal": f"{indent}Prove `{target_goal}`",
                    "Rule Checked": "None",
                    "Check": "No active rule concludes this goal",
                    "Result": "NOT PROVEN",
                }
            )
            return False

        for rule in matching_rules:
            f_key = rule["fact_key"]
            actual_val = facts.get(f_key)
            if target_goal == "exam_prep_needed" and not facts.get("exam_approaching", True):
                matched = False
                detail = "exam_approaching = False"
            else:
                matched = _compare_values(actual_val, rule["operator"], rule["threshold"])
                detail = f"{f_key}={actual_val} vs {rule['operator']} {rule['threshold']}"

            proof_trace.append(
                {
                    "Step": len(proof_trace) + 1,
                    "Goal": f"{indent}Prove `{target_goal}`",
                    "Rule Checked": rule["rule_name"],
                    "Check": detail,
                    "Result": "PROVEN" if matched else "NOT PROVEN",
                }
            )
            if matched:
                return True

        return False

    goal_proven = prove(goal_key)
    question_text = BACKWARD_GOALS.get(goal_key, goal_key)

    if goal_proven:
        explanation = f"Hypothesis PROVEN for '{question_text}'. Supporting rule checks passed based on the provided facts."
    else:
        explanation = f"Hypothesis NOT PROVEN for '{question_text}'. Required rule conditions were not met by the facts."

    return {
        "goal_key": goal_key,
        "question": question_text,
        "goal_proven": goal_proven,
        "proof_trace": proof_trace,
        "explanation": explanation,
    }
