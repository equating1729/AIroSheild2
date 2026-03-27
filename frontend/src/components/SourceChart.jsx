import { useEffect, useState } from "react";
import { Doughnut } from "react-chartjs-2";
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from "chart.js";
import { fetchIdentifySource } from "../api";

ChartJS.register(ArcElement, Tooltip, Legend);

const SOURCE_COLORS = {
  traffic: "#f59e0b",
  dust: "#a78bfa",
  burning: "#ef4444",
};

const SOURCE_ICONS = {
  traffic: "🚗",
  dust: "🏗️",
  burning: "🔥",
};

export default function SourceChart({ lat, lon }) {
  const [sourceData, setSourceData] = useState(null);

  useEffect(() => {
    if (lat && lon) {
      fetchIdentifySource(lat, lon).then(setSourceData);
    }
  }, [lat, lon]);

  if (!sourceData) {
    return (
      <div className="card">
        <h3>🔍 Pollution Sources</h3>
        <p style={{ color: "#888" }}>Click a location to identify sources</p>
      </div>
    );
  }

  const sources = sourceData.sources;
  const labels = Object.keys(sources).map(
    (k) => `${SOURCE_ICONS[k] || ""} ${k.charAt(0).toUpperCase() + k.slice(1)}`
  );
  const values = Object.values(sources).map((v) => (v * 100).toFixed(1));
  const colors = Object.keys(sources).map((k) => SOURCE_COLORS[k] || "#666");

  const data = {
    labels,
    datasets: [
      {
        data: values,
        backgroundColor: colors,
        borderColor: "#1e293b",
        borderWidth: 2,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: "bottom",
        labels: { color: "#e2e8f0", padding: 15 },
      },
      tooltip: {
        callbacks: {
          label: (ctx) => `${ctx.label}: ${ctx.raw}%`,
        },
      },
    },
  };

  return (
    <div className="card">
      <h3>🔍 Pollution Sources</h3>
      <div style={{ height: "220px" }}>
        <Doughnut data={data} options={options} />
      </div>
      <div className="source-badge">
        Primary: {SOURCE_ICONS[sourceData.primary_source]}{" "}
        <strong>
          {sourceData.primary_source.charAt(0).toUpperCase() +
            sourceData.primary_source.slice(1)}
        </strong>{" "}
        ({(sourceData.confidence * 100).toFixed(0)}% confidence)
      </div>
    </div>
  );
}
