import { useState } from "react";
import { fetchRoute } from "../api";

export default function RoutePanel({ routeData, setRouteData, clickMode, setClickMode, routePoints, setRoutePoints }) {
  const [loading, setLoading] = useState(false);

  const handleCompute = async () => {
    if (routePoints.start && routePoints.end) {
      setLoading(true);
      try {
        const data = await fetchRoute(
          [routePoints.start.lat, routePoints.start.lng],
          [routePoints.end.lat, routePoints.end.lng]
        );
        setRouteData(data);
      } catch (err) {
        console.error("Route error:", err);
      }
      setLoading(false);
    }
  };

  return (
    <div className="card">
      <h3>🗺️ Low-Pollution Route</h3>

      <div style={{ display: "flex", gap: "8px", marginBottom: "12px" }}>
        <button
          className={`btn ${clickMode === "start" ? "btn-active" : ""}`}
          onClick={() => setClickMode("start")}
        >
          📍 Set Start
        </button>
        <button
          className={`btn ${clickMode === "end" ? "btn-active" : ""}`}
          onClick={() => setClickMode("end")}
        >
          🏁 Set End
        </button>
        <button
          className="btn btn-primary"
          onClick={handleCompute}
          disabled={!routePoints.start || !routePoints.end || loading}
        >
          {loading ? "Computing..." : "Find Route"}
        </button>
      </div>

      {routePoints.start && (
        <p style={{ fontSize: "0.85rem", color: "#94a3b8" }}>
          Start: {routePoints.start.lat.toFixed(4)}, {routePoints.start.lng.toFixed(4)}
        </p>
      )}
      {routePoints.end && (
        <p style={{ fontSize: "0.85rem", color: "#94a3b8" }}>
          End: {routePoints.end.lat.toFixed(4)}, {routePoints.end.lng.toFixed(4)}
        </p>
      )}

      {routeData && !routeData.error && (
        <div className="route-results">
          <div className="route-comparison">
            <div className="route-card health">
              <h4>🌿 Health Route</h4>
              <p>Distance: <strong>{routeData.health_route.distance_km} km</strong></p>
              <p>Exposure: <strong>{routeData.health_route.pollution_exposure.toFixed(0)}</strong></p>
              <p>Segments: {routeData.health_route.num_segments}</p>
            </div>
            <div className="route-card shortest">
              <h4>⚡ Shortest Route</h4>
              <p>Distance: <strong>{routeData.shortest_route.distance_km} km</strong></p>
              <p>Exposure: <strong>{routeData.shortest_route.pollution_exposure.toFixed(0)}</strong></p>
              <p>Segments: {routeData.shortest_route.num_segments}</p>
            </div>
          </div>
          <div className="exposure-badge">
            🫁 Pollution exposure reduced by{" "}
            <strong>{routeData.exposure_reduction_pct}%</strong>
          </div>
        </div>
      )}

      {routeData?.error && (
        <p style={{ color: "#ef4444" }}>{routeData.error}</p>
      )}
    </div>
  );
}
