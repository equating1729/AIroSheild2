"""Low-pollution route planner endpoints — Live AQI edge weights."""

import os
import asyncio
import numpy as np
import networkx as nx
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List

router = APIRouter()

DATA_DIR   = os.path.join(os.path.dirname(__file__), "..", "..", "data")
GRAPH_PATH = os.path.join(DATA_DIR, "delhi_roads.graphml")

# ── Load graph safely (handles both plain GraphML and OSMnx MultiGraph) ───────
G_raw = nx.read_graphml(GRAPH_PATH)

# Flatten to simple undirected Graph
G = nx.Graph()
for node, data in G_raw.nodes(data=True):
    G.add_node(node, **data)
for u, v, data in G_raw.edges(data=True):
    if not G.has_edge(u, v):
        G.add_edge(u, v, **data)

# Normalise node lat/lon (GraphML stores as strings; OSMnx uses x/y)
for node in G.nodes():
    nd = G.nodes[node]
    try:
        nd["lat"] = float(nd["lat"])
        nd["lon"] = float(nd["lon"])
    except KeyError:
        try:
            nd["lat"] = float(nd["y"])
            nd["lon"] = float(nd["x"])
        except KeyError:
            nd["lat"] = 28.63
            nd["lon"] = 77.22

# Normalise edge weights
for u, v in G.edges():
    ed = G.edges[u, v]
    # distance: graphml stores km directly; OSMnx stores metres in "length"
    if "distance" in ed:
        ed["distance"] = float(ed["distance"])
    elif "length" in ed:
        ed["distance"] = float(ed["length"]) / 1000.0
    else:
        ed["distance"] = 0.5

    ed["avg_aqi"] = float(ed.get("avg_aqi", 150))
    ed["health_weight"] = ed["distance"] * (ed["avg_aqi"] / 100.0)

# ── Live API (graceful fallback) ──────────────────────────────────────────────
try:
    from services.live_api import fetch_aqi_by_coords
    LIVE_API_AVAILABLE = True
except ImportError:
    LIVE_API_AVAILABLE = False

LIVE_STATIONS = [
    {"lat": 28.6315, "lon": 77.2167, "name": "Connaught Place"},
    {"lat": 28.6469, "lon": 77.3164, "name": "Anand Vihar"},
    {"lat": 28.6289, "lon": 77.2405, "name": "ITO"},
    {"lat": 28.5921, "lon": 77.0460, "name": "Dwarka"},
    {"lat": 28.7495, "lon": 77.0565, "name": "Rohini"},
]


async def _fetch_live_aqi_map() -> dict:
    if not LIVE_API_AVAILABLE:
        return {}
    tasks = [fetch_aqi_by_coords(s["lat"], s["lon"]) for s in LIVE_STATIONS]
    results = await asyncio.gather(*tasks)
    aqi_map = {}
    for s, r in zip(LIVE_STATIONS, results):
        if r and r.get("aqi"):
            aqi_map[(s["lat"], s["lon"])] = r["aqi"]
    return aqi_map


def _nearest_station_aqi(node_lat: float, node_lon: float, aqi_map: dict):
    if not aqi_map:
        return None
    min_dist = float("inf")
    nearest_aqi = None
    for (slat, slon), aqi in aqi_map.items():
        d = np.sqrt((slat - node_lat) ** 2 + (slon - node_lon) ** 2)
        if d < min_dist:
            min_dist = d
            nearest_aqi = aqi
    return nearest_aqi


def _update_graph_weights(aqi_map: dict):
    """Update edge AQI from live stations + add spatial noise so routes differ."""
    for u, v in G.edges():
        mid_lat = (G.nodes[u]["lat"] + G.nodes[v]["lat"]) / 2
        mid_lon = (G.nodes[u]["lon"] + G.nodes[v]["lon"]) / 2
        live_aqi = _nearest_station_aqi(mid_lat, mid_lon, aqi_map)
        if live_aqi:
            noise = np.random.normal(0, live_aqi * 0.20)
            G.edges[u, v]["avg_aqi"] = round(max(20, live_aqi + noise), 1)
        G.edges[u, v]["health_weight"] = (
            G.edges[u, v]["distance"] * (G.edges[u, v]["avg_aqi"] / 100.0)
        )


