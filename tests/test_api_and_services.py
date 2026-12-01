"""Tests for Open-Meteo parsing, error handling, CSV injection guard, advisories, and API routes."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.aqi_engine import calculate_cpcb_aqi
from backend.config import ZONE_MAP
from backend.main import app
from backend.ml_engine import train_and_forecast_zone
from backend.services.advisory_engine import generate_advisories
from backend.services.open_meteo import (
    DataUnavailableError,
    OpenMeteoClient,
    parse_open_meteo_payloads,
)
from backend.services.report_service import generate_zone_csv_report


def _sample_open_meteo_payloads():
    times = [t.strftime("%Y-%m-%dT%H:%M") for t in pd.date_range("2026-11-20 00:00", periods=168, freq="1h")]
    aq = {
        "current": {
            "time": "2026-11-24T23:30",
            "pm2_5": 88.0,
            "pm10": 122.0,
            "nitrogen_dioxide": 45.0,
            "sulphur_dioxide": 32.0,
            "carbon_monoxide": 950.0,
            "ozone": 58.0,
            "european_aqi": 72.0,
        },
        "hourly_units": {"pm2_5": "µg/m³", "carbon_monoxide": "µg/m³"},
        "hourly": {
            "time": times,
            "pm2_5": [70.0 + (i % 12) for i in range(168)],
            "pm10": [105.0 + (i % 15) for i in range(168)],
            "nitrogen_dioxide": [42.0] * 168,
            "sulphur_dioxide": [30.0] * 168,
            "carbon_monoxide": [900.0] * 168,
            "ozone": [55.0] * 168,
            "european_aqi": [65.0] * 168,
        },
    }
    wx = {
        "current": {
            "time": "2026-11-24T23:30",
            "temperature_2m": 21.0,
            "relative_humidity_2m": 68.0,
            "wind_speed_10m": 3.2,
            "wind_direction_10m": 210.0,
            "surface_pressure": 996.0,
        },
        "hourly_units": {"temperature_2m": "°C", "wind_speed_10m": "km/h"},
        "hourly": {
            "time": times,
            "temperature_2m": [20.0 + (i % 8) for i in range(168)],
            "relative_humidity_2m": [65.0] * 168,
            "wind_speed_10m": [3.5 + (i % 4) * 0.5 for i in range(168)],
            "wind_direction_10m": [210.0] * 168,
            "surface_pressure": [996.0] * 168,
        },
    }
    return aq, wx


def test_parse_open_meteo_separates_past_and_future_and_sanitizes_inf():
    aq, wx = _sample_open_meteo_payloads()
    aq["current"]["pm2_5"] = float("inf")
    wx["current"]["wind_speed_10m"] = float("nan")
    ds = parse_open_meteo_payloads(ZONE_MAP["balidih"], aq, wx)
    assert ds.current_hour_iso == "2026-11-24T23:00"
    assert ds.historical_df["timestamp"].max() == "2026-11-24T23:00"
    assert ds.future_weather_df["timestamp"].min() == "2026-11-25T00:00"
    assert len(ds.future_weather_df) == 48
    assert ds.current_aq["pm2_5"] is None
    assert ds.current_wx["wind_speed_10m"] is None


def test_parse_invalid_payload_raises():
    with pytest.raises(ValueError):
        parse_open_meteo_payloads(ZONE_MAP["balidih"], {"bad": 1}, {"hourly": {"time": []}})


def test_stale_cache_fallback_and_unavailable_error():
    async def _run() -> None:
        client = OpenMeteoClient()

        with patch.object(client, "_fetch_zone_live_unlocked", new=AsyncMock(side_effect=DataUnavailableError("timeout"))):
            with pytest.raises(DataUnavailableError):
                await client.get_zone_dataset("chas")

        aq, wx = _sample_open_meteo_payloads()
        old_ds = parse_open_meteo_payloads(
            ZONE_MAP["chas"], aq, wx, fetched_at_utc=datetime.now(timezone.utc) - timedelta(hours=2)
        )
        client._cache["chas"] = old_ds

        with patch.object(client, "_fetch_zone_live_unlocked", new=AsyncMock(side_effect=DataUnavailableError("network down"))):
            stale_ds = await client.get_zone_dataset("chas")
            assert stale_ds.is_stale is True
            assert stale_ds.data_status == "stale_cache"
            assert stale_ds.cache_age_seconds >= 7000
            assert stale_ds.error_detail is not None

            # allow_stale_fallback=False must raise instead of returning stale cache
            with pytest.raises(DataUnavailableError):
                await client.get_zone_dataset("chas", force_refresh=True, allow_stale_fallback=False)

    asyncio.run(_run())


def test_http_429_retry_raises_descriptive_error_with_http_date():
    async def _run() -> None:
        client = OpenMeteoClient()
        mock_resp = MagicMock(spec=httpx.Response)
        mock_resp.status_code = 429
        mock_resp.headers = {"Retry-After": "Wed, 21 Oct 2015 07:28:00 GMT"}

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.get = AsyncMock(return_value=mock_resp)

        with pytest.raises(DataUnavailableError) as exc_info:
            await client._get_json_with_retry(mock_http, "https://example.test", {})
        assert "429" in str(exc_info.value)
        assert "None" not in str(exc_info.value)

    asyncio.run(_run())


def test_advisory_and_csv_report_generation_with_formula_guard():
    aq, wx = _sample_open_meteo_payloads()
    ds = parse_open_meteo_payloads(ZONE_MAP["balidih"], aq, wx)

    hourly = {
        "pm2_5": ds.historical_df["pm2_5"].tolist(),
        "pm10": ds.historical_df["pm10"].tolist(),
        "no2": ds.historical_df["nitrogen_dioxide"].tolist(),
        "so2": ds.historical_df["sulphur_dioxide"].tolist(),
        "co": ds.historical_df["carbon_monoxide"].tolist(),
        "o3": ds.historical_df["ozone"].tolist(),
    }
    aqi_res = calculate_cpcb_aqi(hourly, co_in_ug_m3=True)
    ml_state = train_and_forecast_zone(ds)

    adv = generate_advisories(ds, aqi_res, ml_state)
    assert len(adv["advisories"]) >= 1
    assert adv["current_aqi"] == aqi_res.aqi

    # Inject formula prefix into source_timestamp to verify CSV formula neutralization
    ds.source_timestamp = "=CMD('calc')"
    csv_text = generate_zone_csv_report(ds, aqi_res, ml_state)
    assert "Balidih Industrial Area" in csv_text
    assert "'=CMD('calc')" in csv_text
    assert "HISTORICAL_24H_TIMESTAMP" in csv_text
    assert "AI_FORECAST_TIMESTAMP" in csv_text
    assert str(aqi_res.aqi) in csv_text


def test_api_routes_with_mocked_dataset_and_train_requires_live():
    aq, wx = _sample_open_meteo_payloads()
    ds = parse_open_meteo_payloads(ZONE_MAP["bokaro_steel_city"], aq, wx)

    client = TestClient(app)
    resp_zones = client.get("/api/zones")
    assert resp_zones.status_code == 200
    assert len(resp_zones.json()) == 5

    resp_404 = client.get("/api/air-quality/unknown_zone")
    assert resp_404.status_code == 404

    with patch("backend.services.open_meteo.open_meteo_client.get_zone_dataset", new=AsyncMock(return_value=ds)):
        r_aq = client.get("/api/air-quality/bokaro_steel_city")
        assert r_aq.status_code == 200
        assert r_aq.json()["status"] == "valid"

        r_hist = client.get("/api/history/bokaro_steel_city?hours=24")
        assert r_hist.status_code == 200
        assert r_hist.json()["hours_returned"] == 24

        r_train = client.post("/api/train/bokaro_steel_city")
        assert r_train.status_code == 200
        assert r_train.json()["model"]["model_status"] == "trained"

        r_csv = client.get("/api/report/bokaro_steel_city")
        assert r_csv.status_code == 200
        assert "text/csv" in r_csv.headers["content-type"]

    with patch(
        "backend.services.open_meteo.open_meteo_client.get_zone_dataset",
        new=AsyncMock(side_effect=DataUnavailableError("Live feed unreachable")),
    ):
        r_train_fail = client.post("/api/train/bokaro_steel_city")
        assert r_train_fail.status_code == 503
