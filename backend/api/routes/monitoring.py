"""Monitoring endpoints: health, zones, district overview, air-quality, weather, and history."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Query

from backend.api.routes.helpers import (
    compute_zone_aqi,
    fetch_dataset_or_503,
    safe_float,
    serialize_freshness,
    serialize_sub_indices,
    serialize_zone,
)
from backend.aqi_engine import get_category
from backend.config import (
    DATA_SOURCE_DISCLAIMER,
    DATA_SOURCE_DISCLAIMER_HI,
    OPEN_METEO_AIR_QUALITY_URL,
    OPEN_METEO_WEATHER_URL,
    ZONES,
)
from backend.ml_engine import XGBOOST_AVAILABLE
from backend.schemas.models import (
    AQIResponse,
    DistrictOverviewResponse,
    FreshnessMetadata,
    HealthResponse,
    HistoricalPoint,
    HistoryResponse,
    WeatherResponse,
    ZoneInfo,
    ZoneOverviewCard,
)
from backend.services.open_meteo import open_meteo_client

router = APIRouter(prefix="/api", tags=["Monitoring"])


@router.get("/health", response_model=HealthResponse)
async def get_health() -> HealthResponse:
    summary = open_meteo_client.get_cache_summary()
    cached_count = sum(1 for v in summary.values() if v.startswith("fresh") or v.startswith("stale"))
    return HealthResponse(
        status="ok",
        timestamp=datetime.now(timezone.utc).isoformat(),
        xgboost_available=XGBOOST_AVAILABLE,
        ml_backend="XGBoost Regressor" if XGBOOST_AVAILABLE else "HistGradientBoostingRegressor (fallback)",
        open_meteo_air_quality_url=OPEN_METEO_AIR_QUALITY_URL,
        open_meteo_weather_url=OPEN_METEO_WEATHER_URL,
        zones_configured=len(ZONES),
        cached_zones=cached_count,
        zone_freshness=summary,
    )


@router.get("/zones", response_model=List[ZoneInfo])
async def get_zones() -> List[ZoneInfo]:
    return [serialize_zone(z.id) for z in ZONES]


@router.get("/overview", response_model=DistrictOverviewResponse)
async def get_district_overview(refresh: bool = Query(False)) -> DistrictOverviewResponse:
    datasets, errors = await open_meteo_client.get_all_zones_datasets(force_refresh=refresh)

    zone_cards: List[ZoneOverviewCard] = []
    valid_aqis: List[int] = []
    dominant_counts: Counter[str] = Counter()
    latest_timestamp: Optional[str] = None

    for z in ZONES:
        ds = datasets.get(z.id)
        if ds is None:
            zone_cards.append(
                ZoneOverviewCard(
                    zone=serialize_zone(z.id),
                    aqi=None,
                    aqi_status="unavailable",
                    category="Unavailable",
                    category_hi="अनुपलब्ध",
                    color="#555B54",
                    dominant_pollutant=None,
                    freshness=FreshnessMetadata(
                        data_status="unavailable",
                        is_stale=False,
                        source="Open-Meteo Air Quality (CAMS) & Weather Forecast APIs",
                        disclaimer=DATA_SOURCE_DISCLAIMER,
                        disclaimer_hi=DATA_SOURCE_DISCLAIMER_HI,
                        error_detail=errors.get(z.id, "Data source unreachable"),
                    ),
                )
            )
            continue

        aqi_res = compute_zone_aqi(ds)
        if aqi_res.status == "valid" and aqi_res.aqi is not None:
            valid_aqis.append(aqi_res.aqi)
            if aqi_res.dominant_pollutant:
                dominant_counts[aqi_res.dominant_pollutant] += 1

        if latest_timestamp is None or ds.source_timestamp > latest_timestamp:
            latest_timestamp = ds.source_timestamp

        zone_cards.append(
            ZoneOverviewCard(
                zone=serialize_zone(z.id),
                aqi=aqi_res.aqi,
                aqi_status=aqi_res.status,
                category=aqi_res.category,
                category_hi=aqi_res.category_hi,
                color=aqi_res.color,
                dominant_pollutant=aqi_res.dominant_pollutant,
                pm2_5_current=ds.current_aq.get("pm2_5"),
                pm10_current=ds.current_aq.get("pm10"),
                wind_speed_10m=ds.current_wx.get("wind_speed_10m"),
                wind_direction_10m=ds.current_wx.get("wind_direction_10m"),
                temperature_2m=ds.current_wx.get("temperature_2m"),
                relative_humidity_2m=ds.current_wx.get("relative_humidity_2m"),
                freshness=serialize_freshness(ds),
            )
        )

    if valid_aqis:
        district_aqi = int(round(sum(valid_aqis) / len(valid_aqis)))
        cat = get_category(district_aqi)
        dist_cat = cat.name
        dist_cat_hi = cat.name_hi
        dist_color = cat.color
        dom_pollutant = dominant_counts.most_common(1)[0][0] if dominant_counts else None
    else:
        district_aqi = None
        dist_cat = "Unavailable"
        dist_cat_hi = "अनुपलब्ध"
        dist_color = "#555B54"
        dom_pollutant = None

    return DistrictOverviewResponse(
        district="Bokaro, Jharkhand",
        district_aqi=district_aqi,
        district_category=dist_cat,
        district_category_hi=dist_cat_hi,
        district_color=dist_color,
        aggregation_method=(
            f"Arithmetic mean of {len(valid_aqis)} valid zone CPCB AQI readings "
            f"(out of {len(ZONES)} configured Bokaro zones)."
        ),
        valid_zone_count=len(valid_aqis),
        total_zone_count=len(ZONES),
        dominant_pollutant=dom_pollutant,
        last_updated=latest_timestamp,
        zones=zone_cards,
    )


@router.get("/air-quality/{zone_id}", response_model=AQIResponse)
async def get_zone_air_quality(zone_id: str, refresh: bool = Query(False)) -> AQIResponse:
    ds = await fetch_dataset_or_503(zone_id, force_refresh=refresh)
    aqi_res = compute_zone_aqi(ds)
    return AQIResponse(
        zone_id=ds.zone.id,
        zone_name=ds.zone.name,
        aqi=aqi_res.aqi,
        status=aqi_res.status,
        category=aqi_res.category,
        category_hi=aqi_res.category_hi,
        color=aqi_res.color,
        health_impact=aqi_res.health_impact,
        health_impact_hi=aqi_res.health_impact_hi,
        dominant_pollutant=aqi_res.dominant_pollutant,
        valid_pollutants=aqi_res.valid_pollutants,
        sub_indices=serialize_sub_indices(aqi_res),
        unavailable_reason=aqi_res.unavailable_reason,
        methodology=aqi_res.methodology,
        european_aqi_reference=ds.current_aq.get("european_aqi"),
        freshness=serialize_freshness(ds),
    )


@router.get("/weather/{zone_id}", response_model=WeatherResponse)
async def get_zone_weather(zone_id: str, refresh: bool = Query(False)) -> WeatherResponse:
    ds = await fetch_dataset_or_503(zone_id, force_refresh=refresh)
    return WeatherResponse(
        zone_id=ds.zone.id,
        timestamp=ds.source_timestamp,
        temperature_2m=ds.current_wx.get("temperature_2m"),
        relative_humidity_2m=ds.current_wx.get("relative_humidity_2m"),
        wind_speed_10m=ds.current_wx.get("wind_speed_10m"),
        wind_direction_10m=ds.current_wx.get("wind_direction_10m"),
        surface_pressure=ds.current_wx.get("surface_pressure"),
        units=ds.wx_units,
        freshness=serialize_freshness(ds),
    )


@router.get("/history/{zone_id}", response_model=HistoryResponse)
async def get_zone_history(
    zone_id: str,
    hours: int = Query(24, ge=1, le=336),
    refresh: bool = Query(False),
) -> HistoryResponse:
    ds = await fetch_dataset_or_503(zone_id, force_refresh=refresh)
    tail_df = ds.historical_df.tail(hours)
    points: List[HistoricalPoint] = []
    for _, row in tail_df.iterrows():
        co_ug = safe_float(row.get("carbon_monoxide"))
        co_mg = round(co_ug / 1000.0, 4) if co_ug is not None else None
        points.append(
            HistoricalPoint(
                timestamp=str(row.get("timestamp")),
                pm2_5=safe_float(row.get("pm2_5")),
                pm10=safe_float(row.get("pm10")),
                no2=safe_float(row.get("nitrogen_dioxide")),
                so2=safe_float(row.get("sulphur_dioxide")),
                co_mg_m3=co_mg,
                o3=safe_float(row.get("ozone")),
                temperature_2m=safe_float(row.get("temperature_2m")),
                relative_humidity_2m=safe_float(row.get("relative_humidity_2m")),
                wind_speed_10m=safe_float(row.get("wind_speed_10m")),
                wind_direction_10m=safe_float(row.get("wind_direction_10m")),
                surface_pressure=safe_float(row.get("surface_pressure")),
            )
        )

    return HistoryResponse(
        zone_id=ds.zone.id,
        hours_returned=len(points),
        points=points,
        freshness=serialize_freshness(ds),
    )
