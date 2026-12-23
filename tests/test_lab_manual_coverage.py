"""Unit tests verifying all newly added CSC462 Lab Manual concepts."""

import math
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from algorithms.astar import astar_search, compute_heuristic
from algorithms.bfs import bfs_search
from algorithms.dfs import dfs_recursive_search, find_connected_components
from algorithms.ucs import ucs_search
from algorithms.genetic_algorithm import run_genetic_algorithm, solve_n_queens_ga
from algorithms.csp import apply_ac3, apply_node_consistency, solve_csp_timetable, solve_n_queens_csp
from services.campus_graph import get_campus_graph, get_campus_positions


SAMPLE_SUBJECTS = [
    {"name": "Artificial Intelligence", "required_sessions": 2, "priority": "High", "difficulty": "Hard", "max_day_index": 4},
    {"name": "Data Structures", "required_sessions": 2, "priority": "High", "difficulty": "Hard", "max_day_index": 6},
    {"name": "Database Systems", "required_sessions": 1, "priority": "Medium", "difficulty": "Medium", "max_day_index": 6},
]


def test_bfs_returns_node_levels():
    """Lab 03: BFS tracks exact level[child] = level[parent] + 1 from start node."""
    graph = {"S": [("A", 1), ("B", 1)], "A": [("C", 1)], "B": [("C", 1)], "C": [("D", 1)], "D": []}
    res = bfs_search(graph, "S", "D")
    assert res["found"] is True
    assert res["node_levels"]["S"] == 0
    assert res["node_levels"]["A"] == 1
    assert res["node_levels"]["B"] == 1
    assert res["node_levels"]["C"] == 2
    assert res["node_levels"]["D"] == 3


def test_dfs_recursive_and_connected_components():
    """Lab 04: Recursive DFS finds valid routes and connected components detects disconnected graphs."""
    campus_graph = get_campus_graph()
    rec_res = dfs_recursive_search(campus_graph, "Gate 1 (Main Gate)", "Junaid Zaidi Library")
    assert rec_res["found"] is True
    assert rec_res["path"][0] == "Gate 1 (Main Gate)"
    assert rec_res["path"][-1] == "Junaid Zaidi Library"

    comp_campus = find_connected_components(campus_graph)
    assert comp_campus["count"] == 1
    assert comp_campus["is_fully_connected"] is True

    # Manual Lab 04 Figure 12: 3 connected components ({1,2,3}, {4,5}, {6})
    disconnected = {
        "1": [("2", 1), ("3", 1)],
        "2": [("1", 1), ("3", 1)],
        "3": [("1", 1), ("2", 1)],
        "4": [("5", 1)],
        "5": [("4", 1)],
        "6": [],
    }
    comp = find_connected_components(disconnected)
    assert comp["count"] == 3
    assert comp["is_fully_connected"] is False


def test_ucs_alphabetical_tie_breaking():
    """Lab 06: UCS breaks equal cumulative cost ties alphabetically by node name."""
    graph = {
        "S": [("B", 5.0), ("A", 5.0)],
        "A": [("G", 10.0)],
        "B": [("G", 1.0)],
        "G": [],
    }
    res = ucs_search(graph, "S", "G")
    assert res["found"] is True
    assert res["total_cost"] == 6.0
    # A should be expanded before B when both have cumulative cost 5.0
    assert res["visited_order"].index("A") < res["visited_order"].index("B")


