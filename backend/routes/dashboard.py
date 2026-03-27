"""Civic dashboard & auth endpoints — historic data, analysis, login."""

import os
import sys
import numpy as np
import pandas as pd
import joblib
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from datetime import datetime

ML_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "ml")
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data")
sys.path.insert(0, ML_DIR)

from feature_eng import FEATURE_COLUMNS

router = APIRouter()

# Load data once
_aqi_df = pd.read_csv(os.path.join(DATA_DIR, "aqi_data.csv"))
_aqi_df["timestamp"] = pd.to_datetime(_aqi_df["timestamp"])
_source_df = pd.read_csv(os.path.join(DATA_DIR, "source_data.csv"))

# Load trained model for stats
_model = joblib.load(os.path.join(ML_DIR, "models", "aqi_xgboost.joblib"))

# ── Known Delhi locations for route planner ──────────────────────────
DELHI_LOCATIONS = {
    "connaught place": {"lat": 28.6315, "lon": 77.2167},
    "india gate": {"lat": 28.6129, "lon": 77.2295},
    "red fort": {"lat": 28.6562, "lon": 77.2410},
    "lotus temple": {"lat": 28.5535, "lon": 77.2588},
    "qutub minar": {"lat": 28.5245, "lon": 77.1855},
    "anand vihar": {"lat": 28.6469, "lon": 77.3164},
    "ito": {"lat": 28.6289, "lon": 77.2405},
    "dwarka": {"lat": 28.5921, "lon": 77.0460},
    "rohini": {"lat": 28.7495, "lon": 77.0565},
    "chandni chowk": {"lat": 28.6506, "lon": 77.2303},
    "karol bagh": {"lat": 28.6514, "lon": 77.1907},
    "lajpat nagar": {"lat": 28.5700, "lon": 77.2373},
    "saket": {"lat": 28.5244, "lon": 77.2066},
    "nehru place": {"lat": 28.5491, "lon": 77.2533},
    "hauz khas": {"lat": 28.5494, "lon": 77.2001},
    "rajiv chowk": {"lat": 28.6328, "lon": 77.2197},
    "janpath": {"lat": 28.6258, "lon": 77.2181},
    "aiims": {"lat": 28.5672, "lon": 77.2100},
    "jnu": {"lat": 28.5402, "lon": 77.1662},
    "iit delhi": {"lat": 28.5460, "lon": 77.1926},
    "old delhi railway station": {"lat": 28.6618, "lon": 77.2281},
    "new delhi railway station": {"lat": 28.6425, "lon": 77.2199},
    "igdtuw": {"lat": 28.6631, "lon": 77.2332},
    "delhi secretariat": {"lat": 28.6147, "lon": 77.2268},
    "pragati maidan": {"lat": 28.6186, "lon": 77.2491},
}


# ── Auth ─────────────────────────────────────────────────────────────
class LoginRequest(BaseModel):
    username: str
    password: str


MOCK_USERS = {
    "admin": {"password": "admin123", "role": "civic_official", "name": "Admin Officer"},
    "user": {"password": "user123", "role": "citizen", "name": "Delhi Citizen"},
}


@router.post("/api/login")
def login(req: LoginRequest):
    user = MOCK_USERS.get(req.username)
    if not user or user["password"] != req.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {
        "token": f"mock-jwt-{req.username}-{int(datetime.now().timestamp())}",
        "username": req.username,
        "name": user["name"],
        "role": user["role"],
    }


# ── Location search ──────────────────────────────────────────────────
@router.get("/api/location_search")
def location_search(q: str = Query("", description="Location name")):
    """Search known Delhi locations by name (fuzzy prefix match)."""
    q_lower = q.lower().strip()
    if not q_lower:
        # Return all locations
        return {
            "results": [
                {"name": k.title(), "lat": v["lat"], "lon": v["lon"]}
                for k, v in DELHI_LOCATIONS.items()
            ]
        }
    matches = []
    for name, coords in DELHI_LOCATIONS.items():
        if q_lower in name:
            matches.append({"name": name.title(), "lat": coords["lat"], "lon": coords["lon"]})
    return {"results": matches[:10]}


