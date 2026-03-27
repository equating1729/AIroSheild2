"""Pollution source identification endpoints."""

import os
import sys
import numpy as np
import joblib
from fastapi import APIRouter, Query
from datetime import datetime

ML_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "ml")
sys.path.insert(0, ML_DIR)

from feature_eng import SOURCE_LABELS

router = APIRouter()

# Load models
model = joblib.load(os.path.join(ML_DIR, "models", "source_rf.joblib"))
label_encoder = joblib.load(os.path.join(ML_DIR, "models", "source_label_encoder.joblib"))


@router.get("/identify_source")
def identify_source(
    lat: float = Query(28.6315, description="Latitude"),
    lon: float = Query(77.2167, description="Longitude"),
):
    """
    Identify probable pollution sources for the given location.
    Uses current time and mock sensor data to predict source probabilities.
    """
    now = datetime.now()
    hour = now.hour

    # Mock real-time sensor inputs based on location and time
    # In production, these would come from actual sensors
    np.random.seed(int(lat * 1000 + lon * 100 + hour))

    # Generate plausible feature values
    if 7 <= hour <= 10 or 17 <= hour <= 21:
        # Rush hours → higher traffic
        aqi_delta = np.random.uniform(40, 90)
        traffic_index = np.random.uniform(0.6, 1.0)
    elif 22 <= hour or hour <= 5:
        # Night → more likely burning
        aqi_delta = np.random.uniform(30, 70)
        traffic_index = np.random.uniform(0.1, 0.3)
    else:
        aqi_delta = np.random.uniform(20, 60)
        traffic_index = np.random.uniform(0.3, 0.7)

    wind_direction = np.random.uniform(0, 360)

    features = np.array([[aqi_delta, hour, traffic_index, wind_direction]])

    # Get class probabilities
    probs = model.predict_proba(features)[0]
    class_names = label_encoder.inverse_transform(range(len(probs)))

    result = {name: round(float(prob), 3) for name, prob in zip(class_names, probs)}

    # Sort by probability descending
    result = dict(sorted(result.items(), key=lambda x: x[1], reverse=True))

    primary_source = max(result, key=result.get)

    return {
        "sources": result,
        "primary_source": primary_source,
        "confidence": round(float(max(probs)), 3),
        "location": {"lat": lat, "lon": lon},
        "analysis_time": now.isoformat(),
        "features_used": {
            "aqi_delta": round(aqi_delta, 1),
            "hour": hour,
            "traffic_index": round(traffic_index, 3),
            "wind_direction": round(wind_direction, 1),
        },
    }
