"""
Generate mock datasets for Delhi Air Health Companion.
- aqi_data.csv: Hourly AQI readings with weather for ~90 days
- source_data.csv: Pollution source classification samples
- delhi_roads.graphml: Small synthetic road network for central Delhi
"""

import os
import numpy as np
import pandas as pd
import networkx as nx
from datetime import datetime, timedelta

np.random.seed(42)
DATA_DIR = os.path.dirname(os.path.abspath(__file__))

# --- Delhi bounding box (central region) ---
LAT_MIN, LAT_MAX = 28.58, 28.70
LON_MIN, LON_MAX = 77.15, 77.30


def generate_aqi_data(n_hours=2160):
    """Generate ~90 days of hourly AQI data across mock ward-level points."""
    # 5 mock monitoring stations
    stations = [
        {"name": "Connaught Place", "lat": 28.6315, "lon": 77.2167},
        {"name": "Anand Vihar", "lat": 28.6469, "lon": 77.3164},
        {"name": "ITO", "lat": 28.6289, "lon": 77.2405},
        {"name": "Dwarka", "lat": 28.5921, "lon": 77.0460},
        {"name": "Rohini", "lat": 28.7495, "lon": 77.0565},
    ]

    rows = []
    base_time = datetime(2025, 10, 1)

    for station in stations:
        # Base AQI varies by station (Delhi range: 100-400)
        base_aqi = np.random.uniform(120, 280)
        aqi = base_aqi

        for h in range(n_hours):
            ts = base_time + timedelta(hours=h)
            hour = ts.hour

            # Diurnal pattern: worse in morning (6-10) and evening (18-22)
            diurnal = 30 * np.sin(2 * np.pi * (hour - 8) / 24) + 20 * np.sin(
                2 * np.pi * (hour - 20) / 24
            )

            # Weekly pattern: slightly worse on weekdays
            weekly = 10 if ts.weekday() < 5 else -10

            # Seasonal drift (Oct-Dec gets worse in Delhi)
            day_of_year = (ts - base_time).days
            seasonal = 0.3 * day_of_year

            # Random walk component
            aqi += np.random.normal(0, 8)

            current_aqi = max(
                20, min(500, base_aqi + diurnal + weekly + seasonal + np.random.normal(0, 15))
            )

            temp = 25 + 10 * np.sin(2 * np.pi * (hour - 14) / 24) + np.random.normal(0, 2)
            humidity = 60 + 20 * np.sin(2 * np.pi * (hour - 4) / 24) + np.random.normal(0, 5)
            wind_speed = max(0, 3 + 2 * np.sin(2 * np.pi * hour / 24) + np.random.normal(0, 1))

            rows.append(
                {
                    "timestamp": ts.isoformat(),
                    "station": station["name"],
                    "lat": station["lat"],
                    "lon": station["lon"],
                    "aqi": round(current_aqi, 1),
                    "temperature": round(temp, 1),
                    "humidity": round(humidity, 1),
                    "wind_speed": round(wind_speed, 1),
                }
            )

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "aqi_data.csv"), index=False)
    print(f"Generated aqi_data.csv: {len(df)} rows")
    return df


def generate_source_data(n_samples=1200):
    """Generate pollution source classification dataset."""
    sources = ["traffic", "dust", "burning"]
    rows = []

    for _ in range(n_samples):
        source = np.random.choice(sources, p=[0.5, 0.3, 0.2])
        hour = np.random.randint(0, 24)

        if source == "traffic":
            aqi_delta = np.random.normal(60, 20)
            traffic_index = np.random.uniform(0.6, 1.0)
            wind_dir = np.random.uniform(0, 360)
        elif source == "dust":
            aqi_delta = np.random.normal(40, 15)
            traffic_index = np.random.uniform(0.1, 0.5)
            wind_dir = np.random.uniform(180, 300)  # westerly winds carry dust
        else:  # burning
            aqi_delta = np.random.normal(80, 25)
            traffic_index = np.random.uniform(0.1, 0.4)
            wind_dir = np.random.uniform(270, 360)  # NW winds (crop burning from Punjab)
            hour = np.random.choice([6, 7, 8, 18, 19, 20, 21])  # morning/evening

        rows.append(
            {
                "aqi_delta": round(max(5, aqi_delta), 1),
                "hour": hour,
                "traffic_index": round(traffic_index, 3),
                "wind_direction": round(wind_dir % 360, 1),
                "source": source,
            }
        )

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "source_data.csv"), index=False)
    print(f"Generated source_data.csv: {len(df)} rows")
    return df


def generate_road_graph(n_nodes=150):
    """Generate a synthetic road network resembling central Delhi."""
    G = nx.Graph()

    # Create a grid-like network with some randomness
    grid_size = int(np.sqrt(n_nodes))
    node_id = 0

    lat_step = (LAT_MAX - LAT_MIN) / grid_size
    lon_step = (LON_MAX - LON_MIN) / grid_size

    node_positions = {}

    for i in range(grid_size):
        for j in range(grid_size):
            lat = LAT_MIN + i * lat_step + np.random.normal(0, lat_step * 0.15)
            lon = LON_MIN + j * lon_step + np.random.normal(0, lon_step * 0.15)
            lat = np.clip(lat, LAT_MIN, LAT_MAX)
            lon = np.clip(lon, LON_MIN, LON_MAX)

            G.add_node(node_id, lat=round(lat, 6), lon=round(lon, 6))
            node_positions[node_id] = (lat, lon)
            node_id += 1

    # Connect grid neighbors
    for i in range(grid_size):
        for j in range(grid_size):
            nid = i * grid_size + j
            # Right neighbor
            if j < grid_size - 1:
                rid = nid + 1
                dist = _haversine(node_positions[nid], node_positions[rid])
                aqi = np.random.uniform(100, 350)
                G.add_edge(nid, rid, distance=round(dist, 1), avg_aqi=round(aqi, 1))
            # Bottom neighbor
            if i < grid_size - 1:
                bid = nid + grid_size
                dist = _haversine(node_positions[nid], node_positions[bid])
                aqi = np.random.uniform(100, 350)
                G.add_edge(nid, bid, distance=round(dist, 1), avg_aqi=round(aqi, 1))

    # Add some diagonal shortcuts
    for _ in range(n_nodes // 5):
        a, b = np.random.choice(list(G.nodes()), 2, replace=False)
        if not G.has_edge(a, b):
            dist = _haversine(node_positions[a], node_positions[b])
            if dist < 3.0:  # Only connect nearby nodes (< 3km)
                aqi = np.random.uniform(100, 350)
                G.add_edge(a, b, distance=round(dist, 1), avg_aqi=round(aqi, 1))

    path = os.path.join(DATA_DIR, "delhi_roads.graphml")
    nx.write_graphml(G, path)
    print(f"Generated delhi_roads.graphml: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    return G


def _haversine(p1, p2):
    """Haversine distance in km."""
    lat1, lon1 = np.radians(p1)
    lat2, lon2 = np.radians(p2)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


if __name__ == "__main__":
    generate_aqi_data()
    generate_source_data()
    generate_road_graph()
    print("\nAll mock data generated successfully!")