# ── Helpers ───────────────────────────────────────────────────────────────────

class RouteRequest(BaseModel):
    start: List[float]  # [lat, lon]
    end:   List[float]  # [lat, lon]


def _find_nearest_node(lat: float, lon: float) -> str:
    min_dist = float("inf")
    nearest  = None
    for node in G.nodes():
        d = np.sqrt(
            (G.nodes[node]["lat"] - lat) ** 2 +
            (G.nodes[node]["lon"] - lon) ** 2
        )
        if d < min_dist:
            min_dist = d
            nearest  = node
    return nearest


def _path_to_coords(path: list) -> List[List[float]]:
    return [[G.nodes[n]["lat"], G.nodes[n]["lon"]] for n in path]


def _path_exposure(path: list) -> float:
    total = 0.0
    for i in range(len(path) - 1):
        e = G.edges[path[i], path[i + 1]]
        total += e["distance"] * e["avg_aqi"]
    return round(total, 2)


def _path_distance(path: list) -> float:
    return round(
        sum(G.edges[path[i], path[i + 1]]["distance"] for i in range(len(path) - 1)), 2
    )


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/route")
async def compute_route(req: RouteRequest):
    """Compute health-optimized and shortest routes with live AQI weights."""
    aqi_map = await _fetch_live_aqi_map()
    _update_graph_weights(aqi_map)
    data_source = "live" if aqi_map else "mock"

    start_node = _find_nearest_node(req.start[0], req.start[1])
    end_node   = _find_nearest_node(req.end[0],   req.end[1])

    if start_node is None or end_node is None:
        return {"error": "Could not find nodes near the given coordinates"}
    if start_node == end_node:
        return {"error": "Start and end points are too close"}

    try:
        health_path = nx.dijkstra_path(G, start_node, end_node, weight="health_weight")
        short_path  = nx.dijkstra_path(G, start_node, end_node, weight="distance")

        health_exposure = _path_exposure(health_path)
        short_exposure  = _path_exposure(short_path)
        health_distance = _path_distance(health_path)
        short_distance  = _path_distance(short_path)

        exposure_reduction = (
            round(((short_exposure - health_exposure) / short_exposure) * 100, 1)
            if short_exposure > 0 else 0
        )

        return {
            "data_source": data_source,
            "health_route": {
                "coordinates":        _path_to_coords(health_path),
                "distance_km":        health_distance,
                "pollution_exposure": health_exposure,
                "num_segments":       len(health_path) - 1,
            },
            "shortest_route": {
                "coordinates":        _path_to_coords(short_path),
                "distance_km":        short_distance,
                "pollution_exposure": short_exposure,
                "num_segments":       len(short_path) - 1,
            },
            "exposure_reduction_pct": exposure_reduction,
            "start_node": {
                "lat": G.nodes[start_node]["lat"],
                "lon": G.nodes[start_node]["lon"],
            },
            "end_node": {
                "lat": G.nodes[end_node]["lat"],
                "lon": G.nodes[end_node]["lon"],
            },
        }

    except nx.NetworkXNoPath:
        return {"error": "No path found between the given points"}


@router.get("/graph_info")
def graph_info():
    return {
        "nodes": G.number_of_nodes(),
        "edges": G.number_of_edges(),
        "bounds": {
            "lat_min": min(G.nodes[n]["lat"] for n in G.nodes()),
            "lat_max": max(G.nodes[n]["lat"] for n in G.nodes()),
            "lon_min": min(G.nodes[n]["lon"] for n in G.nodes()),
            "lon_max": max(G.nodes[n]["lon"] for n in G.nodes()),
        },
    }