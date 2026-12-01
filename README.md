# Bokaro VayuDrishti

**Real-Time AI Air Quality Monitoring, Indian CPCB NAQI Computation, Industrial Emission Intelligence, and Recursive ML Forecasting Platform for Bokaro District, Jharkhand, India.**

> **Scientific Transparency Notice:** Air quality and meteorological inputs are retrieved live from the Open-Meteo Air Quality (CAMS) and Weather Forecast APIs for Bokaro's five configured geographic coordinates. Readings represent **model-derived atmospheric estimates** for those coordinates and are **not** physical CPCB continuous ambient air quality monitoring station (CAAQMS) ground sensor measurements.

---

## 1. Architecture & Folder Structure

```text
vayudristi/
├── backend/
│   ├── main.py                        # FastAPI app, CORS, router registration
│   ├── config.py                      # 5 Bokaro zone coordinates, API URLs, cache TTL
│   ├── aqi_engine.py                  # Indian CPCB NAQI calculator & breakpoint engine
│   ├── ml_engine.py                   # Causal feature pipeline, XGBoost/HGBR training, recursive 48h forecast
│   ├── api/routes/
│   │   ├── helpers.py                 # Shared validation, AQI & metadata serialization
│   │   ├── monitoring.py              # /health, /zones, /overview, /air-quality, /weather, /history
│   │   └── intelligence.py            # /forecast, /model, /train (live retrain), /advisory, /report (CSV)
│   ├── schemas/models.py              # Strict Pydantic v2 response contracts
│   └── services/
│       ├── open_meteo.py              # Async HTTPX client, retries, freshness & stale-cache guard
│       ├── advisory_engine.py         # Rule-based EN/HI decision support & industrial corridor analysis
│       └── report_service.py          # Dynamic CSV situation report generator
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── dashboard/             # Header, DistrictOverview, ZoneDetailBanner, PollutantBreakdown
│   │   │   ├── map/                   # BokaroMap (Leaflet with earthy zero-blue styling & wind vectors)
│   │   │   ├── charts/                # PollutionTrendChart & ForecastChart (Recharts)
│   │   │   ├── advisory/              # IndustrialPanel & AdvisoryPanel
│   │   │   └── ai/                    # AiTransparencyDrawer ("HOW THE AI WORKS")
│   │   ├── hooks/useDashboardData.ts  # Non-overlapping polling, live retrain state, report export
│   │   ├── locales/translations.ts    # English / हिन्दी UI dictionary
│   │   ├── services/api.ts            # Type-safe API client
│   │   ├── types/api.ts               # TypeScript contracts
│   │   └── utils/formatters.ts        # Time and wind compass formatters
│   ├── package.json
│   ├── tailwind.config.js             # Earthy Parchment / Sand / Forest / Terracotta / Ochre palette
│   └── vite.config.ts                 # Proxies /api to http://127.0.0.1:8000
├── tests/
│   ├── test_aqi_engine.py
│   ├── test_ml_pipeline.py
│   └── test_api_and_services.py
├── requirements.txt
└── README.md
```

---

## 2. Technology Stack

- **Backend:** Python, FastAPI, Uvicorn, HTTPX, Pandas, NumPy, Scikit-learn, XGBoost, Pydantic
- **Frontend:** React 18, Vite, TypeScript, Tailwind CSS, Leaflet, React-Leaflet, Recharts, Lucide React

---

## 3. Configured Bokaro Monitoring Zones & Real Data Sources

Data is fetched live without API keys from:
- **Open-Meteo Air Quality API:** `https://air-quality-api.open-meteo.com/v1/air-quality`
- **Open-Meteo Weather Forecast API:** `https://api.open-meteo.com/v1/forecast`

| Zone ID | Zone Name | Latitude | Longitude | Focus |
|---|---|---|---|---|
| `bokaro_steel_city` | Bokaro Steel City (Sector 4 / City Centre) | `23.6693` | `86.1511` | Urban / Industrial |
| `balidih` | Balidih Industrial Area | `23.6836` | `86.0581` | Industrial Corridor |
| `chandrapura` | Chandrapura Thermal Power Belt | `23.7867` | `86.1224` | Thermal Power Corridor |
| `chas` | Chas Municipal Area | `23.6362` | `86.1828` | Municipal |
| `bermo_phusro` | Bermo / Phusro Coal Belt | `23.7607` | `86.0530` | Coal Mining Corridor |

---

## 4. Indian CPCB National AQI Methodology

