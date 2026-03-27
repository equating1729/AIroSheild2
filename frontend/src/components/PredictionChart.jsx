import { useEffect, useState } from "react";
import { Line } from "react-chartjs-2";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler,
} from "chart.js";
import { fetchAQISeries } from "../api";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

function getRiskColor(risk) {
  switch (risk) {
    case "Good":
      return "#00e400";
    case "Moderate":
      return "#ffff00";
    case "Unhealthy":
      return "#ff7e00";
    case "Very Unhealthy":
      return "#ff0000";
    case "Hazardous":
      return "#7e0023";
    default:
      return "#999";
  }
}

export default function PredictionChart({ lat, lon }) {
  const [predictions, setPredictions] = useState([]);
  const [station, setStation] = useState("");

  useEffect(() => {
    if (lat && lon) {
      fetchAQISeries(lat, lon).then((data) => {
        setPredictions(data.predictions || []);
        setStation(data.station || "");
      });
    }
  }, [lat, lon]);

  if (!predictions.length) {
    return (
      <div className="card">
        <h3>📈 AQI Forecast (24h)</h3>
        <p style={{ color: "#888" }}>Click a station on the map to see predictions</p>
      </div>
    );
  }

  const data = {
    labels: predictions.map((p) => p.time),
    datasets: [
      {
        label: `AQI Prediction — ${station}`,
        data: predictions.map((p) => p.predicted_aqi),
        borderColor: "#6366f1",
        backgroundColor: "rgba(99, 102, 241, 0.1)",
        fill: true,
        tension: 0.4,
        pointBackgroundColor: predictions.map((p) => getRiskColor(p.risk)),
        pointRadius: 4,
      },
      {
        label: "Unhealthy Threshold",
        data: Array(predictions.length).fill(200),
        borderColor: "#ff000044",
        borderDash: [5, 5],
        pointRadius: 0,
        fill: false,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { position: "top", labels: { color: "#e2e8f0" } },
      tooltip: {
        callbacks: {
          afterLabel: (ctx) => {
            if (ctx.datasetIndex === 0) {
              return `Risk: ${predictions[ctx.dataIndex].risk}`;
            }
          },
        },
      },
    },
    scales: {
      y: {
        min: 0,
        max: 500,
        title: { display: true, text: "AQI", color: "#94a3b8" },
        ticks: { color: "#94a3b8" },
        grid: { color: "#334155" },
      },
      x: {
        title: { display: true, text: "Time", color: "#94a3b8" },
        ticks: { color: "#94a3b8", maxRotation: 45 },
        grid: { color: "#334155" },
      },
    },
  };

  return (
    <div className="card">
      <h3>📈 AQI Forecast — Next 24 Hours</h3>
      <div style={{ height: "280px" }}>
        <Line data={data} options={options} />
      </div>
    </div>
  );
}
