"""Module 3: Campus Navigator for COMSATS University Islamabad (Islamabad Campus)."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from algorithms.astar import astar_search
from algorithms.bfs import bfs_search
from algorithms.dfs import dfs_recursive_search, dfs_search, find_connected_components
from algorithms.ids import ids_search
from algorithms.ucs import ucs_search
from services.campus_graph import (
    CAMPUS_LOCATIONS,
    CUI_CAMPUS_INFO,
    SCHEMATIC_EDGES,
    get_campus_graph,
    get_campus_positions,
    get_edges_summary,
    get_google_maps_embed_info,
)
from services.ui_helpers import render_page_header


ALGORITHM_OPTIONS = [
    "Breadth-First Search (BFS)",
    "Depth-First Search (DFS)",
    "Iterative Deepening Search (IDS)",
    "Uniform Cost Search (UCS)",
    "A* Search",
]


def _run_selected_algorithm(algo_name, graph, positions, start, goal, astar_metric="euclidean"):
    """Dispatch to the chosen manual search algorithm."""
    if algo_name == "Breadth-First Search (BFS)":
        return bfs_search(graph, start, goal)
    if algo_name == "Depth-First Search (DFS)":
        return dfs_search(graph, start, goal)
    if algo_name == "Iterative Deepening Search (IDS)":
        return ids_search(graph, start, goal)
    if algo_name == "Uniform Cost Search (UCS)":
        return ucs_search(graph, start, goal)
    return astar_search(graph, positions, start, goal, metric=astar_metric)


def _build_campus_graph_figure(positions, start, goal, result):
    """Build an interactive Plotly node-and-edge figure highlighting route and explored nodes."""
    path = result.get("path", [])
    visited = set(result.get("visited_order", []))
    path_set = set(path)
    route_edges = set()
    for i in range(len(path) - 1):
        route_edges.add((path[i], path[i + 1]))
        route_edges.add((path[i + 1], path[i]))

    fig = go.Figure()

    # Draw base schematic edges
    base_x, base_y = [], []
    route_x, route_y = [], []
    mid_x, mid_y, mid_text = [], [], []

    for u, v, weight in SCHEMATIC_EDGES:
        x0, y0 = positions[u]
        x1, y1 = positions[v]
        if (u, v) in route_edges:
            route_x.extend([x0, x1, None])
            route_y.extend([y0, y1, None])
        else:
            base_x.extend([x0, x1, None])
            base_y.extend([y0, y1, None])

        mid_x.append((x0 + x1) / 2)
        mid_y.append((y0 + y1) / 2)
        mid_text.append(f"{weight}")

    fig.add_trace(
        go.Scatter(
            x=base_x,
            y=base_y,
            mode="lines",
            line=dict(width=1.8, color="#CBD5E1"),
            hoverinfo="none",
            name="Approximate Connection",
        )
    )

    if route_x:
        fig.add_trace(
            go.Scatter(
                x=route_x,
                y=route_y,
                mode="lines",
                line=dict(width=4.5, color="#2563EB"),
                hoverinfo="none",
                name="Calculated Route",
            )
        )

    # Edge weight labels
    fig.add_trace(
        go.Scatter(
            x=mid_x,
            y=mid_y,
            mode="text",
            text=mid_text,
            textfont=dict(size=10, color="#475569"),
            hoverinfo="none",
            showlegend=False,
        )
    )

    # Group nodes by state for clean legend & coloring
    groups = {
        "Start Node": {"color": "#16A34A", "size": 20, "nodes": []},
        "Destination Node": {"color": "#DC2626", "size": 20, "nodes": []},
        "Final Route Node": {"color": "#2563EB", "size": 16, "nodes": []},
        "Explored Node": {"color": "#F59E0B", "size": 14, "nodes": []},
        "Unvisited Node": {"color": "#64748B", "size": 12, "nodes": []},
    }

    for node_name in CAMPUS_LOCATIONS:
        if node_name == start:
            groups["Start Node"]["nodes"].append(node_name)
        elif node_name == goal:
            groups["Destination Node"]["nodes"].append(node_name)
        elif node_name in path_set:
            groups["Final Route Node"]["nodes"].append(node_name)
        elif node_name in visited:
            groups["Explored Node"]["nodes"].append(node_name)
        else:
            groups["Unvisited Node"]["nodes"].append(node_name)

    for group_label, cfg in groups.items():
        if not cfg["nodes"]:
            continue
        nx = [positions[n][0] for n in cfg["nodes"]]
        ny = [positions[n][1] for n in cfg["nodes"]]
        hover = [
            f"<b>{n}</b><br>{CAMPUS_LOCATIONS[n]['category']}<br>{CAMPUS_LOCATIONS[n]['description']}"
            for n in cfg["nodes"]
        ]
        fig.add_trace(
            go.Scatter(
                x=nx,
                y=ny,
                mode="markers+text",
                marker=dict(size=cfg["size"], color=cfg["color"], line=dict(width=2, color="#FFFFFF")),
                text=cfg["nodes"],
                textposition="top center",
                textfont=dict(size=10, color="#0F172A"),
                hovertext=hover,
                hoverinfo="text",
                name=group_label,
            )
        )

    fig.update_layout(
        title="Separate AI Search Graph (Schematic CUI Islamabad Campus Representation)",
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-1.0, 10.5]),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-0.8, 8.2]),
        height=490,
        margin=dict(l=15, r=15, t=60, b=15),
        plot_bgcolor="#F8FAFC",
    )
    return fig


def render_campus_navigator_page():
    """Render the Google Maps campus view and the separate 5-algorithm AI Navigator."""
    render_page_header(
        "Campus Navigator — COMSATS University Islamabad",
        f"{CUI_CAMPUS_INFO['name']} | {CUI_CAMPUS_INFO['address']}",
    )

    st.info(
        "**Architecture & Data Transparency:** Google Maps below displays the real campus interactively "
        "without scraping or storing Google Maps data. The AI Search Graph (BFS, DFS, IDS, UCS, A*) runs "
        "**separately** using verified CUI Islamabad building names and clearly marked approximate schematic connections."
    )

    # ------------------------------------------------------------------
    # Section 1: Real Campus View (Google Maps) with Offline Fallback
    # ------------------------------------------------------------------
    with st.expander("Interactive Google Map — COMSATS University Islamabad (Park Road, Tarlai Kalan)", expanded=True):
        m_col1, m_col2, m_col3 = st.columns([1.2, 1.2, 1.4])
        with m_col1:
            map_type_label = st.radio("Map View", ["Satellite", "Road Map"], horizontal=True)
        with m_col2:
            offline_mode = st.checkbox(
                "Offline / Google Maps Unavailable Mode",
                value=False,
                help="Demonstrates that CampusMind AI navigation keeps working even if Google Maps cannot load.",
            )
        with m_col3:
            embed_info = get_google_maps_embed_info(
                map_type="satellite" if map_type_label == "Satellite" else "roadmap"
            )
            st.caption(f"Integration: **{embed_info['mode']}**")
            st.markdown(f"[Open COMSATS Islamabad in Google Maps]({embed_info['external_link']})")

        if offline_mode:
            st.warning(
                f"Google Maps display is paused/unavailable. Showing verified campus reference locally: "
                f"**{CUI_CAMPUS_INFO['name']}**, {CUI_CAMPUS_INFO['address']} "
                f"(Junaid Zaidi Library approx. coordinates: {CUI_CAMPUS_INFO['verified_library_coords']}). "
                f"All AI search algorithms below continue working offline."
            )
        else:
            iframe_html = f"""
            <iframe
                src="{embed_info['embed_url']}"
                width="100%"
                height="360"
                style="border:1px solid #CBD5E1; border-radius:10px;"
                loading="lazy"
                referrerpolicy="no-referrer-when-downgrade"
                allowfullscreen>
            </iframe>
            """
            components.html(iframe_html, height=375)

    # ------------------------------------------------------------------
    # Section 2: AI Search Route Planner (Separate Schematic Graph)
    # ------------------------------------------------------------------
    st.subheader("AI Search Route Finder (Separate Campus Graph)")

    location_names = list(CAMPUS_LOCATIONS.keys())
    default_start_idx = location_names.index("Gate 1 (Main Gate)")
    default_goal_idx = location_names.index("Junaid Zaidi Library")

    c1, c2, c3, c4 = st.columns([1.2, 1.2, 1.3, 0.9])
    with c1:
        start_node = st.selectbox("Starting Location", location_names, index=default_start_idx)
    with c2:
        goal_node = st.selectbox("Destination", location_names, index=default_goal_idx)
    with c3:
        selected_algo = st.selectbox("Search Algorithm", ALGORITHM_OPTIONS)
    with c4:
        heuristic_metric = st.selectbox(
            "A* Heuristic",
            ["euclidean", "manhattan", "diagonal", "dijkstra"],
            disabled=(selected_algo != "A* Search"),
            help="dijkstra uses h(n) = 0; diagonal uses 8-direction octile distance (Lab 07).",
        )

    graph = get_campus_graph()
    positions = get_campus_positions()
    result = _run_selected_algorithm(selected_algo, graph, positions, start_node, goal_node, heuristic_metric)

    # Key metrics for selected algorithm
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Route Found", "Yes" if result["found"] else "No")
    k2.metric("Hops (Edges)", result["hops"])
    k3.metric("Schematic Cost", result["total_cost"])
    k4.metric("Nodes Explored", result["nodes_explored"])
    k5.metric("Time (ms)", result["execution_time_ms"])

    if result["found"]:
        st.success("**Calculated Route:** " + "  →  ".join(result["path"]))
    else:
        st.error(f"No route found between **{start_node}** and **{goal_node}**.")

    st.caption(
        f"**Explored / Visited Order:** {'  →  '.join(result['visited_order']) or 'None'}  \n"
        f"**Optimality Note:** {result['optimal_note']}"
    )

    # Graph visualization
    fig = _build_campus_graph_figure(positions, start_node, goal_node, result)
    st.plotly_chart(fig, width="stretch")

    # Algorithm-specific trace details
    if selected_algo == "Breadth-First Search (BFS)" and result.get("node_levels"):
        with st.expander("BFS Node Levels from Start (Lab 03: level[child] = level[parent] + 1)"):
            level_df = pd.DataFrame(
                [{"Location": node, "BFS Level (Depth)": lvl} for node, lvl in result["node_levels"].items()]
            ).sort_values(["BFS Level (Depth)", "Location"])
            st.dataframe(level_df, width="stretch", hide_index=True)

    if selected_algo == "Depth-First Search (DFS)":
        with st.expander("Recursive DFS & Campus Graph Connected Components (Lab 04)"):
            rec_res = dfs_recursive_search(graph, start_node, goal_node)
            comp_info = find_connected_components(graph)
            st.write(f"**Recursive DFS Route:** {' → '.join(rec_res['path']) if rec_res['found'] else 'Not found'} (cost `{rec_res['total_cost']}`, explored `{rec_res['nodes_explored']}`)")
            st.write(f"**Connected Components:** `{comp_info['count']}` (Fully connected? `{'Yes' if comp_info['is_fully_connected'] else 'No'}`)")

    if selected_algo == "Iterative Deepening Search (IDS)" and result.get("iterations"):
        with st.expander("IDS Depth-Limited Iterations Breakdown", expanded=True):
            iter_df = pd.DataFrame(
                [
                    {
                        "Depth Limit": it["depth_limit"],
                        "Nodes Checked": it["nodes_checked"],
                        "Goal Found?": "Yes" if it["found_at_limit"] else "No",
                        "Visited Order in Iteration": " → ".join(it["visited_in_iteration"]),
                    }
                    for it in result["iterations"]
                ]
            )
            st.dataframe(iter_df, width="stretch", hide_index=True)

    if selected_algo == "A* Search" and result.get("node_metrics"):
        with st.expander(f"A* Evaluation Table: f(n) = g(n) + h(n) [{heuristic_metric.title()}]", expanded=True):
            st.dataframe(pd.DataFrame(result["node_metrics"]), width="stretch", hide_index=True)

    # ------------------------------------------------------------------
    # Section 3: Independent Comparison of All 5 Algorithms
    # ------------------------------------------------------------------
    st.divider()
    st.subheader(f"Algorithm Comparison: {start_node} → {goal_node}")

    all_results = [
        bfs_search(graph, start_node, goal_node),
        dfs_search(graph, start_node, goal_node),
        ids_search(graph, start_node, goal_node),
        ucs_search(graph, start_node, goal_node),
        astar_search(graph, positions, start_node, goal_node, metric="euclidean"),
    ]

    comp_df = pd.DataFrame(
        [
            {
                "Algorithm": r["algorithm"],
                "Found": "Yes" if r["found"] else "No",
                "Hops": r["hops"],
                "Schematic Cost": r["total_cost"],
                "Nodes Explored": r["nodes_explored"],
                "Time (ms)": r["execution_time_ms"],
                "Optimality": r["optimal_note"],
                "Path": " → ".join(r["path"]),
            }
            for r in all_results
        ]
    )
    st.dataframe(comp_df, width="stretch", hide_index=True)

    c_chart1, c_chart2 = st.columns(2)
    with c_chart1:
        fig_exp = px.bar(
            comp_df,
            x="Algorithm",
            y="Nodes Explored",
            color="Algorithm",
            title="Nodes Explored per Algorithm",
        )
        fig_exp.update_layout(showlegend=False, height=300, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig_exp, width="stretch")

    with c_chart2:
        fig_cost = px.bar(
            comp_df,
            x="Algorithm",
            y="Schematic Cost",
            color="Algorithm",
            title="Total Schematic Cost per Algorithm",
        )
        fig_cost.update_layout(showlegend=False, height=300, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig_cost, width="stretch")

    # ------------------------------------------------------------------
    # Section 4: Verified Locations vs Approximate Schematic Connections
    # ------------------------------------------------------------------
    with st.expander("Campus Graph Reference (Verified Locations vs Approximate Connections)"):
        st.markdown("#### Verified COMSATS Islamabad Locations")
        loc_df = pd.DataFrame(
            [
                {
                    "Location": name,
                    "Category": info["category"],
                    "Status": info["verification"],
                    "Notes": info["description"],
                }
                for name, info in CAMPUS_LOCATIONS.items()
            ]
        )
        st.dataframe(loc_df, width="stretch", hide_index=True)

        st.markdown("#### Approximate Schematic Connections (Pending Official Campus Layout Verification)")
        st.dataframe(pd.DataFrame(get_edges_summary()), width="stretch", hide_index=True)
