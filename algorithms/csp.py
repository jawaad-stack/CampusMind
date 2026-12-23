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


def apply_node_consistency(variables, all_valid_slots):
    """
    Node Consistency (Lab 11): enforce unary constraints on every variable domain.

    Removes slots after each subject's exam deadline cutoff (max_day_index)
    and counts how many domain values were pruned.
    """
    domains = {}
    pruned_count = 0
    for var in variables:
        allowed = [
            (day, slot)
            for (day, slot) in all_valid_slots
            if DAY_INDEX[day] <= var["max_day_index"]
        ]
        pruned_count += len(all_valid_slots) - len(allowed)
        domains[var["var_id"]] = allowed
    return domains, pruned_count


def _binary_arc_compatible(val_x, val_y, max_consecutive_per_day):
    """Check binary compatibility between two study session slot assignments."""
    if val_x == val_y:
        return False
    if val_x[0] == val_y[0] and max_consecutive_per_day == 1:
        if abs(SLOT_INDEX[val_x[1]] - SLOT_INDEX[val_y[1]]) == 1:
            return False
    return True


def apply_ac3(variables, domains, max_consecutive_per_day):
    """
    Arc Consistency (AC-3, Lab 11): propagate binary constraints across variable arcs
    until every remaining value in Xi's domain has at least one compatible value in Xj's domain.
    """
    working_domains = {v["var_id"]: list(domains[v["var_id"]]) for v in variables}
    var_ids = [v["var_id"] for v in variables]
    queue = [(xi, xj) for xi in var_ids for xj in var_ids if xi != xj]
    pruned_count = 0
    ac3_trace = []

    while queue:
        xi, xj = queue.pop(0)
        revised = False
        new_dom = []
        for vx in working_domains[xi]:
            if any(_binary_arc_compatible(vx, vy, max_consecutive_per_day) for vy in working_domains[xj]):
                new_dom.append(vx)
            else:
                revised = True
                pruned_count += 1
        if revised:
            working_domains[xi] = new_dom
            if len(ac3_trace) < 40:
                ac3_trace.append(
                    {
                        "Arc": f"{xi} -> {xj}",
                        "Remaining Values": len(new_dom),
                        "Status": "Domain wiped out!" if not new_dom else "Pruned incompatible value(s)",
                    }
                )
            if not new_dom:
                return working_domains, False, pruned_count, ac3_trace
            for xk in var_ids:
                if xk != xi and xk != xj:
                    queue.append((xk, xi))

    return working_domains, True, pruned_count, ac3_trace


def solve_csp_timetable(
    subjects,
    unavailable_slots=None,
    preferred_time="Evening (17:00 - 18:30)",
    max_consecutive_per_day=2,
    active_days=None,
    active_slots=None,
    max_backtracks=5000,
    use_ac3=True,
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

    # Node Consistency (Unary Constraints) + value ordering
    initial_domains, node_pruned = apply_node_consistency(variables, all_valid_slots)
    for var in variables:
        initial_domains[var["var_id"]].sort(
            key=lambda ds: (
                0 if ds[1] == preferred_time else 1,
                DAY_INDEX[ds[0]],
                SLOT_INDEX[ds[1]],
            )
        )

    propagation_summary = {
        "node_consistency_pruned": node_pruned,
        "ac3_enabled": use_ac3,
        "ac3_pruned": 0,
        "ac3_consistent": True,
        "ac3_trace": [],
    }

    # Arc Consistency (AC-3) before backtracking search
    if use_ac3 and all(initial_domains[v["var_id"]] for v in variables):
        initial_domains, ac3_ok, ac3_pruned, ac3_trace = apply_ac3(
            variables, initial_domains, max_consecutive_per_day
        )
        propagation_summary.update(
            {
                "ac3_pruned": ac3_pruned,
                "ac3_consistent": ac3_ok,
                "ac3_trace": ac3_trace,
            }
        )
        if not ac3_ok:
            return {
                "algorithm": "Constraint Satisfaction Problem (CSP)",
                "found": False,
                "reason": "AC-3 Arc Consistency proved no valid solution exists (domain wiped out before search).",
                "variables": variables,
                "initial_domains": initial_domains,
                "constraints_summary": constraints_summary,
                "propagation_summary": propagation_summary,
                "assignment": {},
                "score": 0.0,
                "breakdown": {"is_valid": False},
                "trace_steps": [],
                "backtracks": 0,
                "nodes_visited": 0,
                "execution_time_ms": round((time.perf_counter() - start_time) * 1000, 4),
            }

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
            "propagation_summary": propagation_summary,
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
            "propagation_summary": propagation_summary,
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
            "propagation_summary": propagation_summary,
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
        "propagation_summary": propagation_summary,
        "assignment": solution,
        "score": score,
        "breakdown": breakdown,
        "trace_steps": trace_steps,
        "backtracks": stats["backtracks"],
        "nodes_visited": stats["nodes_visited"],
        "execution_time_ms": elapsed_ms,
    }


def solve_n_queens_csp(n=4):
    """
    Solve the N-Queens problem using CSP Backtracking + Forward Checking
    (Lab 11 Graded Task 1: 4-Queens Problem).

    Variables: columns 0..n-1. Domains: rows 0..n-1.
    Binary constraints: no two queens share the same row or diagonal.
    """
    variables = list(range(n))
    initial_domains = {col: list(range(n)) for col in variables}
    backtracks = 0
    trace = []

    def is_safe(col, row, assignment):
        for other_col, other_row in assignment.items():
            if other_row == row or abs(other_row - row) == abs(other_col - col):
                return False
        return True

    def backtrack(assignment, domains):
        nonlocal backtracks
        if len(assignment) == n:
            return dict(assignment)
        col = min((c for c in variables if c not in assignment), key=lambda c: len(domains[c]))
        for row in domains[col]:
            if not is_safe(col, row, assignment):
                continue
            assignment[col] = row
            new_domains = {}
            wiped = False
            for other in variables:
                if other not in assignment:
                    filtered = [r for r in domains[other] if is_safe(other, r, assignment)]
                    if not filtered:
                        wiped = True
                        break
                    new_domains[other] = filtered
            if len(trace) < 30:
                trace.append(
                    {
                        "Step": len(trace) + 1,
                        "Column": f"Q{col + 1}",
                        "Tried Row": row + 1,
                        "Status": "Backtrack (FC wiped domain)" if wiped else "Consistent",
                    }
                )
            if not wiped:
                res = backtrack(assignment, new_domains)
                if res is not None:
                    return res
            backtracks += 1
            del assignment[col]
        return None

    solution = backtrack({}, initial_domains)
    return {
        "n": n,
        "found": solution is not None,
        "assignment": solution or {},
        "backtracks": backtracks,
        "trace": trace,
    }