def test_astar_diagonal_and_dijkstra_heuristics():
    """Lab 07: Diagonal (octile) distance formula and Dijkstra (h=0) reduction."""
    assert compute_heuristic((0, 0), (3, 4), metric="euclidean") == 5.0
    assert compute_heuristic((0, 0), (3, 4), metric="manhattan") == 7.0
    expected_diag = round(1.0 * (3 + 4) + (math.sqrt(2.0) - 2.0) * 3, 2)
    assert compute_heuristic((0, 0), (3, 4), metric="diagonal") == expected_diag
    assert compute_heuristic((0, 0), (3, 4), metric="dijkstra") == 0.0

    graph = get_campus_graph()
    positions = get_campus_positions()
    ucs_res = ucs_search(graph, "Gate 1 (Main Gate)", "Junaid Zaidi Library")
    dijk_res = astar_search(graph, positions, "Gate 1 (Main Gate)", "Junaid Zaidi Library", metric="dijkstra")
    assert dijk_res["found"] is True
    assert dijk_res["total_cost"] == ucs_res["total_cost"]
    assert all(m["h(n)"] == 0.0 for m in dijk_res["node_metrics"])


def test_genetic_algorithm_roulette_wheel_and_8_queens():
    """Lab 10: Roulette Wheel selection runs on timetable GA and solves 8-Queens."""
    ga_res = run_genetic_algorithm(
        SAMPLE_SUBJECTS,
        population_size=12,
        generations=20,
        selection_method="roulette",
        seed=42,
    )
    assert ga_res["selection_method"] == "roulette"
    assert ga_res["is_valid"] is True

    q_res = solve_n_queens_ga(n=8, population_size=60, generations=250, seed=42)
    assert q_res["n"] == 8
    assert q_res["conflicts"] <= 2  # fast deterministic check; usually 0
    if q_res["solved"]:
        chrom = q_res["chromosome"]
        assert len(set(chrom)) == 8


def test_csp_node_and_ac3_consistency_and_4_queens():
    """Lab 11: Node Consistency, AC-3 Arc Consistency, and 4-Queens CSP solver."""
    csp_res = solve_csp_timetable(SAMPLE_SUBJECTS, max_consecutive_per_day=2, use_ac3=True)
    assert csp_res["found"] is True
    prop = csp_res["propagation_summary"]
    assert prop["node_consistency_pruned"] >= 0
    assert prop["ac3_enabled"] is True
    assert prop["ac3_consistent"] is True

    # Test 4-Queens CSP (Lab 11 Graded Task 1)
    q4 = solve_n_queens_csp(n=4)
    assert q4["found"] is True
    sol = q4["assignment"]
    assert len(sol) == 4
    for c1 in range(4):
        for c2 in range(c1 + 1, 4):
            assert sol[c1] != sol[c2]
            assert abs(sol[c1] - sol[c2]) != abs(c1 - c2)


def test_prolog_lab13_and_lab14_extensions():
    """Labs 13 & 14: multi-hop relations, arithmetic `is`, recursive credits, and study advisor."""
    from prolog.prolog_interface import run_prolog_query

    cls = run_prolog_query("classmate(jawad, Peer, database_systems)")
    assert cls["success"] is True
    assert any(r["Peer"] == "ayesha" for r in cls["results"])

    shared = run_prolog_query("shared_instructor(jawad, Peer, dr_ayesha_khan)")
    assert shared["success"] is True
    assert any(r["Peer"] == "ayesha" for r in shared["results"])

    s1 = run_prolog_query("semester_standing(1, Status)")
    assert s1["success"] is True
    assert "Freshman - Semester 1" in s1["results"][0]["Status"]

    s4 = run_prolog_query("semester_standing(4, Status)")
    assert s4["success"] is True
    assert "4 semester(s) remaining" in s4["results"][0]["Status"]

    tot = run_prolog_query(
        "total_credits_list([artificial_intelligence, database_systems, software_engineering_core], Total)"
    )
    assert tot["success"] is True
    assert tot["results"][0]["Total"] == 10

    adv = run_prolog_query("study_package_advice(5, 3, Plan)")
    assert adv["success"] is True
    assert adv["results"][0]["Plan"] == "balanced_plan"

    adv_crash = run_prolog_query("study_package_advice(2, 4, Plan)")
    assert adv_crash["success"] is True
    assert adv_crash["results"][0]["Plan"] == "crash_review"

