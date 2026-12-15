"""Manual Backtracking Constraint Satisfaction Problem (CSP) solver with Forward Checking."""

import time

from services.timetable_service import (
    DAY_INDEX,
    PRIORITY_WEIGHT,
    SLOT_INDEX,
    build_session_variables,
    evaluate_timetable,
    get_valid_slots,
)


def _would_exceed_consecutive(assignment, day, slot, max_consecutive_per_day):
    """Check if adding (day, slot) causes more than max_consecutive_per_day adjacent slots."""
    day_slot_indices = [SLOT_INDEX[s] for (d, s) in assignment.values() if d == day]
    day_slot_indices.append(SLOT_INDEX[slot])
    ordered = sorted(set(day_slot_indices))

    streak = 1
    for i in range(1, len(ordered)):
        if ordered[i] == ordered[i - 1] + 1:
            streak += 1
            if streak > max_consecutive_per_day:
                return True
        else:
            streak = 1
    return False


def _is_consistent(var_info, value, assignment, max_consecutive_per_day):
    """Check binary/global consistency of assigning value=(day, slot) to var_info."""
    day, slot = value

    # Binary constraint 1: No two study sessions can share the same (day, slot).
    if value in assignment.values():
        return False, "Slot already occupied by another session"

    # Binary/Global constraint 2: Limit consecutive study sessions per day.
    if _would_exceed_consecutive(assignment, day, slot, max_consecutive_per_day):
        return False, f"Exceeds max {max_consecutive_per_day} consecutive sessions on {day}"

    return True, "Consistent"


def _forward_check(domains, unassigned_vars, assigned_value, assignment, max_consecutive_per_day):
    """
    Constraint propagation (Forward Checking):
    Remove the assigned (day, slot) and any slot that would break max_consecutive_per_day
    from remaining unassigned variables' domains.
    """
    pruned_domains = {}
    pruned_count = 0

    for var in unassigned_vars:
        v_id = var["var_id"]
        new_dom = []
        for candidate in domains[v_id]:
            if candidate == assigned_value:
                pruned_count += 1
                continue
            cand_day, cand_slot = candidate
            if cand_day == assigned_value[0] and _would_exceed_consecutive(
                assignment, cand_day, cand_slot, max_consecutive_per_day
            ):
                pruned_count += 1
                continue
            new_dom.append(candidate)

        if not new_dom:
            return None, pruned_count, v_id
        pruned_domains[v_id] = new_dom

    return pruned_domains, pruned_count, None


