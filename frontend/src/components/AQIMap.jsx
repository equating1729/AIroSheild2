import { useEffect, useState } from "react";
import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Popup,
  Polyline,
  useMapEvents,
} from "react-leaflet";
import { fetchCurrentAQI, fetchRoute } from "../api";

const DELHI_CENTER = [28.6448, 77.2167];

function getAQIColor(aqi) {
  if (aqi <= 50) return "#00e400";
  if (aqi <= 100) return "#ffff00";
  if (aqi <= 200) return "#ff7e00";
  if (aqi <= 300) return "#ff0000";
  return "#7e0023";
}

function ClickHandler({ onClick }) {
  useMapEvents({
    click(e) {
      onClick(e.latlng);
    },
  });
  return null;
}

export default function AQIMap({ routeData, onMapClick, clickMode }) {
  const [stations, setStations] = useState([]);

  useEffect(() => {
    fetchCurrentAQI().then((data) => setStations(data.stations || []));
    const interval = setInterval(() => {
      fetchCurrentAQI().then((data) => setStations(data.stations || []));
    }, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <MapContainer
      center={DELHI_CENTER}
      zoom={11}
      style={{ height: "100%", width: "100%", borderRadius: "12px" }}
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <ClickHandler onClick={onMapClick} />

      {/* AQI Station Markers */}
      {stations.map((s, i) => (
        <CircleMarker
          key={i}
          center={[s.lat, s.lon]}
          radius={20}
          fillColor={getAQIColor(s.aqi)}
          fillOpacity={0.7}
          stroke={true}
          color="#333"
          weight={2}
        >
          <Popup>
            <div style={{ fontFamily: "system-ui", minWidth: "160px" }}>
              <strong>{s.station}</strong>
              <br />
              AQI: <strong style={{ color: getAQIColor(s.aqi) }}>
                {s.aqi}
              </strong>{" "}
              ({s.risk})
              <br />
              🌡 {s.temperature}°C | 💧 {s.humidity}% | 💨 {s.wind_speed} m/s
            </div>
          </Popup>
        </CircleMarker>
      ))}

      {/* Health Route (green) */}
      {routeData?.health_route && (
        <Polyline
          positions={routeData.health_route.coordinates}
          color="#22c55e"
          weight={5}
          opacity={0.8}
        />
      )}

      {/* Shortest Route (red dashed) */}
      {routeData?.shortest_route && (
        <Polyline
          positions={routeData.shortest_route.coordinates}
          color="#ef4444"
          weight={3}
          opacity={0.6}
          dashArray="10,10"
        />
      )}
    </MapContainer>
  );
}
