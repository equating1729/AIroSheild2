# AiroSheild
AI-powered air pollution prediction, health-optimized routing, pollution source identification, and real-time visualization dashboard for Delhi.

## Architecture

```
airosheild/
├── backend/            # FastAPI REST API
│   ├── main.py         # App entry point, CORS, router registration
│   └── routes/
│       ├── aqi.py      # AQI prediction endpoints
│       ├── route.py    # Low-pollution route planner
│       └── source.py   # Pollution source identification
├── ml/                 # Machine Learning
│   ├── feature_eng.py  # Shared feature engineering
│   ├── train_aqi.py    # XGBoost AQI predictor
│   ├── train_source.py # Random Forest source classifier
│   └── models/         # Saved .joblib models
├── data/               # Datasets
│   ├── generate_mock_data.py
│   ├── aqi_data.csv    # ~10,800 rows, 5 stations, 90 days
│   ├── source_data.csv # 1,200 labelled samples
│   └── delhi_roads.graphml  # 144 nodes, 266 edges
├── frontend/           # React + Vite dashboard
│   └── src/
│       ├── components/
│       │   ├── AQIMap.jsx         # Leaflet map with AQI markers + routes
│       │   ├── PredictionChart.jsx # Chart.js 24h AQI forecast
│       │   ├── RoutePanel.jsx     # Route planner controls
│       │   └── SourceChart.jsx    # Doughnut chart for source probabilities
│       ├── api.js      # REST client
│       └── App.jsx     # Dashboard layout
├── requirements.txt
└── README.md
```

## Tech Stack

| Layer     | Technology                                    |
|-----------|-----------------------------------------------|
| ML        | XGBoost, Scikit-learn, Pandas, NumPy          |
| Backend   | FastAPI, Uvicorn                               |
| GIS       | NetworkX (modified Dijkstra), GraphML          |
| Frontend  | React, Vite, Leaflet, Chart.js                 |

## Quick Start

### 1. Install Python Dependencies

```bash
pip3 install -r requirements.txt
```

### 2. Generate Mock Data (if not already present)

```bash
python3 data/generate_mock_data.py
```

### 3. Train ML Models (if not already trained)

```bash
python3 ml/train_aqi.py
python3 ml/train_source.py
```

### 4. Start Backend

```bash
cd backend
python3 main.py
# → API at http://localhost:8000
# → Docs at http://localhost:8000/docs
```

### 5. Start Frontend

```bash
cd frontend
npm install
npm run dev
# → Dashboard at http://localhost:5173
```

## API Endpoints

| Method | Endpoint               | Description                              |
|--------|------------------------|------------------------------------------|
| GET    | `/predict_aqi`         | Predict AQI N hours ahead                |
| GET    | `/predict_aqi_series`  | 24-hour hourly AQI forecast              |
| GET    | `/current_aqi`         | Current AQI for all stations             |
| POST   | `/route`               | Health-optimized vs shortest route        |
| GET    | `/identify_source`     | Pollution source probabilities            |
| GET    | `/graph_info`          | Road graph metadata                       |
| GET    | `/docs`                | Interactive Swagger docs                  |

### Example Requests

```bash
# Predict AQI 6 hours ahead
curl "http://localhost:8000/predict_aqi?lat=28.63&lon=77.22&hours=6"

# Get route
curl -X POST http://localhost:8000/route \
  -H "Content-Type: application/json" \
  -d '{"start": [28.60, 77.18], "end": [28.68, 77.27]}'

# Identify pollution source
curl "http://localhost:8000/identify_source?lat=28.63&lon=77.22"
```

## Modules

### Module 1: AQI Prediction
- **Model**: XGBoost Regressor (200 trees, depth 6)
- **Features**: Lag values (t-1, t-3, t-6, t-12, t-24), rolling means/stds, cyclical hour encoding, weather interactions
- **Target**: AQI 6 hours ahead
- **Metrics**: MAE ~13, RMSE ~17

### Module 2: Low-Pollution Route Planner
- **Algorithm**: Modified Dijkstra on NetworkX graph
- **Weight formula**: `distance × (avg_AQI / 100)`
- **Output**: Health route vs shortest route with exposure reduction percentage

### Module 3: Pollution Source Identification
- **Model**: Random Forest Classifier (150 trees)
- **Classes**: Traffic (🚗), Construction Dust (🏗️), Biomass Burning (🔥)
- **Accuracy**: ~98% on mock data

### Module 4: Web Dashboard
- Interactive Leaflet map with color-coded AQI station markers
- 24-hour AQI forecast line chart
- Route planner with click-to-set start/end points
- Pollution source doughnut chart
- Dark theme, responsive layout
- Auto-refresh every 30 seconds

## What Is Mocked

| Component          | Mocked? | Details                                              |
|--------------------|---------|------------------------------------------------------|
| AQI Data           | ✅ Yes  | Synthetic data with realistic diurnal/seasonal patterns |
| Weather Data       | ✅ Yes  | Generated with temperature, humidity, wind patterns   |
| Road Network       | ✅ Yes  | Synthetic grid graph approximating central Delhi      |
| Sensor Inputs      | ✅ Yes  | Source identification uses generated traffic/wind data |
| ML Models          | ❌ Real | Actually trained XGBoost and Random Forest models     |
| Routing Algorithm  | ❌ Real | Real modified Dijkstra on weighted graph              |
| Dashboard          | ❌ Real | Fully functional React app with live API calls        |

## Future Improvements

- **Real data integration**: Connect to CPCB/OpenAQ APIs for live AQI readings
- **OSM integration**: Use real OpenStreetMap road data via `osmnx`
- **LSTM model**: Add deep learning time-series forecasting
- **Anomaly detection**: Isolation Forest for AQI spike alerts
- **User auth**: Save favorite routes and locations
- **Mobile app**: React Native companion
- **Historical analysis**: Trend visualization over months/years
- **Multi-city**: Extend beyond Delhi to other Indian cities
- **Real-time streaming**: WebSocket updates instead of polling

## License

MIT — Built for hackathon demonstration purposes.
"# AiroShield_Update" 
"# AiroShield_Update" 
"# AIroSheild2" 
