import { useEffect, useState } from "react";
import { Line, Bar, Doughnut } from "react-chartjs-2";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
  Filler,
} from "chart.js";
import {
  fetchAQISeries,
  fetchModelAnalysis,
  fetchAQIDistribution,
  fetchIdentifySource,
  fetchStationStats,
} from "../api";

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, BarElement, ArcElement, Title, Tooltip, Legend, Filler);

const RISK_COLORS = { Good: "#00e400", Moderate: "#ffff00", Unhealthy: "#ff7e00", "Very Unhealthy": "#ff0000", Hazardous: "#7e0023" };
const SOURCE_COLORS = { traffic: "#f59e0b", dust: "#a78bfa", burning: "#ef4444" };

export default function PredictionPage() {
  const [stations, setStations] = useState([]);
  const [selectedStation, setSelectedStation] = useState("");
  const [stationCoords, setStationCoords] = useState({ lat: 28.6315, lon: 77.2167 });
  const [predictions, setPredictions] = useState([]);
  const [modelInfo, setModelInfo] = useState(null);
  const [distribution, setDistribution] = useState(null);
  const [sourceData, setSourceData] = useState(null);

  useEffect(() => {
    fetchStationStats().then((d) => {
      setStations(d.stations || []);
      if (d.stations?.length) {
        setSelectedStation(d.stations[0].station);
        setStationCoords({ lat: d.stations[0].lat, lon: d.stations[0].lon });
      }
    });
    fetchModelAnalysis().then(setModelInfo);
  }, []);

  useEffect(() => {
    if (stationCoords.lat) {
      fetchAQISeries(stationCoords.lat, stationCoords.lon).then((d) => setPredictions(d.predictions || []));
      fetchAQIDistribution(selectedStation).then(setDistribution);
      fetchIdentifySource(stationCoords.lat, stationCoords.lon).then(setSourceData);
    }
  }, [stationCoords, selectedStation]);

  const handleStationChange = (stn) => {
    setSelectedStation(stn);
    const found = stations.find((s) => s.station === stn);
    if (found) setStationCoords({ lat: found.lat, lon: found.lon });
  };

  // 24h forecast chart
  const forecastData = {
    labels: predictions.map((p) => p.time),
    datasets: [{
      label: "Predicted AQI",
      data: predictions.map((p) => p.predicted_aqi),
      borderColor: "#6366f1",
      backgroundColor: "rgba(99, 102, 241, 0.1)",
      fill: true, tension: 0.4,
      pointBackgroundColor: predictions.map((p) => RISK_COLORS[p.risk] || "#888"),
      pointRadius: 4,
    }, {
      label: "Unhealthy Threshold",
      data: Array(predictions.length).fill(200),
      borderColor: "#ff000044", borderDash: [5, 5], pointRadius: 0, fill: false,
    }],
  };

  const forecastOptions = {
    responsive: true, maintainAspectRatio: false,
    plugins: { legend: { labels: { color: "#e2e8f0" } } },
    scales: {
      y: { min: 0, max: 500, title: { display: true, text: "AQI", color: "#94a3b8" }, ticks: { color: "#94a3b8" }, grid: { color: "#334155" } },
      x: { title: { display: true, text: "Time", color: "#94a3b8" }, ticks: { color: "#94a3b8", maxRotation: 45 }, grid: { color: "#334155" } },
    },
  };

  // Feature importance chart
  const featureData = modelInfo ? {
    labels: modelInfo.feature_importance.slice(0, 10).map((f) => f.feature.replace(/_/g, " ")),
    datasets: [{
      label: "Importance",
      data: modelInfo.feature_importance.slice(0, 10).map((f) => f.importance),
      backgroundColor: "#6366f1",
      borderRadius: 4,
    }],
  } : null;

  const featureOptions = {
    indexAxis: "y", responsive: true, maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: {
      x: { ticks: { color: "#94a3b8" }, grid: { color: "#334155" } },
      y: { ticks: { color: "#e2e8f0", font: { size: 11 } }, grid: { display: false } },
    },
  };

  // AQI distribution doughnut
  const distData = distribution ? {
    labels: Object.keys(distribution.distribution),
    datasets: [{
      data: Object.values(distribution.distribution),
      backgroundColor: Object.keys(distribution.distribution).map((k) => RISK_COLORS[k] || "#888"),
      borderColor: "#1e293b", borderWidth: 2,
    }],
  } : null;

  // Hourly pattern chart
  const hourlyData = distribution?.hourly_pattern ? {
    labels: distribution.hourly_pattern.map((h) => `${h.hour}:00`),
    datasets: [{
      label: "Avg AQI by Hour",
      data: distribution.hourly_pattern.map((h) => h.avg_aqi),
      borderColor: "#f59e0b",
      backgroundColor: "rgba(245, 158, 11, 0.1)",
      fill: true, tension: 0.4, pointRadius: 3,
    }],
  } : null;

  // Source doughnut
  const srcData = sourceData ? {
    labels: Object.keys(sourceData.sources).map((k) => k.charAt(0).toUpperCase() + k.slice(1)),
    datasets: [{
      data: Object.values(sourceData.sources).map((v) => (v * 100).toFixed(1)),
      backgroundColor: Object.keys(sourceData.sources).map((k) => SOURCE_COLORS[k] || "#888"),
      borderColor: "#1e293b", borderWidth: 2,
    }],
  } : null;

  return (
    <div className="page prediction-page">
      <div className="page-header">
        <h2>📈 AQI Prediction Analysis</h2>
        <p>ML-powered forecasts, model insights, and pollution pattern analysis</p>
      </div>

      {/* Station selector */}
      <div className="dashboard-controls">
        <div className="form-group inline">
          <label>Station:</label>
          <select value={selectedStation} onChange={(e) => handleStationChange(e.target.value)}>
            {stations.map((s) => <option key={s.station} value={s.station}>{s.station}</option>)}
          </select>
        </div>
      </div>

      {/* Model info cards */}
      {modelInfo && (
        <div className="model-info-grid">
          <div className="card stat-card mini">
            <div className="stat-label">Model</div>
            <div className="stat-value">{modelInfo.model_type}</div>
          </div>
          <div className="card stat-card mini">
            <div className="stat-label">Trees</div>
            <div className="stat-value">{modelInfo.n_estimators}</div>
          </div>
          <div className="card stat-card mini">
            <div className="stat-label">Target</div>
            <div className="stat-value">{modelInfo.target}</div>
          </div>
          <div className="card stat-card mini">
            <div className="stat-label">Training Rows</div>
            <div className="stat-value">{modelInfo.training_data.total_rows.toLocaleString()}</div>
          </div>
          <div className="card stat-card mini">
            <div className="stat-label">Source Model</div>
            <div className="stat-value">{modelInfo.source_model.model_type}</div>
          </div>
          <div className="card stat-card mini">
            <div className="stat-label">Source Samples</div>
            <div className="stat-value">{modelInfo.source_model.training_samples.toLocaleString()}</div>
          </div>
        </div>
      )}

      <div className="prediction-charts-grid">
        {/* 24h forecast */}
        <div className="card chart-card wide">
          <h3>🔮 24-Hour AQI Forecast — {selectedStation}</h3>
          <div style={{ height: "300px" }}>
            {predictions.length > 0 ? <Line data={forecastData} options={forecastOptions} /> : <p className="muted">Loading...</p>}
          </div>
        </div>

        {/* Feature importance */}
        <div className="card chart-card">
          <h3>🧠 Feature Importance (XGBoost)</h3>
          <div style={{ height: "300px" }}>
            {featureData ? <Bar data={featureData} options={featureOptions} /> : <p className="muted">Loading...</p>}
          </div>
        </div>

        {/* AQI distribution */}
        <div className="card chart-card">
          <h3>📊 AQI Category Distribution</h3>
          <div style={{ height: "260px" }}>
            {distData ? <Doughnut data={distData} options={{ responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom", labels: { color: "#e2e8f0", padding: 10 } } } }} /> : <p className="muted">Loading...</p>}
          </div>
        </div>

        {/* Hourly pattern */}
        <div className="card chart-card">
          <h3>🕐 Hourly AQI Pattern</h3>
          <div style={{ height: "260px" }}>
            {hourlyData ? <Line data={hourlyData} options={{ responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { ticks: { color: "#94a3b8" }, grid: { color: "#334155" } }, x: { ticks: { color: "#94a3b8", maxTicksLimit: 12 }, grid: { color: "#334155" } } } }} /> : <p className="muted">Loading...</p>}
          </div>
        </div>

        {/* Source identification */}
        <div className="card chart-card">
          <h3>🔍 Pollution Source Identification</h3>
          <div style={{ height: "220px" }}>
            {srcData ? <Doughnut data={srcData} options={{ responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom", labels: { color: "#e2e8f0" } } } }} /> : <p className="muted">Loading...</p>}
          </div>
          {sourceData && (
            <div className="source-badge">
              Primary: <strong>{sourceData.primary_source}</strong> ({(sourceData.confidence * 100).toFixed(0)}% confidence)
            </div>
          )}
        </div>

        {/* Daily pattern */}
        {distribution?.daily_pattern && (
          <div className="card chart-card">
            <h3>📅 Day-of-Week AQI Pattern</h3>
            <div style={{ height: "260px" }}>
              <Bar
                data={{
                  labels: distribution.daily_pattern.map((d) => d.day.slice(0, 3)),
                  datasets: [{
                    label: "Avg AQI",
                    data: distribution.daily_pattern.map((d) => d.avg_aqi),
                    backgroundColor: "#6366f1", borderRadius: 6,
                  }],
                }}
                options={{ responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { ticks: { color: "#94a3b8" }, grid: { color: "#334155" } }, x: { ticks: { color: "#94a3b8" }, grid: { display: false } } } }}
              />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