# ── Historic AQI data ────────────────────────────────────────────────
@router.get("/api/historic_aqi")
def historic_aqi(
    station: str = Query("", description="Station name (empty = all)"),
    days: int = Query(90, description="Number of days of history"),
):
    """Return historic hourly AQI data for dashboard charts."""
    df = _aqi_df.copy()

    if station:
        df = df[df["station"].str.lower() == station.lower()]

    # Limit to last N days
    max_ts = df["timestamp"].max()
    cutoff = max_ts - pd.Timedelta(days=days)
    df = df[df["timestamp"] >= cutoff]

    # For large datasets, resample to 6-hourly for chart performance
    records = []
    for stn, grp in df.groupby("station"):
        grp = grp.set_index("timestamp").resample("6h").agg(
            {"aqi": "mean", "temperature": "mean", "humidity": "mean", "wind_speed": "mean"}
        ).dropna().reset_index()
        for _, row in grp.iterrows():
            records.append({
                "station": stn,
                "timestamp": row["timestamp"].isoformat(),
                "aqi": round(row["aqi"], 1),
                "temperature": round(row["temperature"], 1),
                "humidity": round(row["humidity"], 1),
                "wind_speed": round(row["wind_speed"], 1),
            })

    return {"data": records, "stations": list(df["station"].unique())}


# ── Station summary stats ────────────────────────────────────────────
@router.get("/api/station_stats")
def station_stats():
    """Aggregate stats per station for the civic dashboard."""
    stats = []
    for stn, grp in _aqi_df.groupby("station"):
        stats.append({
            "station": stn,
            "lat": grp["lat"].iloc[0],
            "lon": grp["lon"].iloc[0],
            "mean_aqi": round(grp["aqi"].mean(), 1),
            "max_aqi": round(grp["aqi"].max(), 1),
            "min_aqi": round(grp["aqi"].min(), 1),
            "std_aqi": round(grp["aqi"].std(), 1),
            "readings": len(grp),
            "days_unhealthy": int((grp["aqi"] > 200).sum()),
            "days_hazardous": int((grp["aqi"] > 300).sum()),
            "avg_temp": round(grp["temperature"].mean(), 1),
            "avg_humidity": round(grp["humidity"].mean(), 1),
        })
    return {"stations": stats}


# ── Model analysis ───────────────────────────────────────────────────
@router.get("/api/model_analysis")
def model_analysis():
    """Return XGBoost model performance metrics and feature importance."""
    importance = dict(zip(FEATURE_COLUMNS, _model.feature_importances_))
    sorted_imp = sorted(importance.items(), key=lambda x: x[1], reverse=True)

    return {
        "model_type": "XGBoost Regressor",
        "n_estimators": 200,
        "max_depth": 6,
        "target": "AQI (6-hour ahead)",
        "training_data": {
            "total_rows": len(_aqi_df),
            "stations": list(_aqi_df["station"].unique()),
            "date_range": {
                "start": _aqi_df["timestamp"].min().isoformat(),
                "end": _aqi_df["timestamp"].max().isoformat(),
            },
        },
        "feature_importance": [
            {"feature": f, "importance": round(float(v), 4)} for f, v in sorted_imp
        ],
        "source_model": {
            "model_type": "Random Forest Classifier",
            "classes": ["traffic", "dust", "burning"],
            "training_samples": len(_source_df),
            "class_distribution": _source_df["source"].value_counts().to_dict(),
        },
    }


# ── AQI distribution for analysis page ──────────────────────────────
@router.get("/api/aqi_distribution")
def aqi_distribution(station: str = Query("", description="Station name")):
    """Return AQI distribution buckets for histogram."""
    df = _aqi_df.copy()
    if station:
        df = df[df["station"].str.lower() == station.lower()]

    bins = [0, 50, 100, 200, 300, 500]
    labels = ["Good", "Moderate", "Unhealthy", "Very Unhealthy", "Hazardous"]
    df["category"] = pd.cut(df["aqi"], bins=bins, labels=labels)
    dist = df["category"].value_counts().reindex(labels, fill_value=0).to_dict()

    # Hourly average pattern
    hourly = df.groupby(df["timestamp"].dt.hour)["aqi"].mean()
    hourly_pattern = [{"hour": int(h), "avg_aqi": round(float(v), 1)} for h, v in hourly.items()]

    # Daily average pattern
    daily = df.groupby(df["timestamp"].dt.day_name())["aqi"].mean()
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    daily_pattern = [{"day": d, "avg_aqi": round(float(daily.get(d, 0)), 1)} for d in day_order]

    return {
        "distribution": dist,
        "hourly_pattern": hourly_pattern,
        "daily_pattern": daily_pattern,
    }
