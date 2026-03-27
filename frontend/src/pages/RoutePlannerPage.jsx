import { useState, useEffect } from "react";
import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Polyline,
  Marker,
  Popup,
} from "react-leaflet";
import { fetchLocationSearch, fetchRoute, fetchCurrentAQI } from "../api";
import "leaflet/dist/leaflet.css";

const DELHI_CENTER = [28.6448, 77.2167];

function getAQIColor(aqi) {
  if (aqi <= 50) return "#00e400";
  if (aqi <= 100) return "#ffff00";
  if (aqi <= 200) return "#ff7e00";
  if (aqi <= 300) return "#ff0000";
  return "#7e0023";
}

export default function RoutePlannerPage() {
  const [startQuery, setStartQuery] = useState("");
  const [endQuery, setEndQuery] = useState("");
  const [startSuggestions, setStartSuggestions] = useState([]);
  const [endSuggestions, setEndSuggestions] = useState([]);
  const [startCoords, setStartCoords] = useState(null);
  const [endCoords, setEndCoords] = useState(null);
  const [routeData, setRouteData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [stations, setStations] = useState([]);
  const [showStartDropdown, setShowStartDropdown] = useState(false);
  const [showEndDropdown, setShowEndDropdown] = useState(false);

  useEffect(() => {
    fetchCurrentAQI().then((d) => setStations(d.stations || []));
  }, []);

  const searchLocation = async (q, setSuggestions) => {
    if (q.length < 2) { setSuggestions([]); return; }
    const data = await fetchLocationSearch(q);
    setSuggestions(data.results || []);
  };

  const handleStartInput = (val) => {
    setStartQuery(val);
    setStartCoords(null);
    searchLocation(val, setStartSuggestions);
    setShowStartDropdown(true);
  };

  const handleEndInput = (val) => {
    setEndQuery(val);
    setEndCoords(null);
    searchLocation(val, setEndSuggestions);
    setShowEndDropdown(true);
  };

  const selectStart = (loc) => {
    setStartQuery(loc.name);
    setStartCoords({ lat: loc.lat, lon: loc.lon });
    setStartSuggestions([]);
    setShowStartDropdown(false);
  };

  const selectEnd = (loc) => {
    setEndQuery(loc.name);
    setEndCoords({ lat: loc.lat, lon: loc.lon });
    setEndSuggestions([]);
    setShowEndDropdown(false);
  };

  const handleFindRoute = async () => {
    if (!startCoords || !endCoords) {
      setError("Please select both start and end locations from the suggestions.");
      return;
    }
    setError("");
    setLoading(true);
    try {
      const data = await fetchRoute(
        [startCoords.lat, startCoords.lon],
        [endCoords.lat, endCoords.lon]
      );
      if (data.error) setError(data.error);
      else setRouteData(data);
    } catch {
      setError("Failed to compute route");
    }
    setLoading(false);
  };

  const handleSwap = () => {
    setStartQuery(endQuery);
    setEndQuery(startQuery);
    setStartCoords(endCoords);
    setEndCoords(startCoords);
    setRouteData(null);
  };

  return (
    <div className="page route-planner-page">
      <div className="page-header">
        <h2>🗺️ Low-Pollution Route Planner</h2>
        <p>Find the healthiest route between two Delhi locations</p>
      </div>

      <div className="route-planner-layout">
        {/* Left panel: inputs */}
        <div className="route-input-panel">
          <div className="card">
            <h3>Plan Your Route</h3>

            <div className="form-group">
              <label>📍 Start Location</label>
              <div className="autocomplete-wrapper">
                <input
                  type="text"
                  value={startQuery}
                  onChange={(e) => handleStartInput(e.target.value)}
                  onFocus={() => { if (startQuery.length >= 2) setShowStartDropdown(true); }}
                  onBlur={() => setTimeout(() => setShowStartDropdown(false), 200)}
                  placeholder="e.g. Connaught Place, India Gate..."
                />
                {showStartDropdown && startSuggestions.length > 0 && (
                  <ul className="suggestions-dropdown">
                    {startSuggestions.map((loc, i) => (
                      <li key={i} onMouseDown={() => selectStart(loc)}>
                        {loc.name}
                        <span className="suggestion-coords">
                          {loc.lat.toFixed(3)}, {loc.lon.toFixed(3)}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
              {startCoords && (
                <span className="coord-badge">
                  ✓ {startCoords.lat.toFixed(4)}, {startCoords.lon.toFixed(4)}
                </span>
              )}
            </div>

            <button className="btn btn-sm swap-btn" onClick={handleSwap}>⇅ Swap</button>

            <div className="form-group">
              <label>🏁 End Location</label>
              <div className="autocomplete-wrapper">
                <input
                  type="text"
                  value={endQuery}
                  onChange={(e) => handleEndInput(e.target.value)}
                  onFocus={() => { if (endQuery.length >= 2) setShowEndDropdown(true); }}
                  onBlur={() => setTimeout(() => setShowEndDropdown(false), 200)}
                  placeholder="e.g. Hauz Khas, AIIMS..."
                />
                {showEndDropdown && endSuggestions.length > 0 && (
                  <ul className="suggestions-dropdown">
                    {endSuggestions.map((loc, i) => (
                      <li key={i} onMouseDown={() => selectEnd(loc)}>
                        {loc.name}
                        <span className="suggestion-coords">
                          {loc.lat.toFixed(3)}, {loc.lon.toFixed(3)}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
              {endCoords && (
                <span className="coord-badge">
                  ✓ {endCoords.lat.toFixed(4)}, {endCoords.lon.toFixed(4)}
                </span>
              )}
            </div>

            <button
              className="btn btn-primary find-route-btn"
              onClick={handleFindRoute}
              disabled={loading || !startCoords || !endCoords}
            >
              {loading ? "Computing..." : "🔍 Find Healthiest Route"}
            </button>

            {error && <p className="error-text">{error}</p>}
          </div>

          {/* Route results */}
          {routeData && !routeData.error && (
            <div className="card">
              <h3>Route Comparison</h3>
              <div className="route-comparison">
                <div className="route-card health">
                  <h4>🌿 Health Route</h4>
                  <p>Distance: <strong>{routeData.health_route.distance_km} km</strong></p>
                  <p>Exposure Score: <strong>{routeData.health_route.pollution_exposure.toFixed(0)}</strong></p>
                  <p>Segments: {routeData.health_route.num_segments}</p>
                </div>
                <div className="route-card shortest">
                  <h4>⚡ Shortest Route</h4>
                  <p>Distance: <strong>{routeData.shortest_route.distance_km} km</strong></p>
                  <p>Exposure Score: <strong>{routeData.shortest_route.pollution_exposure.toFixed(0)}</strong></p>
                  <p>Segments: {routeData.shortest_route.num_segments}</p>
                </div>
              </div>
              <div className="exposure-badge">
                🫁 Pollution exposure reduced by <strong>{routeData.exposure_reduction_pct}%</strong> using the health route
              </div>
              <div className="route-legend">
                <span><span className="legend-line green"></span> Health Route</span>
                <span><span className="legend-line red"></span> Shortest Route</span>
              </div>
            </div>
          )}
        </div>

        {/* Right: Map */}
        <div className="route-map-container">
          <MapContainer center={DELHI_CENTER} zoom={11} style={{ height: "100%", width: "100%", borderRadius: "12px" }}>
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />

            {/* AQI stations */}
            {stations.map((s, i) => (
              <CircleMarker
                key={i}
                center={[s.lat, s.lon]}
                radius={14}
                fillColor={getAQIColor(s.aqi)}
                fillOpacity={0.6}
                stroke={true}
                color="#333"
                weight={1}
              >
                <Popup>
                  <strong>{s.station}</strong><br />
                  AQI: {s.aqi} ({s.risk})
                </Popup>
              </CircleMarker>
            ))}

            {/* Health Route */}
            {routeData?.health_route && (
              <Polyline positions={routeData.health_route.coordinates} color="#22c55e" weight={5} opacity={0.85} />
            )}

            {/* Shortest Route */}
            {routeData?.shortest_route && (
              <Polyline positions={routeData.shortest_route.coordinates} color="#ef4444" weight={3} opacity={0.6} dashArray="10,10" />
            )}
          </MapContainer>
        </div>
      </div>
    </div>
  );
}