def solve_csp_timetable(
    subjects,
    unavailable_slots=None,
    preferred_time="Evening (17:00 - 18:30)",
    max_consecutive_per_day=2,
    active_days=None,
    active_slots=None,
    max_backtracks=5000,
):
    """
    Solve weekly study scheduling as a Constraint Satisfaction Problem (CSP).

    Demonstrates:
    - Variables (study sessions)
    - Domains (available (day, time_slot) pairs)
    - Unary, Binary, and Global constraints
    - Backtracking search with Minimum Remaining Values (MRV) and Forward Checking
    """
    start_time = time.perf_counter()
    variables = build_session_variables(subjects)
    all_valid_slots = get_valid_slots(unavailable_slots, active_days=active_days, active_slots=active_slots)

    constraints_summary = {
        "Unary Constraints": [
            "Exclude student unavailable time slots from every variable's domain.",
            "Respect each subject's exam deadline day cutoff (day <= max_day_index).",
        ],
        "Binary Constraints": [
            "AllDifferent: No two study sessions may occupy the same (day, time_slot).",
            f"Consecutive Limit: At most {max_consecutive_per_day} consecutive sessions on the same day.",
        ],
        "Global Constraints": [
            "Every required study session must be assigned a valid slot.",
            "Total required sessions cannot exceed total available slots.",
        ],
    }

    if not variables:
        return {
            "algorithm": "Constraint Satisfaction Problem (CSP)",
            "found": False,
            "reason": "No study sessions requested (required hours = 0).",
            "variables": [],
            "initial_domains": {},
            "constraints_summary": constraints_summary,
            "assignment": {},
            "score": 0.0,
            "breakdown": {"is_valid": False},
            "trace_steps": [],
            "backtracks": 0,
            "nodes_visited": 0,
            "execution_time_ms": round((time.perf_counter() - start_time) * 1000, 4),
        }

    # Build initial domains after applying Unary Constraints.
    initial_domains = {}
    for var in variables:
        allowed_for_var = [
            (day, slot)
            for (day, slot) in all_valid_slots
            if DAY_INDEX[day] <= var["max_day_index"]
        ]
        # Value ordering: prefer student's preferred study time, then earlier days for High priority.
        allowed_for_var.sort(
            key=lambda ds: (
                0 if ds[1] == preferred_time else 1,
                DAY_INDEX[ds[0]],
                SLOT_INDEX[ds[1]],
            )
        )
        initial_domains[var["var_id"]] = allowed_for_var

    # Early global/unary feasibility checks
    empty_vars = [v["var_id"] for v in variables if not initial_domains[v["var_id"]]]
    if empty_vars:
        return {
            "algorithm": "Constraint Satisfaction Problem (CSP)",
            "found": False,
            "reason": f"No valid domain slots remain after unary constraints for: {', '.join(empty_vars)}.",
            "variables": variables,
            "initial_domains": initial_domains,
            "constraints_summary": constraints_summary,
            "assignment": {},
            "score": 0.0,
            "breakdown": {"is_valid": False},
            "trace_steps": [],
            "backtracks": 0,
            "nodes_visited": 0,
            "execution_time_ms": round((time.perf_counter() - start_time) * 1000, 4),
        }

    if len(variables) > len(all_valid_slots):
        return {
            "algorithm": "Constraint Satisfaction Problem (CSP)",
            "found": False,
            "reason": (
                f"Global constraint failed: {len(variables)} sessions required, "
                f"but only {len(all_valid_slots)} available slots exist."
            ),
            "variables": variables,
            "initial_domains": initial_domains,
            "constraints_summary": constraints_summary,
            "assignment": {},
            "score": 0.0,
            "breakdown": {"is_valid": False},
            "trace_steps": [],
            "backtracks": 0,
            "nodes_visited": 0,
            "execution_time_ms": round((time.perf_counter() - start_time) * 1000, 4),
        }

    trace_steps = []
    stats = {"backtracks": 0, "nodes_visited": 0}
    var_map = {v["var_id"]: v for v in variables}

    def log_step(var_id, candidate, status, detail):
        if len(trace_steps) < 60:
            trace_steps.append(
                {
                    "Step": len(trace_steps) + 1,
                    "Variable": var_id,
                    "Tried Slot": f"{candidate[0]} - {candidate[1]}",
                    "Status": status,
                    "Detail": detail,
                }
            )

    def backtrack(assignment, current_domains):
        if len(assignment) == len(variables):
            return assignment

        if stats["backtracks"] >= max_backtracks:
            return None

        unassigned = [v for v in variables if v["var_id"] not in assignment]
        # MRV heuristic: choose unassigned variable with smallest remaining domain, tie-break by priority.
        chosen_var = min(
            unassigned,
            key=lambda v: (len(current_domains[v["var_id"]]), -PRIORITY_WEIGHT.get(v["priority"], 2)),
        )
        chosen_id = chosen_var["var_id"]
        remaining_vars = [v for v in unassigned if v["var_id"] != chosen_id]

        for candidate in current_domains[chosen_id]:
            stats["nodes_visited"] += 1
            consistent, reason = _is_consistent(chosen_var, candidate, assignment, max_consecutive_per_day)
            if not consistent:
                log_step(chosen_id, candidate, "Inconsistent", reason)
                continue

            assignment[chosen_id] = candidate
            new_domains, pruned_count, wiped_var = _forward_check(
                current_domains, remaining_vars, candidate, assignment, max_consecutive_per_day
            )

            if new_domains is None:
                stats["backtracks"] += 1
                log_step(
                    chosen_id,
                    candidate,
                    "Backtrack (Forward Check)",
                    f"Emptied remaining domain of '{wiped_var}'",
                )
                del assignment[chosen_id]
                continue

            log_step(
                chosen_id,
                candidate,
                "Consistent",
                f"Assigned; forward checking pruned {pruned_count} conflicting value(s)",
            )
            result = backtrack(assignment, new_domains)
            if result is not None:
                return result

            stats["backtracks"] += 1
            log_step(chosen_id, candidate, "Backtrack", "Downstream branch failed")
            del assignment[chosen_id]

        return None

    solution = backtrack({}, initial_domains)
    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 4)

    if solution is None:
        return {
            "algorithm": "Constraint Satisfaction Problem (CSP)",
            "found": False,
            "reason": "No complete valid timetable satisfies all constraints (try relaxing consecutive limit, exam cutoffs, or unavailable slots).",
            "variables": variables,
            "initial_domains": initial_domains,
            "constraints_summary": constraints_summary,
            "assignment": {},
            "score": 0.0,
            "breakdown": {"is_valid": False},
            "trace_steps": trace_steps,
            "backtracks": stats["backtracks"],
            "nodes_visited": stats["nodes_visited"],
            "execution_time_ms": elapsed_ms,
        }

    score, breakdown = evaluate_timetable(
        solution,
        variables,
        unavailable_slots=unavailable_slots,
        preferred_time=preferred_time,
        max_consecutive_per_day=max_consecutive_per_day,
    )
    return {
        "algorithm": "Constraint Satisfaction Problem (CSP)",
        "found": True,
        "reason": "Complete valid timetable found satisfying all hard constraints.",
        "variables": variables,
        "initial_domains": initial_domains,
        "constraints_summary": constraints_summary,
        "assignment": solution,
        "score": score,
        "breakdown": breakdown,
        "trace_steps": trace_steps,
        "backtracks": stats["backtracks"],
        "nodes_visited": stats["nodes_visited"],
        "execution_time_ms": elapsed_ms,
    }
