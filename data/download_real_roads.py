import osmnx as ox
import os

DATA_DIR = os.path.join(os.path.dirname(__file__))

print("Downloading Delhi road network...")
G = ox.graph_from_place("Delhi, India", network_type="drive")

# Add AQI attribute to edges (will be updated by live API)
for u, v, data in G.edges(data=True):
    data["avg_aqi"] = 150.0  # default, live API override karega

# Save as graphml
ox.save_graphml(G, os.path.join(DATA_DIR, "delhi_roads.graphml"))
print(f"Done! Nodes: {G.number_of_nodes()}, Edges: {G.number_of_edges()}")