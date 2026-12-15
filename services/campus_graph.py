"""
Separate AI navigation graph and Google Maps embed helper for
COMSATS University Islamabad (CUI), Islamabad Campus (Park Road, Tarlai Kalan).

IMPORTANT TRANSPARENCY NOTE:
- Building/facility names are based on verified CUI Islamabad references.
- Schematic graph coordinates (x, y) and edge weights are approximate schematic
  units created solely to demonstrate BFS, DFS, IDS, UCS, and A* without
  inventing GPS coordinates or exact walking distances in meters.
- Google Maps is displayed independently via an interactive iframe embed
  (zero scraping, zero copying of Google Maps data into SQLite).
"""

import math
import os
from urllib.parse import quote_plus


CUI_CAMPUS_INFO = {
    "name": "COMSATS University Islamabad (Islamabad Campus)",
    "address": "Park Road, Tarlai Kalan, Islamabad 45550, Pakistan",
    "verified_library_coords": (33.6501428, 73.1536965),
    "google_maps_link": "https://www.google.com/maps/search/?api=1&query=COMSATS+University+Islamabad+Park+Road",
}


# Verified CUI Islamabad campus locations (names verified; schematic (x, y) is only for graph layout).
CAMPUS_LOCATIONS = {
    "Gate 1 (Main Gate)": {
        "pos": (0.0, 4.0),
        "category": "Gate",
        "verification": "Verified CUI Islamabad Location",
        "description": "Primary campus entrance off Park Road.",
    },
    "Gate 2": {
        "pos": (1.5, 0.5),
        "category": "Gate",
        "verification": "Verified CUI Islamabad Location",
        "description": "Secondary entry/exit gate used for transport & student access.",
    },
    "Gate 3": {
        "pos": (7.5, 0.0),
        "category": "Gate",
        "verification": "Verified CUI Islamabad Location",
        "description": "Perimeter gate near parking & outer campus facilities.",
    },
    "Administration Block": {
        "pos": (2.0, 4.5),
        "category": "Administration",
        "verification": "Verified CUI Islamabad Location",
        "description": "Rector's Office, Registrar, and central university administration.",
    },
    "Student Service Center (SSC)": {
        "pos": (2.5, 2.5),
        "category": "Student Facility",
        "verification": "Verified CUI Islamabad Location",
        "description": "Student help desk, registrations, and cafeteria/hub area.",
    },
    "Academic Block 1": {
        "pos": (4.0, 5.5),
        "category": "Academic",
        "verification": "Verified CUI Islamabad Location",
        "description": "Lecture halls, classrooms, and academic department offices.",
    },
    "Academic Block 2": {
        "pos": (5.5, 4.2),
        "category": "Academic",
        "verification": "Verified CUI Islamabad Location",
        "description": "Multi-story classrooms and computing/engineering labs.",
    },
    "Academic Block 3": {
        "pos": (7.0, 5.5),
        "category": "Academic",
        "verification": "Verified CUI Islamabad Location",
        "description": "Additional lecture halls and departmental wings.",
    },
    "Faculty Block I": {
        "pos": (4.2, 7.0),
        "category": "Academic",
        "verification": "Verified CUI Islamabad Location",
        "description": "Faculty offices and departmental consultation rooms.",
    },
    "Faculty Block II": {
        "pos": (6.8, 7.0),
        "category": "Academic",
        "verification": "Verified CUI Islamabad Location",
        "description": "Faculty offices and research/advisory spaces.",
    },
    "Junaid Zaidi Library": {
        "pos": (5.0, 2.2),
        "category": "Library",
        "verification": "Verified CUI Islamabad Location",
        "description": "Central Junaid Zaidi Library (reading halls, digital library, study rooms).",
    },
    "Campus Mosque": {
        "pos": (3.8, 1.0),
        "category": "Student Facility",
        "verification": "Verified CUI Islamabad Location",
        "description": "Central campus mosque near interior walkways.",
    },
    "Student Parking Area": {
        "pos": (7.8, 1.8),
        "category": "Parking & Sports",
        "verification": "Verified CUI Islamabad Location",
        "description": "Designated campus parking zone.",
    },
    "Cricket & Football Grounds": {
        "pos": (9.2, 3.5),
        "category": "Parking & Sports",
        "verification": "Verified CUI Islamabad Location",
        "description": "Outdoor cricket and football grounds on campus.",
    },
}


