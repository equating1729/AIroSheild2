const API_BASE = "http://localhost:8000";

export async function fetchCurrentAQI() {
  const res = await fetch(`${API_BASE}/current_aqi`);
  return res.json();
}

export async function fetchPredictAQI(lat, lon, hours = 6) {
  const res = await fetch(
    `${API_BASE}/predict_aqi?lat=${lat}&lon=${lon}&hours=${hours}`
  );
  return res.json();
}

export async function fetchAQISeries(lat, lon) {
  const res = await fetch(
    `${API_BASE}/predict_aqi_series?lat=${lat}&lon=${lon}`
  );
  return res.json();
}

export async function fetchRoute(start, end) {
  const res = await fetch(`${API_BASE}/route`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ start, end }),
  });
  return res.json();
}

export async function fetchIdentifySource(lat, lon) {
  const res = await fetch(
    `${API_BASE}/identify_source?lat=${lat}&lon=${lon}`
  );
  return res.json();
}

export async function fetchGraphInfo() {
  const res = await fetch(`${API_BASE}/graph_info`);
  return res.json();
}

export async function login(username, password) {
  const res = await fetch(`${API_BASE}/api/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) throw new Error("Invalid credentials");
  return res.json();
}

export async function fetchLocationSearch(q) {
  const res = await fetch(`${API_BASE}/api/location_search?q=${encodeURIComponent(q)}`);
  return res.json();
}

export async function fetchHistoricAQI(station = "", days = 90) {
  const params = new URLSearchParams();
  if (station) params.set("station", station);
  params.set("days", days);
  const res = await fetch(`${API_BASE}/api/historic_aqi?${params}`);
  return res.json();
}

export async function fetchStationStats() {
  const res = await fetch(`${API_BASE}/api/station_stats`);
  return res.json();
}

export async function fetchModelAnalysis() {
  const res = await fetch(`${API_BASE}/api/model_analysis`);
  return res.json();
}

export async function fetchAQIDistribution(station = "") {
  const params = station ? `?station=${encodeURIComponent(station)}` : "";
  const res = await fetch(`${API_BASE}/api/aqi_distribution${params}`);
  return res.json();
}
