"""Manual Hill Climbing implementations (Simple, Steepest-Ascent, Stochastic) for timetable optimization."""

import random
import time

from services.timetable_service import (
    DAYS_OF_WEEK,
    TIME_SLOTS,
    build_session_variables,
    evaluate_timetable,
    get_valid_slots,
)


def create_initial_timetable(
    subjects,
    unavailable_slots=None,
    active_days=None,
    active_slots=None,
    seed=42,
    allow_imperfect_start=True,
):
    """
    Create a starting timetable assignment for Hill Climbing optimization.
    All required session variables are always preserved.
    """
    rng = random.Random(seed)
    variables = build_session_variables(subjects)
    all_slots = [
        (d, s)
        for d in (active_days or DAYS_OF_WEEK)
        for s in (active_slots or TIME_SLOTS)
    ]
    valid_slots = get_valid_slots(unavailable_slots, active_days=active_days, active_slots=active_slots)
    pool = all_slots if allow_imperfect_start else (valid_slots or all_slots)

    assignment = {}
    for var in variables:
        assignment[var["var_id"]] = rng.choice(pool)
    return variables, assignment


def _generate_neighbors(current_assignment, candidate_slots):
    """Generate neighboring timetables by reassigning one session to another candidate slot."""
    neighbors = []
    for var_id, current_slot in current_assignment.items():
        for new_slot in candidate_slots:
            if new_slot != current_slot:
                neighbor = dict(current_assignment)
                neighbor[var_id] = new_slot
                neighbors.append(neighbor)
    return neighbors


def run_hill_climbing(
    subjects,
    variant="Steepest-Ascent Hill Climbing",
    unavailable_slots=None,
    preferred_time="Evening (17:00 - 18:30)",
    max_consecutive_per_day=2,
    active_days=None,
    active_slots=None,
    initial_assignment=None,
    max_iterations=50,
    seed=42,
):
    """
    Optimize a weekly study timetable using the selected Hill Climbing variant:
    - Simple Hill Climbing: picks the first improving neighbor.
    - Steepest-Ascent Hill Climbing: evaluates all neighbors and picks the best improvement.
    - Stochastic Hill Climbing: picks randomly among improving neighbors.
    """
    start_time = time.perf_counter()
    rng = random.Random(seed)

    variables = build_session_variables(subjects)
    valid_slots = get_valid_slots(unavailable_slots, active_days=active_days, active_slots=active_slots)

    if not variables or not valid_slots:
        return {
            "algorithm": variant,
            "initial_assignment": {},
            "initial_score": 0.0,
            "initial_breakdown": {"is_valid": False},
            "final_assignment": {},
            "final_score": 0.0,
            "final_breakdown": {"is_valid": False},
            "is_valid": False,
            "score_history": [],
            "iterations": 0,
            "reached_local_optimum": True,
            "explanation": "Cannot run Hill Climbing without study sessions and available slots.",
            "variables": variables,
            "execution_time_ms": round((time.perf_counter() - start_time) * 1000, 4),
        }

    if initial_assignment is not None:
        current = dict(initial_assignment)
    else:
        _, current = create_initial_timetable(
            subjects,
            unavailable_slots=unavailable_slots,
            active_days=active_days,
            active_slots=active_slots,
            seed=seed,
            allow_imperfect_start=True,
        )

    initial_snapshot = dict(current)
    initial_score, initial_breakdown = evaluate_timetable(
        current,
        variables,
        unavailable_slots=unavailable_slots,
        preferred_time=preferred_time,
        max_consecutive_per_day=max_consecutive_per_day,
    )

    current_score = initial_score
    current_breakdown = initial_breakdown
    score_history = [{"Iteration": 0, "Score": current_score, "Conflicts": current_breakdown["conflicts"]}]
    reached_local_optimum = False
    iterations_done = 0

    for step in range(1, max_iterations + 1):
        neighbors = _generate_neighbors(current, valid_slots)
        if not neighbors:
            reached_local_optimum = True
            break

        chosen_neighbor = None
        chosen_score = current_score
        chosen_breakdown = current_breakdown

        if variant == "Simple Hill Climbing":
            rng.shuffle(neighbors)
            for nb in neighbors:
                nb_score, nb_bd = evaluate_timetable(
                    nb,
                    variables,
                    unavailable_slots=unavailable_slots,
                    preferred_time=preferred_time,
                    max_consecutive_per_day=max_consecutive_per_day,
                )
                if nb_score > current_score:
                    chosen_neighbor = nb
                    chosen_score = nb_score
                    chosen_breakdown = nb_bd
                    break

        elif variant == "Stochastic Hill Climbing":
            improving = []
            for nb in neighbors:
                nb_score, nb_bd = evaluate_timetable(
                    nb,
                    variables,
                    unavailable_slots=unavailable_slots,
                    preferred_time=preferred_time,
                    max_consecutive_per_day=max_consecutive_per_day,
                )
                if nb_score > current_score:
                    improving.append((nb, nb_score, nb_bd))
            if improving:
                chosen_neighbor, chosen_score, chosen_breakdown = rng.choice(improving)

        else:  # Steepest-Ascent Hill Climbing
            for nb in neighbors:
                nb_score, nb_bd = evaluate_timetable(
                    nb,
                    variables,
                    unavailable_slots=unavailable_slots,
                    preferred_time=preferred_time,
                    max_consecutive_per_day=max_consecutive_per_day,
                )
                if nb_score > chosen_score:
                    chosen_neighbor = nb
                    chosen_score = nb_score
                    chosen_breakdown = nb_bd

        if chosen_neighbor is None:
            reached_local_optimum = True
            break

        current = chosen_neighbor
        current_score = chosen_score
        current_breakdown = chosen_breakdown
        iterations_done = step
        score_history.append(
            {
                "Iteration": step,
                "Score": current_score,
                "Conflicts": current_breakdown["conflicts"],
            }
        )

    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 4)
    return {
        "algorithm": variant,
        "initial_assignment": initial_snapshot,
        "initial_score": initial_score,
        "initial_breakdown": initial_breakdown,
        "final_assignment": current,
        "final_score": current_score,
        "final_breakdown": current_breakdown,
        "is_valid": current_breakdown["is_valid"],
        "score_history": score_history,
        "iterations": iterations_done,
        "reached_local_optimum": reached_local_optimum,
        "explanation": (
            f"{variant} improved score from {initial_score} to {current_score} in {iterations_done} iteration(s). "
            + (
                "Stopped because no single-move neighbor improved the score (local optimum reached; global optimum is not guaranteed)."
                if reached_local_optimum
                else "Reached iteration cap."
            )
        ),
        "variables": variables,
        "execution_time_ms": elapsed_ms,
    }
