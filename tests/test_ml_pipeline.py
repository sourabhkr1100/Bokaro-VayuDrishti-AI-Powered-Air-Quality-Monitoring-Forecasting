"""Unit tests for the ML feature engineering, leakage prevention, multi-step validation, and forecasting."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from backend.config import ZONE_MAP
from backend.ml_engine import (
    FEATURE_COLUMNS,
    MLManager,
    build_supervised_features,
    train_and_forecast_zone,
)
from backend.services.open_meteo import ZoneDataset


def _make_synthetic_dataset(
    n_hist: int = 240,
    n_future: int = 48,
    inject_future_wx_nan_at: int | None = None,
    source_ts_override: str | None = None,
) -> ZoneDataset:
    rng = np.random.default_rng(7)
    hist_times = pd.date_range("2026-11-20 00:00", periods=n_hist, freq="1h")
    hours = hist_times.hour.to_numpy()

    temp = 22.0 + 6.0 * np.sin(2 * np.pi * (hours - 8) / 24.0)
    hum = 68.0 - 15.0 * np.sin(2 * np.pi * (hours - 8) / 24.0)
    wind = 4.5 + 2.5 * np.sin(2 * np.pi * (hours - 10) / 24.0)
    wind_dir = (180.0 + 40.0 * np.cos(2 * np.pi * hours / 24.0)) % 360.0
    pressure = 1010.0 + rng.normal(0, 0.8, size=n_hist)

    pm25 = np.zeros(n_hist)
    pm10 = np.zeros(n_hist)
    pm25[0] = 65.0
    pm10[0] = 95.0
    for i in range(1, n_hist):
        diurnal = 14.0 * np.cos(2 * np.pi * (hours[i] - 21) / 24.0)
        pm25[i] = max(10.0, 0.72 * pm25[i - 1] + 18.0 + diurnal - 1.2 * wind[i] + rng.normal(0, 2.0))
        pm10[i] = max(15.0, 0.65 * pm10[i - 1] + 0.45 * pm25[i - 1] + 12.0 + rng.normal(0, 2.5))

    hist_df = pd.DataFrame(
        {
            "timestamp": [t.strftime("%Y-%m-%dT%H:%M") for t in hist_times],
            "pm2_5": pm25,
            "pm10": pm10,
            "nitrogen_dioxide": 35.0,
            "sulphur_dioxide": 25.0,
            "carbon_monoxide": 400.0,
            "ozone": 45.0,
            "european_aqi": 60.0,
            "temperature_2m": temp,
            "relative_humidity_2m": hum,
            "wind_speed_10m": wind,
            "wind_direction_10m": wind_dir,
            "surface_pressure": pressure,
            "dt": hist_times,
        }
    )

    fut_times = pd.date_range(hist_times[-1] + pd.Timedelta(hours=1), periods=n_future, freq="1h")
    f_hours = fut_times.hour.to_numpy()
    fut_df = pd.DataFrame(
        {
            "timestamp": [t.strftime("%Y-%m-%dT%H:%M") for t in fut_times],
            "temperature_2m": 22.0 + 6.0 * np.sin(2 * np.pi * (f_hours - 8) / 24.0),
            "relative_humidity_2m": 68.0 - 15.0 * np.sin(2 * np.pi * (f_hours - 8) / 24.0),
            "wind_speed_10m": 4.5 + 2.5 * np.sin(2 * np.pi * (f_hours - 10) / 24.0),
            "wind_direction_10m": (180.0 + 40.0 * np.cos(2 * np.pi * f_hours / 24.0)) % 360.0,
            "surface_pressure": np.full(n_future, 1010.0),
            "dt": fut_times,
        }
    )
    if inject_future_wx_nan_at is not None and inject_future_wx_nan_at < len(fut_df):
        fut_df.loc[inject_future_wx_nan_at, "wind_speed_10m"] = np.nan

    src_ts = source_ts_override or hist_df["timestamp"].iloc[-1]
    return ZoneDataset(
        zone=ZONE_MAP["bokaro_steel_city"],
        source_timestamp=src_ts,
        current_hour_iso=hist_df["timestamp"].iloc[-1],
        fetched_at_utc=datetime.now(timezone.utc),
        current_aq={"pm2_5": float(pm25[-1]), "pm10": float(pm10[-1])},
        current_wx={"wind_speed_10m": float(wind[-1])},
        aq_units={"pm2_5": "µg/m³"},
        wx_units={"temperature_2m": "°C"},
        historical_df=hist_df,
        future_weather_df=fut_df,
    )


def test_no_temporal_leakage_same_or_future_and_deduplication():
    ds = _make_synthetic_dataset(n_hist=120)
    base_df, _ = build_supervised_features(ds.historical_df)

    target_ts = base_df["timestamp"].iloc[30]
    mod_hist = ds.historical_df.copy()
    # Perturb pm2_5 and pm10 at target_ts AND all future rows after target_ts
    mod_hist.loc[mod_hist["timestamp"] >= target_ts, "pm2_5"] = 999.0
    mod_hist.loc[mod_hist["timestamp"] >= target_ts, "pm10"] = 888.0
    # Also inject a duplicate row at target_ts to confirm deduplication prevents self-shift leakage
    dup_row = mod_hist[mod_hist["timestamp"] == target_ts].copy()
    mod_hist = pd.concat([mod_hist, dup_row], ignore_index=True)

    mod_df, _ = build_supervised_features(mod_hist)
    row_base = base_df[base_df["timestamp"] == target_ts][FEATURE_COLUMNS].iloc[0]
    row_mod = mod_df[mod_df["timestamp"] == target_ts][FEATURE_COLUMNS].iloc[0]
    assert np.allclose(row_base.to_numpy(), row_mod.to_numpy())


def test_chronological_training_multistep_backtest_and_fallback():
    ds = _make_synthetic_dataset(n_hist=240, n_future=48)

    state_primary = train_and_forecast_zone(ds, force_fallback=False)
    assert state_primary.model_status == "trained"
    assert state_primary.training_sample_count > state_primary.validation_sample_count
    assert state_primary.metrics_pm25 is not None
    assert state_primary.metrics_pm25["mae"] is not None
    assert state_primary.metrics_pm25["recursive_val_mae"] is not None
    assert state_primary.metrics_pm25["recursive_horizon_hours"] > 0
    assert len(state_primary.metrics_pm25["feature_importance"]) > 0
    assert state_primary.forecast_horizon_hours == 48

    train_end = state_primary.training_time_range.split(" → ")[1]  # type: ignore[union-attr]
    val_start = state_primary.validation_time_range.split(" → ")[0]  # type: ignore[union-attr]
    assert train_end < val_start

    state_fallback = train_and_forecast_zone(ds, force_fallback=True)
    assert state_fallback.model_status == "trained"
    assert state_fallback.is_fallback_model is True
    assert state_fallback.metrics_pm25 is not None
    assert state_fallback.metrics_pm25["feature_importance_method"] == "validation_permutation"


def test_insufficient_data_returns_unavailable_never_fake_metrics():
    ds_small = _make_synthetic_dataset(n_hist=45, n_future=24)
    state = train_and_forecast_zone(ds_small)
    assert state.model_status == "unavailable"
    assert state.metrics_pm25 is None
    assert state.forecast_horizon_hours == 0


def test_missing_future_weather_or_timestamp_gap_stops_forecast_transparently():
    ds_partial_wx = _make_synthetic_dataset(n_hist=200, n_future=48, inject_future_wx_nan_at=10)
    state = train_and_forecast_zone(ds_partial_wx)
    assert state.model_status == "trained"
    assert state.forecast_horizon_hours == 10

    # Trailing NaN in last 24h of historical_df must refuse silent lag-shifting
    ds_trailing_gap = _make_synthetic_dataset(n_hist=200, n_future=48)
    ds_trailing_gap.historical_df.loc[198, "pm2_5"] = np.nan
    state_gap = train_and_forecast_zone(ds_trailing_gap)
    assert state_gap.model_status == "trained"
    assert state_gap.forecast_horizon_hours == 0
    assert state_gap.error_message is not None


def test_ml_manager_invalidates_when_source_timestamp_advances():
    async def _run() -> None:
        mgr = MLManager()
        ds1 = _make_synthetic_dataset(n_hist=200, n_future=24, source_ts_override="2026-11-28T07:00")
        s1 = await mgr.get_or_train(ds1)
        assert s1.dataset_source_timestamp == "2026-11-28T07:00"

        # Same timestamp -> cached state returned
        s1_again = await mgr.get_or_train(ds1)
        assert s1_again.training_timestamp == s1.training_timestamp

        # Newer dataset timestamp -> automatic retrain triggered
        ds2 = _make_synthetic_dataset(n_hist=200, n_future=24, source_ts_override="2026-11-28T08:00")
        s2 = await mgr.get_or_train(ds2)
        assert s2.dataset_source_timestamp == "2026-11-28T08:00"
        assert s2.training_timestamp != s1.training_timestamp

    asyncio.run(_run())
