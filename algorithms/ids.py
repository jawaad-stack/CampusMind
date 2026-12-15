"""Manual Iterative Deepening Search (IDS / IDDFS) implementation."""

import time

from algorithms.bfs import calculate_path_cost


def _depth_limited_dfs(graph, current, goal, limit, current_path, visited_in_iter):
    """Run recursive depth-limited DFS avoiding cycles along the active branch."""
    visited_in_iter.append(current)

    if current == goal:
        return list(current_path)

    if limit <= 0:
        return None

    for neighbor, _cost in graph.get(current, []):
        if neighbor not in current_path:
            current_path.append(neighbor)
            result = _depth_limited_dfs(graph, neighbor, goal, limit - 1, current_path, visited_in_iter)
            if result is not None:
                return result
            current_path.pop()

    return None


def ids_search(graph, start, goal, max_depth=None):
    """
    Find a route using Iterative Deepening Depth-First Search (IDS).

    Starts at depth limit 0 and increases the limit by 1 until the goal is found
    or max_depth is reached. Records every iteration for educational display.
    """
    start_time = time.perf_counter()

    if start not in graph or goal not in graph:
        return {
            "algorithm": "Iterative Deepening Search (IDS)",
            "found": False,
            "path": [],
            "visited_order": [],
            "nodes_explored": 0,
            "hops": 0,
            "total_cost": 0.0,
            "iterations": [],
            "execution_time_ms": round((time.perf_counter() - start_time) * 1000, 4),
            "optimal_note": "Optimal for fewest edges (unweighted), using DFS memory.",
        }

    limit_cap = max_depth if max_depth is not None else len(graph)
    iterations = []
    all_visited_unique = []
    final_path = []
    found = False

    for depth_limit in range(limit_cap + 1):
        visited_in_iter = []
        result_path = _depth_limited_dfs(graph, start, goal, depth_limit, [start], visited_in_iter)

        for node in visited_in_iter:
            if node not in all_visited_unique:
                all_visited_unique.append(node)

        iterations.append(
            {
                "depth_limit": depth_limit,
                "visited_in_iteration": visited_in_iter,
                "nodes_checked": len(visited_in_iter),
                "found_at_limit": result_path is not None,
            }
        )

        if result_path is not None:
            final_path = result_path
            found = True
            break

    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 4)
    total_checks = sum(it["nodes_checked"] for it in iterations)
    return {
        "algorithm": "Iterative Deepening Search (IDS)",
        "found": found,
        "path": final_path,
        "visited_order": all_visited_unique,
        "nodes_explored": total_checks,
        "hops": max(len(final_path) - 1, 0),
        "total_cost": calculate_path_cost(graph, final_path),
        "iterations": iterations,
        "execution_time_ms": elapsed_ms,
        "optimal_note": "Optimal for fewest edges (unweighted), ignores edge weights.",
    }
