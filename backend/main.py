"""Delhi Air Health Companion — FastAPI Backend."""

import os
import sys

# Ensure project root is on path
PROJECT_ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, PROJECT_ROOT)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes.aqi import router as aqi_router
from routes.route import router as route_router
from routes.source import router as source_router
from routes.dashboard import router as dashboard_router

app = FastAPI(
    title="Delhi Air Health Companion",
    description="AI-powered air pollution prediction, routing, and source identification for Delhi",
    version="1.0.0",
)

# CORS — allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(aqi_router, tags=["AQI Prediction"])
app.include_router(route_router, tags=["Route Planning"])
app.include_router(source_router, tags=["Source Identification"])
app.include_router(dashboard_router, tags=["Dashboard & Auth"])


@app.get("/")
def root():
    return {
        "name": "Delhi Air Health Companion API",
        "version": "1.0.0",
        "endpoints": {
            "predict_aqi": "GET /predict_aqi?lat=28.63&lon=77.22&hours=6",
            "predict_series": "GET /predict_aqi_series?lat=28.63&lon=77.22",
            "current_aqi": "GET /current_aqi",
            "route": "POST /route",
            "identify_source": "GET /identify_source?lat=28.63&lon=77.22",
            "graph_info": "GET /graph_info",
            "docs": "GET /docs",
        },
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
