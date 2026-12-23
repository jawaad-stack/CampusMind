"""Manual Breadth-First Search (BFS) implementation using a queue."""

from collections import deque
import time


def calculate_path_cost(graph, path):
    """Sum edge weights along a path on an adjacency dictionary {node: [(neighbor, cost), ...]}."""
    if not path or len(path) < 2:
        return 0.0
    total = 0.0
    for i in range(len(path) - 1):
        current_node = path[i]
        next_node = path[i + 1]
        for neighbor, weight in graph.get(current_node, []):
            if neighbor == next_node:
                total += weight
                break
    return round(total, 2)


def bfs_search(graph, start, goal):
    """
    Find a route from start to goal using Breadth-First Search (FIFO queue).

    BFS explores nodes level by level and guarantees the path with the fewest edges
    in an unweighted graph (not necessarily the lowest weighted cost).
    """
    start_time = time.perf_counter()

    if start not in graph or goal not in graph:
        return {
            "algorithm": "Breadth-First Search (BFS)",
            "found": False,
            "path": [],
            "visited_order": [],
            "nodes_explored": 0,
            "hops": 0,
            "total_cost": 0.0,
            "node_levels": {},
            "execution_time_ms": round((time.perf_counter() - start_time) * 1000, 4),
            "optimal_note": "Optimal for fewest edges (unweighted), not weighted distance.",
        }

    queue = deque([start])
    visited = {start}
    parent = {start: None}
    levels = {start: 0}
    visited_order = []

    found = False
    while queue:
        current = queue.popleft()
        visited_order.append(current)

        if current == goal:
            found = True
            break

        for neighbor, _cost in graph.get(current, []):
            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current
                levels[neighbor] = levels[current] + 1
                queue.append(neighbor)

    path = []
    if found:
        node = goal
        while node is not None:
            path.append(node)
            node = parent[node]
        path.reverse()

    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 4)
    return {
        "algorithm": "Breadth-First Search (BFS)",
        "found": found,
        "path": path,
        "visited_order": visited_order,
        "nodes_explored": len(visited_order),
        "hops": max(len(path) - 1, 0),
        "total_cost": calculate_path_cost(graph, path),
        "node_levels": levels,
        "execution_time_ms": elapsed_ms,
        "optimal_note": "Optimal for fewest edges (unweighted); ignores edge weights.",
    }
