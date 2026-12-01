"""Dynamic CSV situation report generator with CSV formula-injection neutralization."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any, List, Optional

import pandas as pd

from backend.aqi_engine import AQIResult
from backend.config import DATA_SOURCE_DISCLAIMER
from backend.ml_engine import ZoneMLState
from backend.services.open_meteo import ZoneDataset

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _sanitize_cell(val: Any) -> Any:
    """Neutralize spreadsheet formula triggers on string values without altering numbers."""
    if isinstance(val, (int, float)):
        return val
    if val is None:
        return "unavailable"
    s = str(val)
    if s and s[0] in _FORMULA_PREFIXES:
        return f"'{s}"
    return s


def _write_sanitized_row(writer: Any, row: List[Any]) -> None:
    writer.writerow([_sanitize_cell(cell) for cell in row])


def generate_zone_csv_report(
    dataset: ZoneDataset,
    aqi_result: AQIResult,
    ml_state: Optional[ZoneMLState],
) -> str:
    """Serialize real zone telemetry, CPCB AQI, 24h history, AI forecast, and ML metrics to CSV."""
    output = io.StringIO()
    writer = csv.writer(output)
    zone = dataset.zone
    generated_at = datetime.now(timezone.utc).isoformat()

    _write_sanitized_row(writer, ["SECTION", "KEY", "VALUE"])
    _write_sanitized_row(writer, ["REPORT_META", "report_generated_utc", generated_at])
    _write_sanitized_row(writer, ["REPORT_META", "zone_id", zone.id])
    _write_sanitized_row(writer, ["REPORT_META", "zone_name", zone.name])
    _write_sanitized_row(writer, ["REPORT_META", "latitude", zone.latitude])
    _write_sanitized_row(writer, ["REPORT_META", "longitude", zone.longitude])
    _write_sanitized_row(writer, ["REPORT_META", "data_source", DATA_SOURCE_DISCLAIMER])
    _write_sanitized_row(writer, ["REPORT_META", "source_timestamp", dataset.source_timestamp])
    _write_sanitized_row(writer, ["REPORT_META", "data_status", dataset.data_status])
    _write_sanitized_row(writer, ["REPORT_META", "is_stale_cache", str(dataset.is_stale)])

    co_ug = dataset.current_aq.get("carbon_monoxide")
    co_mg: Any = round(co_ug / 1000.0, 4) if co_ug is not None else "unavailable"
    _write_sanitized_row(writer, ["CURRENT_READINGS", "pm2_5_ug_m3", dataset.current_aq.get("pm2_5") if dataset.current_aq.get("pm2_5") is not None else "unavailable"])
    _write_sanitized_row(writer, ["CURRENT_READINGS", "pm10_ug_m3", dataset.current_aq.get("pm10") if dataset.current_aq.get("pm10") is not None else "unavailable"])
    _write_sanitized_row(writer, ["CURRENT_READINGS", "so2_ug_m3", dataset.current_aq.get("sulphur_dioxide") if dataset.current_aq.get("sulphur_dioxide") is not None else "unavailable"])
    _write_sanitized_row(writer, ["CURRENT_READINGS", "no2_ug_m3", dataset.current_aq.get("nitrogen_dioxide") if dataset.current_aq.get("nitrogen_dioxide") is not None else "unavailable"])
    _write_sanitized_row(writer, ["CURRENT_READINGS", "co_mg_m3", co_mg])
    _write_sanitized_row(writer, ["CURRENT_READINGS", "o3_ug_m3", dataset.current_aq.get("ozone") if dataset.current_aq.get("ozone") is not None else "unavailable"])
    _write_sanitized_row(writer, ["CURRENT_READINGS", "indian_cpcb_aqi", aqi_result.aqi if aqi_result.aqi is not None else "unavailable"])
    _write_sanitized_row(writer, ["CURRENT_READINGS", "aqi_category", aqi_result.category])
    _write_sanitized_row(writer, ["CURRENT_READINGS", "dominant_pollutant", aqi_result.dominant_pollutant or "unavailable"])

    if ml_state and ml_state.model_status == "trained":
        m25 = ml_state.metrics_pm25 or {}
        m10 = ml_state.metrics_pm10 or {}
        _write_sanitized_row(writer, ["ML_MODEL", "model_status", ml_state.model_status])
        _write_sanitized_row(writer, ["ML_MODEL", "model_type", ml_state.model_type])
        _write_sanitized_row(writer, ["ML_MODEL", "training_timestamp", ml_state.training_timestamp or "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "training_sample_count", ml_state.training_sample_count])
        _write_sanitized_row(writer, ["ML_MODEL", "validation_sample_count", ml_state.validation_sample_count])
        _write_sanitized_row(writer, ["ML_MODEL", "pm2_5_mae_1h", m25.get("mae") if m25.get("mae") is not None else "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm2_5_rmse_1h", m25.get("rmse") if m25.get("rmse") is not None else "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm2_5_r2_1h", m25.get("r2") if m25.get("r2") is not None else "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm2_5_recursive_mae", m25.get("recursive_val_mae") if m25.get("recursive_val_mae") is not None else "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm10_mae_1h", m10.get("mae") if m10.get("mae") is not None else "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm10_rmse_1h", m10.get("rmse") if m10.get("rmse") is not None else "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm10_r2_1h", m10.get("r2") if m10.get("r2") is not None else "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm10_recursive_mae", m10.get("recursive_val_mae") if m10.get("recursive_val_mae") is not None else "unavailable"])
    else:
        _write_sanitized_row(writer, ["ML_MODEL", "model_status", ml_state.model_status if ml_state else "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "model_type", ml_state.model_type if ml_state else "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "training_timestamp", "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "training_sample_count", "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "validation_sample_count", "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm2_5_mae_1h", "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm2_5_rmse_1h", "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm2_5_r2_1h", "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm2_5_recursive_mae", "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm10_mae_1h", "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm10_rmse_1h", "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm10_r2_1h", "unavailable"])
        _write_sanitized_row(writer, ["ML_MODEL", "pm10_recursive_mae", "unavailable"])

    writer.writerow([])
    _write_sanitized_row(
        writer,
        [
            "HISTORICAL_24H_TIMESTAMP",
            "pm2_5_ug_m3",
            "pm10_ug_m3",
            "no2_ug_m3",
            "so2_ug_m3",
            "co_mg_m3",
            "o3_ug_m3",
            "temperature_c",
            "humidity_pct",
            "wind_speed_kmh",
            "wind_direction_deg",
        ],
    )
    hist_24 = dataset.historical_df.tail(24)
    for _, row in hist_24.iterrows():
        co_val = row.get("carbon_monoxide")
        _write_sanitized_row(
            writer,
            [
                row.get("timestamp"),
                _fmt(row.get("pm2_5")),
                _fmt(row.get("pm10")),
                _fmt(row.get("nitrogen_dioxide")),
                _fmt(row.get("sulphur_dioxide")),
                round(float(co_val) / 1000.0, 4) if co_val is not None and not pd.isna(co_val) else "unavailable",
                _fmt(row.get("ozone")),
                _fmt(row.get("temperature_2m")),
                _fmt(row.get("relative_humidity_2m")),
                _fmt(row.get("wind_speed_10m")),
                _fmt(row.get("wind_direction_10m")),
            ],
        )

    writer.writerow([])
    _write_sanitized_row(
        writer,
        [
            "AI_FORECAST_TIMESTAMP",
            "horizon_hour",
            "pm2_5_pred_ug_m3",
            "pm10_pred_ug_m3",
            "projected_pm_aqi",
            "projected_pm_category",
            "temperature_c",
            "humidity_pct",
            "wind_speed_kmh",
        ],
    )
    if ml_state and ml_state.forecast_points:
        for pt in ml_state.forecast_points:
            _write_sanitized_row(
                writer,
                [
                    pt.get("timestamp"),
                    pt.get("horizon_hour"),
                    pt.get("pm2_5_pred"),
                    pt.get("pm10_pred"),
                    pt.get("projected_pm_aqi") if pt.get("projected_pm_aqi") is not None else "unavailable",
                    pt.get("projected_pm_category") or "unavailable",
                    pt.get("temperature_2m"),
                    pt.get("relative_humidity_2m"),
                    pt.get("wind_speed_10m"),
                ],
            )
    else:
        _write_sanitized_row(writer, ["unavailable"] * 9)

    return output.getvalue()


def _fmt(v: Any) -> Any:
    if v is None or pd.isna(v):
        return "unavailable"
    return round(float(v), 3)
