"""Real-data ML training, chronological + rolling multi-step validation, and recursive forecasting.

Trains separate XGBoost (or HistGradientBoosting fallback) models per zone for PM2.5
and PM10 using 14-day historical Open-Meteo data on a strictly contiguous 1h grid,
chronological 80/20 split, 1-step + rolling-origin multi-step backtesting, real feature
importance, and contiguous recursive 24-48h forecasting over live Open-Meteo weather forecasts.
"""

from __future__ import annotations

import asyncio
import logging
import math
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from weakref import WeakKeyDictionary

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from backend.aqi_engine import calculate_projected_pm_aqi
from backend.services.open_meteo import ZoneDataset

logger = logging.getLogger(__name__)

try:
    from xgboost import XGBRegressor

    XGBOOST_AVAILABLE = True
except Exception:  # pragma: no cover - environment dependent
    XGBRegressor = None  # type: ignore[assignment]
    XGBOOST_AVAILABLE = False


FEATURE_LABELS: Dict[str, str] = {
    "pm2_5_lag_1": "PM2.5 lag 1 hour",
    "pm2_5_lag_3": "PM2.5 lag 3 hours",
    "pm2_5_lag_6": "PM2.5 lag 6 hours",
    "pm2_5_lag_24": "PM2.5 lag 24 hours",
    "pm10_lag_1": "PM10 lag 1 hour",
    "pm10_lag_3": "PM10 lag 3 hours",
    "pm10_lag_6": "PM10 lag 6 hours",
    "pm10_lag_24": "PM10 lag 24 hours",
    "pm2_5_roll_6": "PM2.5 rolling 6h mean",
    "pm2_5_roll_24": "PM2.5 rolling 24h mean",
    "pm10_roll_6": "PM10 rolling 6h mean",
    "pm10_roll_24": "PM10 rolling 24h mean",
    "hour": "Hour of day",
    "day_of_week": "Day of week",
    "hour_sin": "Hour sine",
    "hour_cos": "Hour cosine",
    "weekday_sin": "Weekday sine",
    "weekday_cos": "Weekday cosine",
    "temperature_2m": "Temperature (°C)",
    "relative_humidity_2m": "Relative humidity (%)",
    "wind_speed_10m": "Wind speed (km/h)",
    "wind_direction_10m": "Wind direction (°)",
    "surface_pressure": "Surface pressure (hPa)",
    "pm25_lag1_x_humidity": "PM2.5 lag 1h × Humidity",
    "pm25_lag1_div_wind": "PM2.5 lag 1h / Wind dispersion",
    "pm10_lag1_div_wind": "PM10 lag 1h / Wind dispersion",
    "temp_x_humidity": "Temperature × Humidity",
    "wind_u_proxy": "Wind zonal vector (u)",
    "wind_v_proxy": "Wind meridional vector (v)",
}

FEATURE_COLUMNS: List[str] = list(FEATURE_LABELS.keys())

WEATHER_COLS = [
    "temperature_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    "wind_direction_10m",
    "surface_pressure",
]

MODEL_LIMITATIONS: List[str] = [
    "Training and current readings derive from Open-Meteo CAMS & Weather gridded atmospheric models rather than physical CPCB ground analyzers.",
    "Zone coordinates represent district monitoring points and are not verified physical regulatory sensor stations.",
    "Models train on up to 14 days (~336 hours) of recent historical data; seasonal regime shifts outside this window are not captured.",
    "Recursive multi-step forecasting compounds uncertainty over 24-48 hours and depends on NWP weather forecast accuracy; 1-step holdout error understates 48h error, so rolling-origin recursive backtest MAE/RMSE are also reported.",
    "This AI system is an analytical decision-support aid and not a substitute for official CPCB/JSPCB regulatory monitoring.",
]


@dataclass
class TrainedTargetResult:
    target: str
    model: Any
    mae: Optional[float]
    rmse: Optional[float]
    r2: Optional[float]
    baseline_mae: Optional[float]
    baseline_rmse: Optional[float]
    resid_std: float
    feature_importance_method: str
    feature_importance: List[Dict[str, Any]]


