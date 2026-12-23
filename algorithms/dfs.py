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


def dfs_recursive_search(graph, start, goal):
    """
    Find a route from start to goal using Recursive Depth-First Search (Lab 04).

    Matches the manual's recursive DFS formulation: mark node visited, then
    recursively explore each unvisited neighbor until the goal is found.
    """
    start_time = time.perf_counter()

    if start not in graph or goal not in graph:
        return {
            "algorithm": "Depth-First Search (Recursive DFS)",
            "found": False,
            "path": [],
            "visited_order": [],
            "nodes_explored": 0,
            "hops": 0,
            "total_cost": 0.0,
            "execution_time_ms": round((time.perf_counter() - start_time) * 1000, 4),
            "optimal_note": "Not optimal (recursive call-stack backtracking).",
        }

    visited = set()
    visited_order = []
    parent = {start: None}

    def _recurse(node):
        visited.add(node)
        visited_order.append(node)
        if node == goal:
            return True
        for neighbor, _cost in graph.get(node, []):
            if neighbor not in visited:
                parent[neighbor] = node
                if _recurse(neighbor):
                    return True
        return False

    found = _recurse(start)
    path = []
    if found:
        node = goal
        while node is not None:
            path.append(node)
            node = parent[node]
        path.reverse()

    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 4)
    return {
        "algorithm": "Depth-First Search (Recursive DFS)",
        "found": found,
        "path": path,
        "visited_order": visited_order,
        "nodes_explored": len(visited_order),
        "hops": max(len(path) - 1, 0),
        "total_cost": calculate_path_cost(graph, path),
        "execution_time_ms": elapsed_ms,
        "optimal_note": "Not optimal (recursive call-stack backtracking).",
    }


def find_connected_components(graph):
    """
    Identify all connected components in an undirected graph using DFS (Lab 04 application).

    Returns a dict with:
      - count: number of connected components
      - components: list of node lists (one per component)
      - is_fully_connected: True when count <= 1
    """
    visited = set()
    components = []

    def _dfs_collect(node, comp):
        stack = [node]
        visited.add(node)
        while stack:
            current = stack.pop()
            comp.append(current)
            for neighbor, _cost in graph.get(current, []):
                if neighbor not in visited:
                    visited.add(neighbor)
                    stack.append(neighbor)

    for node in graph:
        if node not in visited:
            component = []
            _dfs_collect(node, component)
            components.append(component)

    return {
        "count": len(components),
        "components": components,
        "is_fully_connected": len(components) <= 1,
    }
