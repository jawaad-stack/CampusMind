"""Manual A* Search implementation using f(n) = g(n) + h(n)."""

import heapq
import math
import time


def compute_heuristic(pos_a, pos_b, metric="euclidean"):
    """Calculate heuristic distance h(n) between two 2D coordinate tuples."""
    dx = abs(pos_a[0] - pos_b[0])
    dy = abs(pos_a[1] - pos_b[1])
    if metric == "manhattan":
        return round(dx + dy, 2)
    return round(math.hypot(dx, dy), 2)


def astar_search(graph, positions, start, goal, metric="euclidean"):
    """
    Find the minimum-cost route from start to goal using A* Search: f(n) = g(n) + h(n).

    g(n): actual cumulative cost from start to node n.
    h(n): heuristic estimate from node n to goal based on schematic coordinates.
    """
    start_time = time.perf_counter()

    if start not in graph or goal not in graph:
        return {
            "algorithm": "A* Search",
            "found": False,
            "path": [],
            "visited_order": [],
            "nodes_explored": 0,
            "hops": 0,
            "total_cost": 0.0,
            "node_metrics": [],
            "heuristic_metric": metric,
            "execution_time_ms": round((time.perf_counter() - start_time) * 1000, 4),
            "optimal_note": "Optimal when heuristic h(n) is admissible (never overestimates).",
        }

    goal_pos = positions.get(goal, (0.0, 0.0))
    start_h = compute_heuristic(positions.get(start, (0.0, 0.0)), goal_pos, metric=metric)

    counter = 0
    priority_queue = [(start_h, counter, 0.0, start)]
    best_g = {start: 0.0}
    parent = {start: None}
    expanded_order = []
    expanded_set = set()
    node_metrics = []
    found = False

    while priority_queue:
        f_val, _, g_val, current = heapq.heappop(priority_queue)

        if current in expanded_set or g_val > best_g.get(current, float("inf")):
            continue

        expanded_set.add(current)
        expanded_order.append(current)

        h_val = compute_heuristic(positions.get(current, (0.0, 0.0)), goal_pos, metric=metric)
        node_metrics.append(
            {
                "node": current,
                "g(n)": round(g_val, 2),
                "h(n)": round(h_val, 2),
                "f(n)": round(g_val + h_val, 2),
                "parent": parent[current] or "Start",
            }
        )

        if current == goal:
            found = True
            break

        for neighbor, edge_cost in graph.get(current, []):
            tentative_g = round(g_val + edge_cost, 4)
            if tentative_g < best_g.get(neighbor, float("inf")):
                best_g[neighbor] = tentative_g
                parent[neighbor] = current
                neighbor_h = compute_heuristic(positions.get(neighbor, (0.0, 0.0)), goal_pos, metric=metric)
                neighbor_f = round(tentative_g + neighbor_h, 4)
                counter += 1
                heapq.heappush(priority_queue, (neighbor_f, counter, tentative_g, neighbor))

    path = []
    if found:
        node = goal
        while node is not None:
            path.append(node)
            node = parent[node]
        path.reverse()

    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 4)
    return {
        "algorithm": "A* Search",
        "found": found,
        "path": path,
        "visited_order": expanded_order,
        "nodes_explored": len(expanded_order),
        "hops": max(len(path) - 1, 0),
        "total_cost": round(best_g[goal], 2) if found else 0.0,
        "node_metrics": node_metrics,
        "heuristic_metric": metric,
        "execution_time_ms": elapsed_ms,
        "optimal_note": "Optimal with admissible Euclidean heuristic.",
    }