@dataclass
class ZoneMLState:
    zone_id: str
    model_status: str  # "trained", "unavailable", "training_failed"
    model_type: str
    is_fallback_model: bool
    dataset_source_timestamp: Optional[str]
    training_timestamp: Optional[str]
    training_duration_ms: Optional[int]
    total_raw_hours: int
    usable_sample_count: int
    training_sample_count: int
    validation_sample_count: int
    training_time_range: Optional[str]
    validation_time_range: Optional[str]
    forecast_horizon_hours: int
    data_source: str
    metrics_pm25: Optional[Dict[str, Any]] = None
    metrics_pm10: Optional[Dict[str, Any]] = None
    forecast_points: List[Dict[str, Any]] = field(default_factory=list)
    uncertainty_method: Optional[str] = None
    error_message: Optional[str] = None


def _is_finite_non_neg(val: Any) -> bool:
    if val is None or isinstance(val, bool):
        return False
    try:
        f = float(val)
    except (TypeError, ValueError):
        return False
    return math.isfinite(f) and f >= 0.0


def build_supervised_features(historical_df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
    """Engineer strictly causal features on a deduplicated, contiguous 1-hour grid.

    All lag and rolling pollutant features at timestamp t strictly use observations <= t - 1h.
    Missing hours remain NaN so gaps are never bridged as false 1-hour lags.
    """
    required = ["timestamp", "pm2_5", "pm10"] + WEATHER_COLS
    df = historical_df.copy()
    for col in required:
        if col not in df.columns:
            df[col] = np.nan

    df["dt"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("dt").drop_duplicates(subset=["dt"], keep="last")
    total_raw_hours = len(df)

    if df.empty:
        return df.reset_index(drop=True), 0

    # Reindex onto contiguous 1-hour grid so shift(lag) and rolling(window) always mean exact hours
    full_grid = pd.date_range(df["dt"].min(), df["dt"].max(), freq="1h")
    df = df.set_index("dt").reindex(full_grid)
    df.index.name = "dt"
    df = df.reset_index()
    df["timestamp"] = df["dt"].dt.strftime("%Y-%m-%dT%H:%M")

    # Enforce non-negative finite pollutant targets without inventing values
    for p_col in ("pm2_5", "pm10"):
        vals = pd.to_numeric(df[p_col], errors="coerce")
        df[p_col] = vals.where(vals.map(lambda x: math.isfinite(x) and x >= 0.0 if pd.notna(x) else False), np.nan)

    # Strict causal lags (>= 1 hour prior)
    for lag in (1, 3, 6, 24):
        df[f"pm2_5_lag_{lag}"] = df["pm2_5"].shift(lag)
        df[f"pm10_lag_{lag}"] = df["pm10"].shift(lag)

    # Strictly causal rolling means: shifted by 1 hour so target t is never included
    df["pm2_5_roll_6"] = df["pm2_5"].shift(1).rolling(window=6, min_periods=6).mean()
    df["pm2_5_roll_24"] = df["pm2_5"].shift(1).rolling(window=24, min_periods=24).mean()
    df["pm10_roll_6"] = df["pm10"].shift(1).rolling(window=6, min_periods=6).mean()
    df["pm10_roll_24"] = df["pm10"].shift(1).rolling(window=24, min_periods=24).mean()

    # Cyclic calendar features
    df["hour"] = df["dt"].dt.hour.astype(float)
    df["day_of_week"] = df["dt"].dt.dayofweek.astype(float)
    df["hour_sin"] = np.sin(2.0 * np.pi * df["hour"] / 24.0)
    df["hour_cos"] = np.cos(2.0 * np.pi * df["hour"] / 24.0)
    df["weekday_sin"] = np.sin(2.0 * np.pi * df["day_of_week"] / 7.0)
    df["weekday_cos"] = np.cos(2.0 * np.pi * df["day_of_week"] / 7.0)

    # Causal meteorological & dispersion interactions
    df["pm25_lag1_x_humidity"] = df["pm2_5_lag_1"] * df["relative_humidity_2m"]
    df["pm25_lag1_div_wind"] = df["pm2_5_lag_1"] / (df["wind_speed_10m"] + 0.5)
    df["pm10_lag1_div_wind"] = df["pm10_lag_1"] / (df["wind_speed_10m"] + 0.5)
    df["temp_x_humidity"] = df["temperature_2m"] * df["relative_humidity_2m"]
    wind_rad = np.radians(df["wind_direction_10m"])
    df["wind_u_proxy"] = df["wind_speed_10m"] * np.cos(wind_rad)
    df["wind_v_proxy"] = df["wind_speed_10m"] * np.sin(wind_rad)

    clean_df = df.dropna(subset=FEATURE_COLUMNS + ["pm2_5", "pm10"]).reset_index(drop=True)
    return clean_df, total_raw_hours


def _build_single_step_features(
    pm25_history: List[float],
    pm10_history: List[float],
    wx_row: Dict[str, float],
    dt: pd.Timestamp,
) -> np.ndarray:
    """Construct a single causal feature vector for recursive forecasting."""
    pm25_lag_1 = pm25_history[-1]
    pm25_lag_3 = pm25_history[-3]
    pm25_lag_6 = pm25_history[-6]
    pm25_lag_24 = pm25_history[-24]

    pm10_lag_1 = pm10_history[-1]
    pm10_lag_3 = pm10_history[-3]
    pm10_lag_6 = pm10_history[-6]
    pm10_lag_24 = pm10_history[-24]

    pm25_roll_6 = float(np.mean(pm25_history[-6:]))
    pm25_roll_24 = float(np.mean(pm25_history[-24:]))
    pm10_roll_6 = float(np.mean(pm10_history[-6:]))
    pm10_roll_24 = float(np.mean(pm10_history[-24:]))

    hour = float(dt.hour)
    dow = float(dt.dayofweek)
    hour_sin = math.sin(2.0 * math.pi * hour / 24.0)
    hour_cos = math.cos(2.0 * math.pi * hour / 24.0)
    weekday_sin = math.sin(2.0 * math.pi * dow / 7.0)
    weekday_cos = math.cos(2.0 * math.pi * dow / 7.0)

    temp = float(wx_row["temperature_2m"])
    hum = float(wx_row["relative_humidity_2m"])
    wind_spd = float(wx_row["wind_speed_10m"])
    wind_dir = float(wx_row["wind_direction_10m"])
    pressure = float(wx_row["surface_pressure"])

    pm25_lag1_x_humidity = pm25_lag_1 * hum
    pm25_lag1_div_wind = pm25_lag_1 / (wind_spd + 0.5)
    pm10_lag1_div_wind = pm10_lag_1 / (wind_spd + 0.5)
    temp_x_humidity = temp * hum
    wind_rad = math.radians(wind_dir)
    wind_u_proxy = wind_spd * math.cos(wind_rad)
    wind_v_proxy = wind_spd * math.sin(wind_rad)

    values = [
        pm25_lag_1,
        pm25_lag_3,
        pm25_lag_6,
        pm25_lag_24,
        pm10_lag_1,
        pm10_lag_3,
        pm10_lag_6,
        pm10_lag_24,
        pm25_roll_6,
        pm25_roll_24,
        pm10_roll_6,
        pm10_roll_24,
        hour,
        dow,
        hour_sin,
        hour_cos,
        weekday_sin,
        weekday_cos,
        temp,
        hum,
        wind_spd,
        wind_dir,
        pressure,
        pm25_lag1_x_humidity,
        pm25_lag1_div_wind,
        pm10_lag1_div_wind,
        temp_x_humidity,
        wind_u_proxy,
        wind_v_proxy,
    ]
    return np.array(values, dtype=float).reshape(1, -1)


def _instantiate_regressor(use_xgboost: bool) -> Tuple[Any, str, bool]:
    if use_xgboost and XGBOOST_AVAILABLE and XGBRegressor is not None:
        model = XGBRegressor(
            n_estimators=180,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            reg_lambda=2.0,
            random_state=42,
            n_jobs=2,
        )
        return model, "XGBoost Regressor (xgboost)", False

    model = HistGradientBoostingRegressor(
        max_iter=180,
        max_depth=4,
        learning_rate=0.05,
        l2_regularization=1.5,
        random_state=42,
    )
    return model, "HistGradientBoostingRegressor (scikit-learn fallback)", True


def _train_single_target(
    train_df: pd.DataFrame,
    val_df: pd.DataFrame,
    target_col: str,
    use_xgboost: bool,
) -> TrainedTargetResult:
    """Fit tree regressor on training split only, then evaluate 1-step holdout on validation split."""
    X_train = train_df[FEATURE_COLUMNS].to_numpy(dtype=float)
    y_train = train_df[target_col].to_numpy(dtype=float)

    X_val = val_df[FEATURE_COLUMNS].to_numpy(dtype=float)
    y_val = val_df[target_col].to_numpy(dtype=float)

    model, _, is_fallback = _instantiate_regressor(use_xgboost)
    model.fit(X_train, y_train)
    y_pred = np.clip(model.predict(X_val), 0.0, None)

    mae = float(mean_absolute_error(y_val, y_pred))
    rmse = float(math.sqrt(mean_squared_error(y_val, y_pred)))
    r2 = float(r2_score(y_val, y_pred)) if len(y_val) >= 2 and np.var(y_val) > 1e-9 else None

    baseline_col = f"{target_col}_lag_1"
    y_base = val_df[baseline_col].to_numpy(dtype=float)
    baseline_mae = float(mean_absolute_error(y_val, y_base))
    baseline_rmse = float(math.sqrt(mean_squared_error(y_val, y_base)))

    residuals = y_val - y_pred
    resid_std = float(np.std(residuals, ddof=1)) if len(residuals) > 1 else mae

    importance_items: List[Dict[str, Any]] = []
    if not is_fallback and hasattr(model, "feature_importances_"):
        imp_method = "xgboost_gain"
        raw_imp = np.asarray(model.feature_importances_, dtype=float)
    else:
        imp_method = "validation_permutation"
        perm = permutation_importance(model, X_val, y_val, n_repeats=8, random_state=42, n_jobs=1)
        raw_imp = np.maximum(0.0, perm.importances_mean)

    total_imp = float(raw_imp.sum())
    norm_imp = raw_imp / total_imp if total_imp > 0 else raw_imp
    for feat, val in zip(FEATURE_COLUMNS, norm_imp):
        importance_items.append(
            {"feature": feat, "label": FEATURE_LABELS[feat], "importance": round(float(val), 5)}
        )

    importance_items.sort(key=lambda x: x["importance"], reverse=True)

    return TrainedTargetResult(
        target=target_col,
        model=model,
        mae=round(mae, 3),
        rmse=round(rmse, 3),
        r2=round(r2, 4) if r2 is not None else None,
        baseline_mae=round(baseline_mae, 3),
        baseline_rmse=round(baseline_rmse, 3),
        resid_std=resid_std,
        feature_importance_method=imp_method,
        feature_importance=importance_items[:12],
    )


def _rolling_recursive_backtest(
    clean_df: pd.DataFrame,
    split_idx: int,
    pm25_model: Any,
    pm10_model: Any,
    max_horizon: int = 24,
) -> Dict[str, Any]:
    """Evaluate closed-loop recursive multi-step predictions across rolling origins in the validation window."""
    val_len = len(clean_df) - split_idx
    if val_len < 6 or split_idx < 24:
        return {
            "pm25_mae": None,
            "pm25_rmse": None,
            "pm10_mae": None,
            "pm10_rmse": None,
            "max_horizon": 0,
            "pm25_std_by_h": {},
            "pm10_std_by_h": {},
        }

    eff_horizon = min(max_horizon, val_len)
    stride = 6 if val_len >= 24 else 3
    pm25_errs_by_h: Dict[int, List[float]] = {}
    pm10_errs_by_h: Dict[int, List[float]] = {}

    for origin_idx in range(split_idx, len(clean_df) - 3, stride):
        origin_dt = pd.Timestamp(clean_df["dt"].iloc[origin_idx])
        # Build trailing 24h contiguous history immediately preceding origin_idx
        hist_slice = clean_df.iloc[max(0, origin_idx - 24) : origin_idx]
        if len(hist_slice) < 24:
            continue
        # Ensure contiguous 1h steps up to origin_dt - 1h
        expected_prev = origin_dt - pd.Timedelta(hours=1)
        if pd.Timestamp(hist_slice["dt"].iloc[-1]) != expected_prev:
            continue

        pm25_buf = [float(x) for x in hist_slice["pm2_5"].tolist()]
        pm10_buf = [float(x) for x in hist_slice["pm10"].tolist()]

        for h in range(eff_horizon):
            row_idx = origin_idx + h
            if row_idx >= len(clean_df):
                break
            row = clean_df.iloc[row_idx]
            step_dt = pd.Timestamp(row["dt"])
            if step_dt != origin_dt + pd.Timedelta(hours=h):
                break

            wx_row = {col: float(row[col]) for col in WEATHER_COLS}
            X_step = _build_single_step_features(pm25_buf, pm10_buf, wx_row, step_dt)
            p25 = max(0.0, float(pm25_model.predict(X_step)[0]))
            p10 = max(0.0, float(pm10_model.predict(X_step)[0]))
            pm25_buf.append(p25)
            pm10_buf.append(p10)

            horizon_num = h + 1
            pm25_errs_by_h.setdefault(horizon_num, []).append(float(row["pm2_5"]) - p25)
            pm10_errs_by_h.setdefault(horizon_num, []).append(float(row["pm10"]) - p10)

    all_25 = [e for errs in pm25_errs_by_h.values() for e in errs]
    all_10 = [e for errs in pm10_errs_by_h.values() for e in errs]
    if not all_25:
        return {
            "pm25_mae": None,
            "pm25_rmse": None,
            "pm10_mae": None,
            "pm10_rmse": None,
            "max_horizon": 0,
            "pm25_std_by_h": {},
            "pm10_std_by_h": {},
        }

    pm25_std_by_h = {
        h: float(np.sqrt(np.mean(np.square(errs)))) for h, errs in pm25_errs_by_h.items() if errs
    }
    pm10_std_by_h = {
        h: float(np.sqrt(np.mean(np.square(errs)))) for h, errs in pm10_errs_by_h.items() if errs
    }

    return {
        "pm25_mae": round(float(np.mean(np.abs(all_25))), 3),
        "pm25_rmse": round(float(np.sqrt(np.mean(np.square(all_25)))), 3),
        "pm10_mae": round(float(np.mean(np.abs(all_10))), 3),
        "pm10_rmse": round(float(np.sqrt(np.mean(np.square(all_10)))), 3),
        "max_horizon": max(pm25_errs_by_h.keys()),
        "pm25_std_by_h": pm25_std_by_h,
        "pm10_std_by_h": pm10_std_by_h,
    }


def _extract_contiguous_forecast_buffer(
    historical_df: pd.DataFrame,
    first_future_dt: pd.Timestamp,
) -> Optional[Tuple[List[float], List[float]]]:
    """Return trailing 24+ contiguous hourly PM2.5/PM10 values ending exactly at first_future_dt - 1h.

    Returns None if trailing 24 hours contain missing timestamps, NaN, or invalid values,
    preventing silent lag-shift corruption.
    """
    if historical_df.empty:
        return None

    hist = historical_df.copy()
    hist["dt"] = pd.to_datetime(hist["timestamp"])
    hist = hist.sort_values("dt").drop_duplicates(subset=["dt"], keep="last")

    required_end = first_future_dt - pd.Timedelta(hours=1)
    required_start = first_future_dt - pd.Timedelta(hours=24)
    grid = pd.date_range(required_start, required_end, freq="1h")
    aligned = hist.set_index("dt").reindex(grid)

    pm25_vals = aligned["pm2_5"].tolist()
    pm10_vals = aligned["pm10"].tolist()
    if any(not _is_finite_non_neg(v) for v in pm25_vals) or any(
        not _is_finite_non_neg(v) for v in pm10_vals
    ):
        return None

    return [float(v) for v in pm25_vals], [float(v) for v in pm10_vals]


def train_and_forecast_zone(dataset: ZoneDataset, force_fallback: bool = False) -> ZoneMLState:
    """Run full chronological training, multi-step backtesting, and contiguous recursive forecasting."""
    t0 = time.perf_counter()
    zone_id = dataset.zone.id
    data_source = "Open-Meteo Air Quality (CAMS) & Weather Forecast APIs"

    try:
        clean_df, total_raw_hours = build_supervised_features(dataset.historical_df)
    except Exception as exc:
        logger.exception("Feature engineering failed for %s", zone_id)
        return ZoneMLState(
            zone_id=zone_id,
            model_status="training_failed",
            model_type="Unavailable",
            is_fallback_model=False,
            dataset_source_timestamp=dataset.source_timestamp,
            training_timestamp=datetime.now(timezone.utc).isoformat(),
            training_duration_ms=int((time.perf_counter() - t0) * 1000),
            total_raw_hours=len(dataset.historical_df),
            usable_sample_count=0,
            training_sample_count=0,
            validation_sample_count=0,
            training_time_range=None,
            validation_time_range=None,
            forecast_horizon_hours=0,
            data_source=data_source,
            error_message=f"Feature engineering failed ({type(exc).__name__}).",
        )

    usable_n = len(clean_df)
    if usable_n < 60:
        return ZoneMLState(
            zone_id=zone_id,
            model_status="unavailable",
            model_type="Unavailable",
            is_fallback_model=False,
            dataset_source_timestamp=dataset.source_timestamp,
            training_timestamp=datetime.now(timezone.utc).isoformat(),
            training_duration_ms=int((time.perf_counter() - t0) * 1000),
            total_raw_hours=total_raw_hours,
            usable_sample_count=usable_n,
            training_sample_count=0,
            validation_sample_count=0,
            training_time_range=None,
            validation_time_range=None,
            forecast_horizon_hours=0,
            data_source=data_source,
            error_message=(
                f"Insufficient usable contiguous hourly records ({usable_n}) for 80/20 split "
                "(minimum 60 required after 24h lag alignment)."
            ),
        )

    split_idx = int(usable_n * 0.8)
    if split_idx < 48 or (usable_n - split_idx) < 12:
        return ZoneMLState(
            zone_id=zone_id,
            model_status="unavailable",
            model_type="Unavailable",
            is_fallback_model=False,
            dataset_source_timestamp=dataset.source_timestamp,
            training_timestamp=datetime.now(timezone.utc).isoformat(),
            training_duration_ms=int((time.perf_counter() - t0) * 1000),
            total_raw_hours=total_raw_hours,
            usable_sample_count=usable_n,
            training_sample_count=split_idx,
            validation_sample_count=usable_n - split_idx,
            training_time_range=None,
            validation_time_range=None,
            forecast_horizon_hours=0,
            data_source=data_source,
            error_message="Validation window too small for reliable error metrics.",
        )

    train_df = clean_df.iloc[:split_idx].copy()
    val_df = clean_df.iloc[split_idx:].copy()

    train_range = f"{train_df['timestamp'].iloc[0]} → {train_df['timestamp'].iloc[-1]}"
    val_range = f"{val_df['timestamp'].iloc[0]} → {val_df['timestamp'].iloc[-1]}"

    use_xgb = XGBOOST_AVAILABLE and not force_fallback
    _, model_type, is_fallback = _instantiate_regressor(use_xgb)

    try:
        pm25_res = _train_single_target(train_df, val_df, "pm2_5", use_xgb)
        pm10_res = _train_single_target(train_df, val_df, "pm10", use_xgb)
    except Exception as exc:
        logger.warning("Primary training failed for %s: %s", zone_id, exc)
        if use_xgb:
            try:
                _, model_type, is_fallback = _instantiate_regressor(False)
                pm25_res = _train_single_target(train_df, val_df, "pm2_5", False)
                pm10_res = _train_single_target(train_df, val_df, "pm10", False)
            except Exception as fallback_exc:
                logger.exception("Fallback training failed for %s", zone_id)
                return ZoneMLState(
                    zone_id=zone_id,
                    model_status="training_failed",
                    model_type=model_type,
                    is_fallback_model=True,
                    dataset_source_timestamp=dataset.source_timestamp,
                    training_timestamp=datetime.now(timezone.utc).isoformat(),
                    training_duration_ms=int((time.perf_counter() - t0) * 1000),
                    total_raw_hours=total_raw_hours,
                    usable_sample_count=usable_n,
                    training_sample_count=len(train_df),
                    validation_sample_count=len(val_df),
                    training_time_range=train_range,
                    validation_time_range=val_range,
                    forecast_horizon_hours=0,
                    data_source=data_source,
                    error_message=f"Model training failed ({type(fallback_exc).__name__}).",
                )
        else:
            return ZoneMLState(
                zone_id=zone_id,
                model_status="training_failed",
                model_type=model_type,
                is_fallback_model=is_fallback,
                dataset_source_timestamp=dataset.source_timestamp,
                training_timestamp=datetime.now(timezone.utc).isoformat(),
                training_duration_ms=int((time.perf_counter() - t0) * 1000),
                total_raw_hours=total_raw_hours,
                usable_sample_count=usable_n,
                training_sample_count=len(train_df),
                validation_sample_count=len(val_df),
                training_time_range=train_range,
                validation_time_range=val_range,
                forecast_horizon_hours=0,
                data_source=data_source,
                error_message=f"Model training failed ({type(exc).__name__}).",
            )

    backtest = _rolling_recursive_backtest(clean_df, split_idx, pm25_res.model, pm10_res.model, max_horizon=24)

    forecast_points: List[Dict[str, Any]] = []
    forecast_err_note: Optional[str] = None

    future_df = dataset.future_weather_df.copy()
    if not future_df.empty:
        future_df["dt"] = pd.to_datetime(future_df["timestamp"])
        future_df = future_df.sort_values("dt").drop_duplicates(subset=["dt"], keep="last").reset_index(drop=True)
        first_future_dt = pd.Timestamp(future_df["dt"].iloc[0])

        buffers = _extract_contiguous_forecast_buffer(dataset.historical_df, first_future_dt)
        if buffers is None:
            forecast_err_note = (
                "Forecast paused: trailing 24h historical observations contain gaps or missing values "
                "immediately prior to the forecast origin."
            )
        else:
            pm25_buffer, pm10_buffer = buffers
            pm25_std_map: Dict[int, float] = backtest["pm25_std_by_h"]
            pm10_std_map: Dict[int, float] = backtest["pm10_std_by_h"]
            max_bt_h = backtest["max_horizon"]

            expected_dt = first_future_dt
            for step_idx, row in future_df.iterrows():
                step_dt = pd.Timestamp(row["dt"])
                if step_dt != expected_dt:
                    # Halt transparently at missing future weather timestamp gap
                    break
                expected_dt = step_dt + pd.Timedelta(hours=1)

                wx_row: Dict[str, float] = {}
                missing_wx = False
                for col in WEATHER_COLS:
                    val = row.get(col)
                    if val is None or pd.isna(val) or not math.isfinite(float(val)):
                        missing_wx = True
                        break
                    wx_row[col] = float(val)
                if missing_wx:
                    break

                X_step = _build_single_step_features(pm25_buffer, pm10_buffer, wx_row, step_dt)
                pm25_pred = max(0.0, float(pm25_res.model.predict(X_step)[0]))
                pm10_pred = max(0.0, float(pm10_res.model.predict(X_step)[0]))

                pm25_buffer.append(pm25_pred)
                pm10_buffer.append(pm10_pred)

                horizon_h = int(step_idx) + 1
                # Use empirical multi-step validation RMSE at horizon h where available;
                # beyond backtest horizon, scale monotonically from the last observed multi-step RMSE.
                if horizon_h in pm25_std_map:
                    pm25_spread = pm25_std_map[horizon_h]
                elif max_bt_h > 0 and max_bt_h in pm25_std_map:
                    pm25_spread = pm25_std_map[max_bt_h] * math.sqrt(horizon_h / max_bt_h)
                else:
                    pm25_spread = pm25_res.resid_std * math.sqrt(horizon_h)

                if horizon_h in pm10_std_map:
                    pm10_spread = pm10_std_map[horizon_h]
                elif max_bt_h > 0 and max_bt_h in pm10_std_map:
                    pm10_spread = pm10_std_map[max_bt_h] * math.sqrt(horizon_h / max_bt_h)
                else:
                    pm10_spread = pm10_res.resid_std * math.sqrt(horizon_h)

                pm25_margin = 1.28 * pm25_spread
                pm10_margin = 1.28 * pm10_spread

                pm25_24h_mean = float(np.mean(pm25_buffer[-24:]))
                pm10_24h_mean = float(np.mean(pm10_buffer[-24:]))
                proj = calculate_projected_pm_aqi(pm25_24h_mean, pm10_24h_mean)

                forecast_points.append(
                    {
                        "timestamp": step_dt.strftime("%Y-%m-%dT%H:%M"),
                        "horizon_hour": horizon_h,
                        "pm2_5_pred": round(pm25_pred, 2),
                        "pm10_pred": round(pm10_pred, 2),
                        "pm2_5_lower": round(max(0.0, pm25_pred - pm25_margin), 2),
                        "pm2_5_upper": round(pm25_pred + pm25_margin, 2),
                        "pm10_lower": round(max(0.0, pm10_pred - pm10_margin), 2),
                        "pm10_upper": round(pm10_pred + pm10_margin, 2),
                        "projected_pm_aqi": proj[0] if proj else None,
                        "projected_pm_category": proj[1] if proj else None,
                        "temperature_2m": round(wx_row["temperature_2m"], 1),
                        "relative_humidity_2m": round(wx_row["relative_humidity_2m"], 1),
                        "wind_speed_10m": round(wx_row["wind_speed_10m"], 1),
                        "wind_direction_10m": round(wx_row["wind_direction_10m"], 0),
                        "surface_pressure": round(wx_row["surface_pressure"], 1),
                        "is_model_prediction": True,
                    }
                )

    duration_ms = int((time.perf_counter() - t0) * 1000)

    uncertainty_desc = (
        f"Empirical rolling-origin recursive validation RMSE (1–{backtest['max_horizon']}h backtest) × 1.28 "
        "(extrapolated via sqrt(h/h_max) beyond backtest window; assumes NWP weather forecast inputs)."
        if backtest["max_horizon"] > 0
        else "1-step validation residual std × 1.28 × sqrt(horizon_hour) fallback."
    )

    return ZoneMLState(
        zone_id=zone_id,
        model_status="trained",
        model_type=model_type,
        is_fallback_model=is_fallback,
        dataset_source_timestamp=dataset.source_timestamp,
        training_timestamp=datetime.now(timezone.utc).isoformat(),
        training_duration_ms=duration_ms,
        total_raw_hours=total_raw_hours,
        usable_sample_count=usable_n,
        training_sample_count=len(train_df),
        validation_sample_count=len(val_df),
        training_time_range=train_range,
        validation_time_range=val_range,
        forecast_horizon_hours=len(forecast_points),
        data_source=data_source,
        metrics_pm25={
            "target": "PM2.5",
            "validation_scope": "1-hour-ahead (teacher-forced) + rolling recursive backtest",
            "mae": pm25_res.mae,
            "rmse": pm25_res.rmse,
            "r2": pm25_res.r2,
            "baseline_mae": pm25_res.baseline_mae,
            "baseline_rmse": pm25_res.baseline_rmse,
            "recursive_val_mae": backtest["pm25_mae"],
            "recursive_val_rmse": backtest["pm25_rmse"],
            "recursive_horizon_hours": backtest["max_horizon"],
            "feature_importance_method": pm25_res.feature_importance_method,
            "feature_importance": pm25_res.feature_importance,
        },
        metrics_pm10={
            "target": "PM10",
            "validation_scope": "1-hour-ahead (teacher-forced) + rolling recursive backtest",
            "mae": pm10_res.mae,
            "rmse": pm10_res.rmse,
            "r2": pm10_res.r2,
            "baseline_mae": pm10_res.baseline_mae,
            "baseline_rmse": pm10_res.baseline_rmse,
            "recursive_val_mae": backtest["pm10_mae"],
            "recursive_val_rmse": backtest["pm10_rmse"],
            "recursive_horizon_hours": backtest["max_horizon"],
            "feature_importance_method": pm10_res.feature_importance_method,
            "feature_importance": pm10_res.feature_importance,
        },
        forecast_points=forecast_points,
        uncertainty_method=uncertainty_desc,
        error_message=forecast_err_note,
    )


class MLManager:
    """Manages per-zone trained ML state, invalidating automatically when dataset source_timestamp advances."""

    def __init__(self) -> None:
        self._states: Dict[str, ZoneMLState] = {}
        self._loop_locks: WeakKeyDictionary[asyncio.AbstractEventLoop, Dict[str, asyncio.Lock]] = (
            WeakKeyDictionary()
        )

    def _get_lock(self, zone_id: str) -> asyncio.Lock:
        loop = asyncio.get_running_loop()
        locks = self._loop_locks.get(loop)
        if locks is None:
            locks = {}
            self._loop_locks[loop] = locks
        if zone_id not in locks:
            locks[zone_id] = asyncio.Lock()
        return locks[zone_id]

    async def get_or_train(self, dataset: ZoneDataset, force_retrain: bool = False) -> ZoneMLState:
        zone_id = dataset.zone.id
        async with self._get_lock(zone_id):
            existing = self._states.get(zone_id)
            if (
                existing is not None
                and not force_retrain
                and existing.dataset_source_timestamp == dataset.source_timestamp
            ):
                return existing
            state = await asyncio.to_thread(train_and_forecast_zone, dataset)
            self._states[zone_id] = state
            return state


ml_manager = MLManager()
