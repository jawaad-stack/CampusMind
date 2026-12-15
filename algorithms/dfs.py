"""Manual Depth-First Search (DFS) implementation using a stack."""

import time

from algorithms.bfs import calculate_path_cost


def dfs_search(graph, start, goal):
    """
    Find a route from start to goal using Depth-First Search (LIFO stack).

    DFS explores one branch as deeply as possible before backtracking.
    It does not guarantee the shortest path or fewest edges.
    """
    start_time = time.perf_counter()

    if start not in graph or goal not in graph:
        return {
            "algorithm": "Depth-First Search (DFS)",
            "found": False,
            "path": [],
            "visited_order": [],
            "nodes_explored": 0,
            "hops": 0,
            "total_cost": 0.0,
            "execution_time_ms": round((time.perf_counter() - start_time) * 1000, 4),
            "optimal_note": "Not optimal (depends on branch exploration order).",
        }

    stack = [(start, None)]
    visited = set()
    parent = {}
    visited_order = []
    found = False

    while stack:
        current, came_from = stack.pop()
        if current in visited:
            continue

        visited.add(current)
        parent[current] = came_from
        visited_order.append(current)

        if current == goal:
            found = True
            break

        # Push neighbors in reverse order so the first listed neighbor is explored first.
        neighbors = graph.get(current, [])
        for neighbor, _cost in reversed(neighbors):
            if neighbor not in visited:
                stack.append((neighbor, current))

    path = []
    if found:
        node = goal
        while node is not None:
            path.append(node)
            node = parent[node]
        path.reverse()

    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 4)
    return {
        "algorithm": "Depth-First Search (DFS)",
        "found": found,
        "path": path,
        "visited_order": visited_order,
        "nodes_explored": len(visited_order),
        "hops": max(len(path) - 1, 0),
        "total_cost": calculate_path_cost(graph, path),
        "execution_time_ms": elapsed_ms,
        "optimal_note": "Not optimal (explores deep branches first).",
    }