# Undirected schematic connections (edges) with approximate schematic walking units.
# Every weight is intentionally >= Euclidean distance between endpoints so A* h(n) is admissible.
SCHEMATIC_EDGES = [
    ("Gate 1 (Main Gate)", "Administration Block", 2.2),
    ("Gate 1 (Main Gate)", "Student Service Center (SSC)", 3.0),
    ("Gate 1 (Main Gate)", "Gate 2", 4.0),
    ("Gate 2", "Student Service Center (SSC)", 2.4),
    ("Gate 2", "Campus Mosque", 2.5),
    ("Administration Block", "Academic Block 1", 2.4),
    ("Administration Block", "Faculty Block I", 3.5),
    ("Administration Block", "Student Service Center (SSC)", 2.2),
    ("Student Service Center (SSC)", "Campus Mosque", 2.1),
    ("Student Service Center (SSC)", "Junaid Zaidi Library", 2.7),
    ("Student Service Center (SSC)", "Academic Block 2", 3.6),
    ("Academic Block 1", "Faculty Block I", 1.7),
    ("Academic Block 1", "Academic Block 2", 2.1),
    ("Academic Block 1", "Junaid Zaidi Library", 4.2),
    ("Faculty Block I", "Faculty Block II", 2.8),
    ("Faculty Block II", "Academic Block 3", 1.7),
    ("Academic Block 2", "Academic Block 3", 2.1),
    ("Academic Block 2", "Junaid Zaidi Library", 2.2),
    ("Academic Block 2", "Cricket & Football Grounds", 4.0),
    ("Academic Block 3", "Cricket & Football Grounds", 3.2),
    ("Junaid Zaidi Library", "Campus Mosque", 1.9),
    ("Junaid Zaidi Library", "Student Parking Area", 3.0),
    ("Campus Mosque", "Gate 3", 4.0),
    ("Gate 3", "Student Parking Area", 2.0),
    ("Student Parking Area", "Cricket & Football Grounds", 2.4),
]


def get_campus_graph():
    """Build and return an undirected adjacency dictionary {node: [(neighbor, cost), ...]}."""
    graph = {name: [] for name in CAMPUS_LOCATIONS}
    for u, v, weight in SCHEMATIC_EDGES:
        graph[u].append((v, float(weight)))
        graph[v].append((u, float(weight)))
    return graph


def get_campus_positions():
    """Return {location_name: (x, y)} schematic positions for A* heuristic and graph plotting."""
    return {name: info["pos"] for name, info in CAMPUS_LOCATIONS.items()}


def get_edges_summary():
    """Return schematic edges as a list of dictionaries with verification metadata."""
    positions = get_campus_positions()
    rows = []
    for u, v, weight in SCHEMATIC_EDGES:
        p1, p2 = positions[u], positions[v]
        euclid = round(math.hypot(p1[0] - p2[0], p1[1] - p2[1]), 2)
        rows.append(
            {
                "From": u,
                "To": v,
                "Schematic Cost (units)": weight,
                "Straight-Line Distance": euclid,
                "Status": "Approximate Schematic Connection",
            }
        )
    return rows


def get_google_maps_embed_info(map_type="satellite"):
    """
    Return configuration for embedding COMSATS University Islamabad on Google Maps.

    Uses Google Maps Embed API if GOOGLE_MAPS_API_KEY is set in environment variables,
    otherwise uses the free, no-API-key standard Google Maps iframe embed.
    """
    api_key = os.environ.get("GOOGLE_MAPS_API_KEY", "").strip()
    query = quote_plus("COMSATS University Islamabad, Park Road, Tarlai Kalan, Islamabad")

    if api_key:
        g_maptype = "satellite" if map_type == "satellite" else "roadmap"
        url = (
            f"https://www.google.com/maps/embed/v1/place"
            f"?key={api_key}&q={query}&zoom=17&maptype={g_maptype}"
        )
        mode = "Google Maps Embed API (API Key from GOOGLE_MAPS_API_KEY)"
    else:
        t_param = "k" if map_type == "satellite" else "m"
        url = f"https://maps.google.com/maps?q={query}&t={t_param}&z=17&output=embed"
        mode = "Standard Public Google Maps Embed (Free, No API Key Required)"

    return {
        "embed_url": url,
        "mode": mode,
        "uses_api_key": bool(api_key),
        "external_link": CUI_CAMPUS_INFO["google_maps_link"],
    }
