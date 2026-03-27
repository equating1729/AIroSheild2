"""AQI prediction endpoints — Live API + CSV fallback."""

import os
import sys
import asyncio
import numpy as np
import pandas as pd
import joblib
from fastapi import APIRouter, Query
from datetime import datetime, timedelta

# Add ml/ to path for feature_eng imports
ML_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "ml")
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data")
sys.path.insert(0, ML_DIR)

from feature_eng import FEATURE_COLUMNS

# ── Live API service (graceful if missing) ────────────────────────────────────
try:
    from services.live_api import fetch_aqi_by_coords, fetch_all_stations, fetch_weather
    LIVE_API_AVAILABLE = True
except ImportError:
    LIVE_API_AVAILABLE = False

router = APIRouter()

# ── Load ML model ─────────────────────────────────────────────────────────────
MODEL_PATH = os.path.join(ML_DIR, "models", "aqi_xgboost.joblib")
model = joblib.load(MODEL_PATH)

# ── Load CSV data (always kept as fallback) ───────────────────────────────────
_aqi_df = pd.read_csv(os.path.join(DATA_DIR, "aqi_data.csv"))
_aqi_df["timestamp"] = pd.to_datetime(_aqi_df["timestamp"])


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_risk_level(aqi: float) -> str:
    if aqi <= 50:
        return "Good"
    elif aqi <= 100:
        return "Moderate"
    elif aqi <= 200:
        return "Unhealthy"
    elif aqi <= 300:
        return "Very Unhealthy"
    else:
        return "Hazardous"


def _build_features_for_prediction(station_data: pd.DataFrame, hours_ahead: int) -> np.ndarray:
    """Build feature vector from recent station data for prediction."""
    recent = station_data.sort_values("timestamp").tail(48).copy()

    latest = recent.iloc[-1]
    aqi_values = recent["aqi"].values

    features = {
        "temperature": latest["temperature"],
        "humidity": latest["humidity"],
        "wind_speed": latest["wind_speed"],
        "hour": (latest["timestamp"] + timedelta(hours=hours_ahead)).hour,
        "day_of_week": (latest["timestamp"] + timedelta(hours=hours_ahead)).weekday(),
        "is_weekend": int((latest["timestamp"] + timedelta(hours=hours_ahead)).weekday() >= 5),
    }

    future_hour = features["hour"]
    features["hour_sin"] = np.sin(2 * np.pi * future_hour / 24)
    features["hour_cos"] = np.cos(2 * np.pi * future_hour / 24)

    features["aqi_lag_1"]  = aqi_values[-1]  if len(aqi_values) >= 1  else 200
    features["aqi_lag_3"]  = aqi_values[-3]  if len(aqi_values) >= 3  else 200
    features["aqi_lag_6"]  = aqi_values[-6]  if len(aqi_values) >= 6  else 200
    features["aqi_lag_12"] = aqi_values[-12] if len(aqi_values) >= 12 else 200
    features["aqi_lag_24"] = aqi_values[-24] if len(aqi_values) >= 24 else 200

    for w in [6, 12, 24]:
        window = aqi_values[-w:] if len(aqi_values) >= w else aqi_values
        features[f"aqi_rolling_mean_{w}"] = np.mean(window)
        features[f"aqi_rolling_std_{w}"]  = np.std(window) if len(window) > 1 else 0

    features["aqi_diff_1"] = aqi_values[-1] - aqi_values[-2] if len(aqi_values) >= 2 else 0
    features["aqi_diff_6"] = aqi_values[-1] - aqi_values[-6] if len(aqi_values) >= 6 else 0

    features["temp_x_wind"]     = features["temperature"] * features["wind_speed"]
    features["humidity_x_wind"] = features["humidity"]    * features["wind_speed"]

    return np.array([[features[col] for col in FEATURE_COLUMNS]])


def _patch_station_df_with_live(station_data: pd.DataFrame, live_aqi: dict, weather: dict) -> pd.DataFrame:
    """
    Inject one live row into the station DataFrame so the ML model
    uses real current AQI + weather as its most-recent lag features.
    """
    now = datetime.now()
    new_row = {
        "timestamp":   now,
        "station":     station_data["station"].iloc[-1],
        "lat":         station_data["lat"].iloc[-1],
        "lon":         station_data["lon"].iloc[-1],
        "aqi":         live_aqi.get("aqi", station_data["aqi"].iloc[-1]),
        "temperature": weather.get("temperature", station_data["temperature"].iloc[-1]),
        "humidity":    weather.get("humidity",    station_data["humidity"].iloc[-1]),
        "wind_speed":  weather.get("wind_speed",  station_data["wind_speed"].iloc[-1]),
    }
    return pd.concat([station_data, pd.DataFrame([new_row])], ignore_index=True)


