"""Intelligence endpoints: ML forecast, model metadata, live retraining, advisory, and CSV export."""

from __future__ import annotations

from typing import Dict

from fastapi import APIRouter, Query
from fastapi.responses import Response

from backend.api.routes.helpers import (
    compute_zone_aqi,
    fetch_dataset_or_503,
    serialize_freshness,
    serialize_model_metadata,
)
from backend.aqi_engine import AQIResult
from backend.config import ZONES
from backend.ml_engine import ZoneMLState, ml_manager
from backend.schemas.models import (
    AdvisoryItem,
    AdvisoryResponse,
    ForecastPoint,
    ForecastResponse,
    IndustrialZoneIntelligence,
    ModelMetadataResponse,
)
from backend.services.advisory_engine import build_industrial_intelligence, generate_advisories
from backend.services.open_meteo import ZoneDataset, open_meteo_client
from backend.services.report_service import generate_zone_csv_report

router = APIRouter(prefix="/api", tags=["AI & Intelligence"])


@router.get("/forecast/{zone_id}", response_model=ForecastResponse)
async def get_zone_forecast(zone_id: str, refresh: bool = Query(False)) -> ForecastResponse:
    ds = await fetch_dataset_or_503(zone_id, force_refresh=refresh)
    ml_state = await ml_manager.get_or_train(ds, force_retrain=False)
    return ForecastResponse(
        zone_id=ds.zone.id,
        uncertainty_method=ml_state.uncertainty_method,
        forecast_horizon_hours=ml_state.forecast_horizon_hours,
        points=[ForecastPoint(**p) for p in ml_state.forecast_points],
        model=serialize_model_metadata(ml_state),
        freshness=serialize_freshness(ds),
    )


@router.get("/model/{zone_id}", response_model=ModelMetadataResponse)
async def get_zone_model(zone_id: str, refresh: bool = Query(False)) -> ModelMetadataResponse:
    ds = await fetch_dataset_or_503(zone_id, force_refresh=refresh)
    ml_state = await ml_manager.get_or_train(ds, force_retrain=False)
    return serialize_model_metadata(ml_state)


@router.post("/train/{zone_id}", response_model=ForecastResponse)
async def retrain_zone_model_live(zone_id: str) -> ForecastResponse:
    """Force fresh Open-Meteo fetch (no stale fallback), feature rebuild, chronological split, and retrain."""
    ds = await fetch_dataset_or_503(zone_id, force_refresh=True, allow_stale_fallback=False)
    ml_state = await ml_manager.get_or_train(ds, force_retrain=True)
    return ForecastResponse(
        zone_id=ds.zone.id,
        uncertainty_method=ml_state.uncertainty_method,
        forecast_horizon_hours=ml_state.forecast_horizon_hours,
        points=[ForecastPoint(**p) for p in ml_state.forecast_points],
        model=serialize_model_metadata(ml_state),
        freshness=serialize_freshness(ds),
    )


@router.get("/advisory/{zone_id}", response_model=AdvisoryResponse)
async def get_zone_advisory(zone_id: str, refresh: bool = Query(False)) -> AdvisoryResponse:
    ds = await fetch_dataset_or_503(zone_id, force_refresh=refresh)
    aqi_res = compute_zone_aqi(ds)
    ml_state = await ml_manager.get_or_train(ds, force_retrain=False)

    adv_payload = generate_advisories(ds, aqi_res, ml_state)

    all_datasets, _ = await open_meteo_client.get_all_zones_datasets(force_refresh=False)
    zone_datasets: Dict[str, ZoneDataset] = {}
    zone_aqi: Dict[str, AQIResult] = {}
    zone_ml: Dict[str, ZoneMLState] = {}

    for z in ZONES:
        if not z.is_industrial_focus:
            continue
        zds = all_datasets.get(z.id)
        if zds is not None:
            zone_datasets[z.id] = zds
            zone_aqi[z.id] = compute_zone_aqi(zds)
            zone_ml[z.id] = await ml_manager.get_or_train(zds, force_retrain=False)

    industrial_intel = build_industrial_intelligence(zone_datasets, zone_aqi, zone_ml)

    return AdvisoryResponse(
        zone_id=adv_payload["zone_id"],
        zone_name=adv_payload["zone_name"],
        generated_at=adv_payload["generated_at"],
        current_aqi=adv_payload["current_aqi"],
        current_category=adv_payload["current_category"],
        forecast_peak_pm25=adv_payload["forecast_peak_pm25"],
        forecast_peak_pm10=adv_payload["forecast_peak_pm10"],
        forecast_peak_time=adv_payload["forecast_peak_time"],
        forecast_peak_projected_aqi=adv_payload["forecast_peak_projected_aqi"],
        advisories=[AdvisoryItem(**a) for a in adv_payload["advisories"]],
        industrial_intelligence=[IndustrialZoneIntelligence(**i) for i in industrial_intel],
        freshness=serialize_freshness(ds),
    )


@router.get("/report/{zone_id}")
async def download_zone_report(zone_id: str, refresh: bool = Query(False)) -> Response:
    ds = await fetch_dataset_or_503(zone_id, force_refresh=refresh)
    aqi_res = compute_zone_aqi(ds)
    ml_state = await ml_manager.get_or_train(ds, force_retrain=False)
    csv_text = generate_zone_csv_report(ds, aqi_res, ml_state)
    filename = f"bokaro_vayudristi_{zone_id}_situation_report.csv"
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
