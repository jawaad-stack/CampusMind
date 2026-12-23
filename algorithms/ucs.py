"""Manual Uniform Cost Search (UCS) implementation using a priority queue."""

import heapq
import time


def ucs_search(graph, start, goal):
    """
    Find the minimum-cost route from start to goal using Uniform Cost Search.

    Expands the node with the lowest cumulative path cost g(n) first and updates
    discovered nodes whenever a cheaper path is found.
    """
    start_time = time.perf_counter()

    if start not in graph or goal not in graph:
        return {
            "algorithm": "Uniform Cost Search (UCS)",
            "found": False,
            "path": [],
            "visited_order": [],
            "nodes_explored": 0,
            "hops": 0,
            "total_cost": 0.0,
            "execution_time_ms": round((time.perf_counter() - start_time) * 1000, 4),
            "optimal_note": "Optimal for weighted graphs with non-negative edge costs.",
        }

    # Tie-break equal cumulative costs alphabetically by node name (Lab 06).
    priority_queue = [(0.0, start)]
    best_cost = {start: 0.0}
    parent = {start: None}
    expanded_order = []
    expanded_set = set()
    found = False

    while priority_queue:
        current_cost, current = heapq.heappop(priority_queue)

        # Skip outdated heap entries or already expanded nodes.
        if current in expanded_set or current_cost > best_cost.get(current, float("inf")):
            continue

        expanded_set.add(current)
        expanded_order.append(current)

        if current == goal:
            found = True
            break

        for neighbor, edge_cost in graph.get(current, []):
            new_cost = round(current_cost + edge_cost, 4)
            if new_cost < best_cost.get(neighbor, float("inf")):
                best_cost[neighbor] = new_cost
                parent[neighbor] = current
                heapq.heappush(priority_queue, (new_cost, neighbor))

    path = []
    if found:
        node = goal
        while node is not None:
            path.append(node)
            node = parent[node]
        path.reverse()

    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 4)
    return {
        "algorithm": "Uniform Cost Search (UCS)",
        "found": found,
        "path": path,
        "visited_order": expanded_order,
        "nodes_explored": len(expanded_order),
        "hops": max(len(path) - 1, 0),
        "total_cost": round(best_cost[goal], 2) if found else 0.0,
        "execution_time_ms": elapsed_ms,
        "optimal_note": "Optimal for weighted graphs (non-negative costs).",
    }