Implemented in `backend/aqi_engine.py`:
- Linear sub-index interpolation:
  `I = ((I_HI - I_LO) / (BP_HI - BP_LO)) * (C - BP_LO) + I_LO`
- **24-hour rolling averages** (minimum 16 valid hours required): `PM2.5` (`µg/m³`), `PM10` (`µg/m³`), `NO₂` (`µg/m³`), `SO₂` (`µg/m³`).
- **8-hour rolling averages** (minimum 6 valid hours required): `CO` (converted from Open-Meteo `µg/m³` to CPCB `mg/m³` by dividing by `1000`), `O₃` (`µg/m³`).
- Overall AQI equals the maximum valid sub-index when at least 3 pollutants are valid and at least one is `PM2.5` or `PM10`. Otherwise returns `insufficient_data` with an explicit reason.

---

## 5. ML Forecasting Pipeline

Implemented in `backend/ml_engine.py`:
- **Training Data:** Previous 14 days of strictly historical hourly data (`timestamp <= current_hour`). No future air-quality hours are ever leaked into training or validation.
- **Features (29 total):** Causal lags (`1h, 3h, 6h, 24h`) for `PM2.5` and `PM10`, strictly shifted causal rolling means (`6h, 24h`), cyclic time encodings (`hour_sin/cos`, `weekday_sin/cos`), meteorology (`temperature_2m`, `relative_humidity_2m`, `wind_speed_10m`, `wind_direction_10m`, `surface_pressure`), and dispersion/humidity interactions.
- **Validation:** Chronological 80% training / 20% validation split (no shuffling) evaluated with `MAE`, `RMSE`, `R²`, and persistence baseline (`y(t-1)`) comparison.
- **Models:** Separate `XGBRegressor` models for `PM2.5` and `PM10` (with `HistGradientBoostingRegressor` + permutation importance as an explicitly reported fallback if XGBoost is unavailable).
- **Recursive 48h Forecasting:** Steps forward hour by hour over live Open-Meteo weather forecasts, feeding predicted `PM2.5`/`PM10` back into the lag/rolling state. Missing future weather halts recursion transparently instead of inventing weather values.

---

## 6. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service status, ML backend, Open-Meteo URLs, per-zone cache freshness |
| `GET` | `/api/zones` | Five configured Bokaro geographic zones |
| `GET` | `/api/overview` | District-level mathematical mean AQI & all 5 zone summary cards |
| `GET` | `/api/air-quality/{zone_id}` | Indian CPCB AQI, sub-indices, averaging counts, freshness metadata |
| `GET` | `/api/weather/{zone_id}` | Current meteorology (temperature, humidity, wind speed/direction, pressure) |
| `GET` | `/api/history/{zone_id}?hours=24` | Historical hourly pollutant & weather time series |
| `GET` | `/api/forecast/{zone_id}` | 48-hour recursive ML forecast, uncertainty band, & model metadata |
| `GET` | `/api/model/{zone_id}` | Trained model provenance, metrics, feature importances, and limitations |
| `POST` | `/api/train/{zone_id}` | Live fetch + feature rebuild + chronological retrain + updated forecast |
| `GET` | `/api/advisory/{zone_id}` | Rule-based EN/HI advisories + industrial corridor intelligence |
| `GET` | `/api/report/{zone_id}` | Dynamic CSV Situation Report download |

---

## 7. Quick Start (Two Terminals)

### Terminal 1 — Backend

```bash
pip install -r requirements.txt
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Backend docs: `http://127.0.0.1:8000/docs`

### Terminal 2 — Frontend

```bash
cd frontend
npm install
npm run dev
```

Open the dashboard at: `http://127.0.0.1:5173` (or `http://localhost:5173`)

---

## 8. Running Tests

```bash
python -m pytest -v
cd frontend && npm run build
```
.
---

## 9. Model Limitations & Troubleshooting

- **Model Limitations:** Source data comes from Open-Meteo gridded atmospheric models rather than physical ground sensors; 14-day windows limit seasonal generalization; recursive forecasts compound error when meteorological forecasts shift unexpectedly.
- **Open-Meteo Unreachable / Offline:** The UI displays a clear `DATA UNAVAILABLE` or `STALE CACHE` indicator with original source timestamp and age instead of substituting synthetic values.
- **CORS / Proxy Issues:** Ensure the backend runs on `127.0.0.1:8000` (or `localhost:8000`) and Vite runs on port `5173`.