def _nearest_station(lat: float, lon: float):
    stations = _aqi_df.groupby("station").first().reset_index()
    stations["dist"] = np.sqrt((stations["lat"] - lat) ** 2 + (stations["lon"] - lon) ** 2)
    return stations.loc[stations["dist"].idxmin(), "station"]


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/predict_aqi")
async def predict_aqi(
    lat: float = Query(28.6315, description="Latitude"),
    lon: float = Query(77.2167, description="Longitude"),
    hours: int = Query(6, description="Hours ahead to predict (1-24)"),
):
    """Predict AQI for a location N hours ahead (live data → ML model → forecast)."""
    hours = max(1, min(24, hours))
    nearest = _nearest_station(lat, lon)
    station_data = _aqi_df[_aqi_df["station"] == nearest].copy()

    data_source = "csv"
    live_info   = {}

    # ── Try live AQI + weather ────────────────────────────────────────────────
    if LIVE_API_AVAILABLE:
        live_aqi, weather = await asyncio.gather(
            fetch_aqi_by_coords(lat, lon),
            fetch_weather(lat, lon),
        )
        if live_aqi and weather:
            station_data = _patch_station_df_with_live(station_data, live_aqi, weather)
            data_source  = "live"
            live_info    = {
                "current_aqi":  live_aqi.get("aqi"),
                "pm25":         live_aqi.get("pm25"),
                "pm10":         live_aqi.get("pm10"),
                "temperature":  weather.get("temperature"),
                "humidity":     weather.get("humidity"),
                "wind_speed":   weather.get("wind_speed"),
            }

    X = _build_features_for_prediction(station_data, hours)
    predicted_aqi = float(model.predict(X)[0])
    predicted_aqi = max(0, min(500, predicted_aqi))

    return {
        "predicted_aqi":   round(predicted_aqi, 1),
        "risk":            _get_risk_level(predicted_aqi),
        "hours_ahead":     hours,
        "nearest_station": nearest,
        "location":        {"lat": lat, "lon": lon},
        "data_source":     data_source,   # "live" or "csv"
        "live_current":    live_info,     # empty dict if fallback
    }


@router.get("/predict_aqi_series")
async def predict_aqi_series(
    lat: float = Query(28.6315),
    lon: float = Query(77.2167),
):
    """Predict AQI for the next 24 hours (hourly). Uses live seed if available."""
    nearest      = _nearest_station(lat, lon)
    station_data = _aqi_df[_aqi_df["station"] == nearest].copy()
    data_source  = "csv"

    if LIVE_API_AVAILABLE:
        live_aqi, weather = await asyncio.gather(
            fetch_aqi_by_coords(lat, lon),
            fetch_weather(lat, lon),
        )
        if live_aqi and weather:
            station_data = _patch_station_df_with_live(station_data, live_aqi, weather)
            data_source  = "live"

    predictions = []
    now = datetime.now()
    for h in range(1, 25):
        X    = _build_features_for_prediction(station_data, h)
        pred = float(model.predict(X)[0])
        pred = max(0, min(500, pred))
        predictions.append({
            "hour":          h,
            "time":          (now + timedelta(hours=h)).strftime("%H:%M"),
            "predicted_aqi": round(pred, 1),
            "risk":          _get_risk_level(pred),
        })

    return {
        "station":     nearest,
        "data_source": data_source,
        "predictions": predictions,
    }


@router.get("/current_aqi")
async def current_aqi():
    """
    Return latest AQI for all stations.
    Tries live API first — falls back to CSV if unavailable.
    """
    # ── Live path ─────────────────────────────────────────────────────────────
    if LIVE_API_AVAILABLE:
        live_stations = await fetch_all_stations()
        if live_stations:
            for s in live_stations:
                s["risk"] = _get_risk_level(s["aqi"])
            return {"source": "live", "stations": live_stations}

    # ── CSV fallback ──────────────────────────────────────────────────────────
    latest = _aqi_df.sort_values("timestamp").groupby("station").tail(1)
    points = []
    for _, row in latest.iterrows():
        points.append({
            "station":     row["station"],
            "lat":         row["lat"],
            "lon":         row["lon"],
            "aqi":         row["aqi"],
            "risk":        _get_risk_level(row["aqi"]),
            "temperature": row["temperature"],
            "humidity":    row["humidity"],
            "wind_speed":  row["wind_speed"],
        })
    return {"source": "csv_fallback", "stations": points}
@router.get("/search_station")
async def search_station_endpoint(q: str):
    from services.live_api import search_station
    results = await search_station(q)
    return {"results": results}