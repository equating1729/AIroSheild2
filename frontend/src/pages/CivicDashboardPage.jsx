import { useEffect, useState } from "react";
import { Line, Bar } from "react-chartjs-2";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  Filler,
} from "chart.js";
import { fetchHistoricAQI, fetchStationStats, fetchCurrentAQI } from "../api";

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, BarElement, Title, Tooltip, Legend, Filler);

const STATION_COLORS = {
  "Connaught Place": "#6366f1",
  "Anand Vihar": "#ef4444",
  "ITO": "#f59e0b",
  "Dwarka": "#22c55e",
  "Rohini": "#a78bfa",
};

function getRiskBadge(aqi) {
  if (aqi <= 50) return { label: "Good", color: "#00e400" };
  if (aqi <= 100) return { label: "Moderate", color: "#ffff00" };
  if (aqi <= 200) return { label: "Unhealthy", color: "#ff7e00" };
  if (aqi <= 300) return { label: "Very Unhealthy", color: "#ff0000" };
  return { label: "Hazardous", color: "#7e0023" };
}

export default function CivicDashboardPage() {
  const [historicData, setHistoricData] = useState([]);
  const [stationList, setStationList] = useState([]);
  const [stationStats, setStationStats] = useState([]);
  const [currentAQI, setCurrentAQI] = useState([]);
  const [selectedStation, setSelectedStation] = useState("");
  const [days, setDays] = useState(30);

  useEffect(() => {
    fetchHistoricAQI(selectedStation, days).then((d) => {
      setHistoricData(d.data || []);
      setStationList(d.stations || []);
    });
  }, [selectedStation, days]);

  useEffect(() => {
    fetchStationStats().then((d) => setStationStats(d.stations || []));
    fetchCurrentAQI().then((d) => setCurrentAQI(d.stations || []));
    const iv = setInterval(() => fetchCurrentAQI().then((d) => setCurrentAQI(d.stations || [])), 30000);
    return () => clearInterval(iv);
  }, []);

  // Build line chart data grouped by station
  const stationsInData = [...new Set(historicData.map((r) => r.station))];
  const lineChartData = {
    labels: [...new Set(historicData.filter((r) => r.station === stationsInData[0]).map((r) => {
      const d = new Date(r.timestamp);
      return `${d.getMonth() + 1}/${d.getDate()}`;
    }))],
    datasets: stationsInData.map((stn) => {
      const stnData = historicData.filter((r) => r.station === stn);
      return {
        label: stn,
        data: stnData.map((r) => r.aqi),
        borderColor: STATION_COLORS[stn] || "#888",
        backgroundColor: "transparent",
        tension: 0.3,
        pointRadius: 0,
        borderWidth: 2,
      };
    }),
  };

  const lineOptions = {
    responsive: true, maintainAspectRatio: false,
    plugins: { legend: { position: "top", labels: { color: "#e2e8f0" } } },
    scales: {
      y: { title: { display: true, text: "AQI", color: "#94a3b8" }, ticks: { color: "#94a3b8" }, grid: { color: "#334155" } },
      x: { ticks: { color: "#94a3b8", maxTicksLimit: 15 }, grid: { color: "#334155" } },
    },
  };

  // Station comparison bar chart
  const barData = {
    labels: stationStats.map((s) => s.station),
    datasets: [
      {
        label: "Mean AQI",
        data: stationStats.map((s) => s.mean_aqi),
        backgroundColor: stationStats.map((s) => STATION_COLORS[s.station] || "#888"),
      },
      {
        label: "Max AQI",
        data: stationStats.map((s) => s.max_aqi),
        backgroundColor: stationStats.map(() => "rgba(239, 68, 68, 0.4)"),
      },
    ],
  };

  const barOptions = {
    responsive: true, maintainAspectRatio: false,
    plugins: { legend: { position: "top", labels: { color: "#e2e8f0" } } },
    scales: {
      y: { ticks: { color: "#94a3b8" }, grid: { color: "#334155" } },
      x: { ticks: { color: "#94a3b8" }, grid: { color: "#334155" } },
    },
  };

  return (
    <div className="page civic-dashboard-page">
      <div className="page-header">
        <h2>📊 Civic Official Dashboard</h2>
        <p>Historic data analysis &amp; real-time AQI monitoring</p>
      </div>

      {/* Real-time AQI cards */}
      <div className="realtime-grid">
        {currentAQI.map((s, i) => {
          const badge = getRiskBadge(s.aqi);
          return (
            <div className="card stat-card" key={i}>
              <div className="stat-header">
                <strong>{s.station}</strong>
                <span className="aqi-badge" style={{ background: badge.color, color: badge.color === "#ffff00" ? "#000" : "#fff" }}>
                  {badge.label}
                </span>
              </div>
              <div className="stat-aqi" style={{ color: badge.color }}>{s.aqi}</div>
              <div className="stat-details">
                🌡 {s.temperature}°C &nbsp; 💧 {s.humidity}% &nbsp; 💨 {s.wind_speed} m/s
              </div>
            </div>
          );
        })}
      </div>

      {/* Controls */}
      <div className="dashboard-controls">
        <div className="form-group inline">
          <label>Station:</label>
          <select value={selectedStation} onChange={(e) => setSelectedStation(e.target.value)}>
            <option value="">All Stations</option>
            {stationList.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
        <div className="form-group inline">
          <label>Period:</label>
          <select value={days} onChange={(e) => setDays(Number(e.target.value))}>
            <option value={7}>Last 7 days</option>
            <option value={14}>Last 14 days</option>
            <option value={30}>Last 30 days</option>
            <option value={60}>Last 60 days</option>
            <option value={90}>Last 90 days</option>
          </select>
        </div>
      </div>

      <div className="dashboard-charts">
        {/* Historic line chart */}
        <div className="card chart-card">
          <h3>📈 Historic AQI Trend</h3>
          <div style={{ height: "350px" }}>
            {historicData.length > 0 ? <Line data={lineChartData} options={lineOptions} /> : <p className="muted">Loading...</p>}
          </div>
        </div>

        {/* Station comparison */}
        <div className="card chart-card">
          <h3>🏢 Station Comparison</h3>
          <div style={{ height: "350px" }}>
            {stationStats.length > 0 ? <Bar data={barData} options={barOptions} /> : <p className="muted">Loading...</p>}
          </div>
        </div>
      </div>

      {/* Detailed stats table */}
      <div className="card">
        <h3>📋 Station Statistics Summary</h3>
        <div className="stats-table-wrapper">
          <table className="stats-table">
            <thead>
              <tr>
                <th>Station</th>
                <th>Mean AQI</th>
                <th>Max AQI</th>
                <th>Min AQI</th>
                <th>Std Dev</th>
                <th>Unhealthy Hours</th>
                <th>Hazardous Hours</th>
                <th>Readings</th>
              </tr>
            </thead>
            <tbody>
              {stationStats.map((s, i) => (
                <tr key={i}>
                  <td><strong>{s.station}</strong></td>
                  <td>{s.mean_aqi}</td>
                  <td style={{ color: "#ef4444" }}>{s.max_aqi}</td>
                  <td style={{ color: "#22c55e" }}>{s.min_aqi}</td>
                  <td>{s.std_aqi}</td>
                  <td>{s.days_unhealthy}</td>
                  <td style={{ color: s.days_hazardous > 0 ? "#ef4444" : "inherit" }}>{s.days_hazardous}</td>
                  <td>{s.readings}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
