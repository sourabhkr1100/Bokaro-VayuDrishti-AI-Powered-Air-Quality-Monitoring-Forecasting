"""Shared route helpers for zone lookup, CPCB AQI calculation, and schema serialization."""

from __future__ import annotations

import math
from dataclasses import asdict
from typing import Any, Dict

import pandas as pd
from fastapi import HTTPException

from backend.aqi_engine import AQIResult, calculate_cpcb_aqi
from backend.config import ZONE_MAP
from backend.ml_engine import MODEL_LIMITATIONS, ZoneMLState
from backend.schemas.models import (
    FreshnessMetadata,
    ModelMetadataResponse,
    SubIndexSchema,
    ZoneInfo,
)
from backend.services.open_meteo import (
    DataUnavailableError,
    ZoneDataset,
    build_freshness_metadata,
    open_meteo_client,
)


def validate_zone_id(zone_id: str) -> None:
    if zone_id not in ZONE_MAP:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown zone '{zone_id}'. Valid zones: {', '.join(ZONE_MAP.keys())}",
        )


async def fetch_dataset_or_503(
    zone_id: str,
    force_refresh: bool = False,
    allow_stale_fallback: bool = True,
) -> ZoneDataset:
    validate_zone_id(zone_id)
    try:
        return await open_meteo_client.get_zone_dataset(
            zone_id,
            force_refresh=force_refresh,
            allow_stale_fallback=allow_stale_fallback,
        )
    except DataUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Live atmospheric data unavailable for '{zone_id}': {exc}",
        ) from exc


def compute_zone_aqi(dataset: ZoneDataset) -> AQIResult:
    """Compute Indian CPCB AQI from contiguous historical hourly series up to current hour."""
    df = dataset.historical_df
    col_map = {
        "pm2_5": "pm2_5",
        "pm10": "pm10",
        "no2": "nitrogen_dioxide",
        "so2": "sulphur_dioxide",
        "co": "carbon_monoxide",
        "o3": "ozone",
    }
    hourly_series: Dict[str, list] = {}
    for aqi_key, df_col in col_map.items():
        if df_col in df.columns:
            hourly_series[aqi_key] = [safe_float(v) for v in df[df_col].tolist()]
        else:
            hourly_series[aqi_key] = []

    current_map = {
        aqi_key: dataset.current_aq.get(df_col)
        for aqi_key, df_col in col_map.items()
    }
    return calculate_cpcb_aqi(hourly_series, current_values=current_map, co_in_ug_m3=True)


def serialize_zone(zone_id: str) -> ZoneInfo:
    z = ZONE_MAP[zone_id]
    return ZoneInfo(
        id=z.id,
        name=z.name,
        name_hi=z.name_hi,
        subtitle=z.subtitle,
        subtitle_hi=z.subtitle_hi,
        zone_type=z.zone_type,
        latitude=z.latitude,
        longitude=z.longitude,
        is_industrial_focus=z.is_industrial_focus,
    )


def serialize_freshness(dataset: ZoneDataset) -> FreshnessMetadata:
    return FreshnessMetadata(**build_freshness_metadata(dataset))


def serialize_sub_indices(aqi_res: AQIResult) -> Dict[str, SubIndexSchema]:
    return {k: SubIndexSchema(**asdict(v)) for k, v in aqi_res.sub_indices.items()}


def serialize_model_metadata(ml_state: ZoneMLState) -> ModelMetadataResponse:
    return ModelMetadataResponse(
        zone_id=ml_state.zone_id,
        model_status=ml_state.model_status,
        model_type=ml_state.model_type,
        is_fallback_model=ml_state.is_fallback_model,
        dataset_source_timestamp=ml_state.dataset_source_timestamp,
        training_timestamp=ml_state.training_timestamp,
        training_duration_ms=ml_state.training_duration_ms,
        total_raw_hours=ml_state.total_raw_hours,
        usable_sample_count=ml_state.usable_sample_count,
        training_sample_count=ml_state.training_sample_count,
        validation_sample_count=ml_state.validation_sample_count,
        training_time_range=ml_state.training_time_range,
        validation_time_range=ml_state.validation_time_range,
        forecast_horizon_hours=ml_state.forecast_horizon_hours,
        data_source=ml_state.data_source,
        metrics_pm25=ml_state.metrics_pm25,
        metrics_pm10=ml_state.metrics_pm10,
        limitations=MODEL_LIMITATIONS,
        error_message=ml_state.error_message,
    )


def safe_float(val: Any) -> Any:
    if val is None or isinstance(val, bool) or pd.isna(val):
        return None
    f = float(val)
    if not math.isfinite(f):
        return None
    return round(f, 3)
