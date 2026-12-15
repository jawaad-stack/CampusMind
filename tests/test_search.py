"""Unit and UI integration tests for Stage 4 Search Algorithms and Campus Navigator."""

import math
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from algorithms.astar import astar_search
from algorithms.bfs import bfs_search
from algorithms.dfs import dfs_search
from algorithms.ids import ids_search
from algorithms.ucs import ucs_search
from services.campus_graph import (
    SCHEMATIC_EDGES,
    get_campus_graph,
    get_campus_positions,
    get_google_maps_embed_info,
)


def test_cui_campus_route_all_five_algorithms():
    """Verify BFS, DFS, IDS, UCS, and A* all find valid routes on CUI Islamabad graph."""
    graph = get_campus_graph()
    positions = get_campus_positions()
    start = "Gate 1 (Main Gate)"
    goal = "Junaid Zaidi Library"

    results = [
        bfs_search(graph, start, goal),
        dfs_search(graph, start, goal),
        ids_search(graph, start, goal),
        ucs_search(graph, start, goal),
        astar_search(graph, positions, start, goal, metric="euclidean"),
    ]

    for res in results:
        assert res["found"] is True, f"{res['algorithm']} failed to find route"
        assert res["path"][0] == start
        assert res["path"][-1] == goal
        assert res["nodes_explored"] >= 1
        # Verify every step in the returned path is a valid edge
        for i in range(len(res["path"]) - 1):
            u, v = res["path"][i], res["path"][i + 1]
            neighbors = [n for n, _w in graph[u]]
            assert v in neighbors, f"Invalid edge {u} -> {v} in {res['algorithm']}"

    # BFS & IDS guarantee minimum hops (fewest edges)
    assert results[0]["hops"] == results[2]["hops"]
    # UCS & A* must find the exact same optimal weighted cost
    assert results[3]["total_cost"] == results[4]["total_cost"]
    assert results[4]["node_metrics"]
    assert results[2]["iterations"]


def test_start_equals_goal():
    """All 5 algorithms should handle start == goal cleanly with zero cost."""
    graph = get_campus_graph()
    positions = get_campus_positions()
    node = "Junaid Zaidi Library"

    for res in [
        bfs_search(graph, node, node),
        dfs_search(graph, node, node),
        ids_search(graph, node, node),
        ucs_search(graph, node, node),
        astar_search(graph, positions, node, node),
    ]:
        assert res["found"] is True
        assert res["path"] == [node]
        assert res["total_cost"] == 0.0
        assert res["hops"] == 0


def test_unreachable_destination_and_cycles():
    """Verify all 5 algorithms terminate cleanly when destination is unreachable in a cyclic graph."""
    cyclic_graph = {
        "A": [("B", 2.0), ("C", 2.0)],
        "B": [("A", 2.0), ("C", 2.0)],
        "C": [("A", 2.0), ("B", 2.0)],
        "Isolated": [],
    }
    positions = {
        "A": (0.0, 0.0),
        "B": (1.0, 0.0),
        "C": (0.5, 1.0),
        "Isolated": (10.0, 10.0),
    }

    for res in [
        bfs_search(cyclic_graph, "A", "Isolated"),
        dfs_search(cyclic_graph, "A", "Isolated"),
        ids_search(cyclic_graph, "A", "Isolated"),
        ucs_search(cyclic_graph, "A", "Isolated"),
        astar_search(cyclic_graph, positions, "A", "Isolated"),
    ]:
        assert res["found"] is False
        assert res["path"] == []


def test_ucs_and_astar_find_cheaper_weighted_path_than_bfs():
    """Verify UCS and A* prefer lower cumulative cost over fewer hops (and handle relaxation)."""
    weighted_graph = {
        "Start": [("DirectExpensive", 10.0), ("Step1", 1.0)],
        "DirectExpensive": [("Goal", 10.0)],
        "Step1": [("Step2", 1.0)],
        "Step2": [("Goal", 1.0)],
        "Goal": [],
    }
    positions = {
        "Start": (0.0, 0.0),
        "DirectExpensive": (1.5, 2.0),
        "Step1": (1.0, 0.0),
        "Step2": (2.0, 0.0),
        "Goal": (3.0, 0.0),
    }

    bfs_res = bfs_search(weighted_graph, "Start", "Goal")
    ucs_res = ucs_search(weighted_graph, "Start", "Goal")
    astar_res = astar_search(weighted_graph, positions, "Start", "Goal")

    assert bfs_res["path"] == ["Start", "DirectExpensive", "Goal"]
    assert bfs_res["total_cost"] == 20.0

    assert ucs_res["path"] == ["Start", "Step1", "Step2", "Goal"]
    assert ucs_res["total_cost"] == 3.0

    assert astar_res["path"] == ["Start", "Step1", "Step2", "Goal"]
    assert astar_res["total_cost"] == 3.0


def test_cui_schematic_edges_keep_astar_heuristic_admissible():
    """Ensure every schematic edge weight >= Euclidean distance so A* stays admissible."""
    positions = get_campus_positions()
    for u, v, weight in SCHEMATIC_EDGES:
        p1, p2 = positions[u], positions[v]
        euclid = math.hypot(p1[0] - p2[0], p1[1] - p2[1])
        assert weight >= euclid - 1e-9, f"Edge ({u}, {v}) weight {weight} < Euclidean {euclid:.2f}"


def test_google_maps_embed_respects_no_key_and_optional_key(monkeypatch):
    """Verify Google Maps embed works free without API key and uses Embed API if key is set."""
    monkeypatch.delenv("GOOGLE_MAPS_API_KEY", raising=False)
    no_key_info = get_google_maps_embed_info("satellite")
    assert no_key_info["uses_api_key"] is False
    assert "output=embed" in no_key_info["embed_url"]

    monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "TEST_KEY_123")
    key_info = get_google_maps_embed_info("roadmap")
    assert key_info["uses_api_key"] is True
    assert "maps/embed/v1/place" in key_info["embed_url"]


def test_campus_navigator_ui_runs_all_algorithms_and_offline_mode():
    """Render Campus Navigator in AppTest, switch algorithms, and toggle offline fallback."""
    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception

    radio = at.sidebar.radio[0]
    nav_opt = [opt for opt in radio.options if "Campus Navigator" in opt][0]
    radio.set_value(nav_opt).run()
    assert not at.exception

    # Switch algorithm to A* Search and test Offline Mode checkbox
    algo_select = at.selectbox[2]
    algo_select.set_value("A* Search").run()
    assert not at.exception

    offline_cb = at.checkbox[0]
    offline_cb.set_value(True).run()
    assert not at.exception
    assert len(at.warning) >= 1
