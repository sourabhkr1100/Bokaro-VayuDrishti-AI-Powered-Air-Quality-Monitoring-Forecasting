"""Pydantic response schemas for Bokaro VayuDrishti API."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ZoneInfo(BaseModel):
    id: str
    name: str
    name_hi: str
    subtitle: str
    subtitle_hi: str
    zone_type: str
    latitude: float
    longitude: float
    is_industrial_focus: bool


class FreshnessMetadata(BaseModel):
    data_status: str  # "live", "cached", "stale_cache", "unavailable"
    is_stale: bool
    source: str
    source_timestamp: Optional[str] = None
    fetched_at: Optional[str] = None
    cache_age_seconds: Optional[int] = None
    disclaimer: str
    disclaimer_hi: str
    error_detail: Optional[str] = None


class SubIndexSchema(BaseModel):
    pollutant: str
    display_name: str
    unit: str
    averaging_hours: int
    valid_hours: int
    required_hours: int
    current_value: Optional[float] = None
    averaged_concentration: Optional[float] = None
    sub_index: Optional[int] = None
    status: str
    out_of_range: bool = False
    category: Optional[str] = None
    category_hi: Optional[str] = None
    color: Optional[str] = None
    standard_limit: float
    note: Optional[str] = None


class AQIResponse(BaseModel):
    zone_id: str
    zone_name: str
    aqi: Optional[int] = None
    status: str
    category: str
    category_hi: str
    color: str
    health_impact: str
    health_impact_hi: str
    dominant_pollutant: Optional[str] = None
    valid_pollutants: List[str] = Field(default_factory=list)
    sub_indices: Dict[str, SubIndexSchema] = Field(default_factory=dict)
    unavailable_reason: Optional[str] = None
    methodology: str
    european_aqi_reference: Optional[float] = None
    freshness: FreshnessMetadata


class WeatherResponse(BaseModel):
    zone_id: str
    timestamp: Optional[str] = None
    temperature_2m: Optional[float] = None
    relative_humidity_2m: Optional[float] = None
    wind_speed_10m: Optional[float] = None
    wind_direction_10m: Optional[float] = None
    surface_pressure: Optional[float] = None
    units: Dict[str, str] = Field(default_factory=dict)
    freshness: FreshnessMetadata


class HistoricalPoint(BaseModel):
    timestamp: str
    pm2_5: Optional[float] = None
    pm10: Optional[float] = None
    no2: Optional[float] = None
    so2: Optional[float] = None
    co_mg_m3: Optional[float] = None
    o3: Optional[float] = None
    temperature_2m: Optional[float] = None
    relative_humidity_2m: Optional[float] = None
    wind_speed_10m: Optional[float] = None
    wind_direction_10m: Optional[float] = None
    surface_pressure: Optional[float] = None


class HistoryResponse(BaseModel):
    zone_id: str
    hours_returned: int
    points: List[HistoricalPoint]
    freshness: FreshnessMetadata


class ForecastPoint(BaseModel):
    timestamp: str
    horizon_hour: int
    pm2_5_pred: Optional[float] = None
    pm10_pred: Optional[float] = None
    pm2_5_lower: Optional[float] = None
    pm2_5_upper: Optional[float] = None
    pm10_lower: Optional[float] = None
    pm10_upper: Optional[float] = None
    projected_pm_aqi: Optional[int] = None
    projected_pm_category: Optional[str] = None
    temperature_2m: Optional[float] = None
    relative_humidity_2m: Optional[float] = None
    wind_speed_10m: Optional[float] = None
    wind_direction_10m: Optional[float] = None
    surface_pressure: Optional[float] = None
    is_model_prediction: bool = True


class FeatureImportanceItem(BaseModel):
    feature: str
    label: str
    importance: float


class TargetMetrics(BaseModel):
    target: str
    validation_scope: str = "1-hour-ahead (teacher-forced holdout)"
    mae: Optional[float] = None
    rmse: Optional[float] = None
    r2: Optional[float] = None
    baseline_mae: Optional[float] = None
    baseline_rmse: Optional[float] = None
    recursive_val_mae: Optional[float] = None
    recursive_val_rmse: Optional[float] = None
    recursive_horizon_hours: int = 0
    feature_importance_method: str = "xgboost_gain"
    feature_importance: List[FeatureImportanceItem] = Field(default_factory=list)


class ModelMetadataResponse(BaseModel):
    zone_id: str
    model_status: str  # "trained", "unavailable", "training_failed"
    model_type: str
    is_fallback_model: bool = False
    dataset_source_timestamp: Optional[str] = None
    training_timestamp: Optional[str] = None
    training_duration_ms: Optional[int] = None
    total_raw_hours: int = 0
    usable_sample_count: int = 0
    training_sample_count: int = 0
    validation_sample_count: int = 0
    training_time_range: Optional[str] = None
    validation_time_range: Optional[str] = None
    forecast_horizon_hours: int = 0
    data_source: str
    metrics_pm25: Optional[TargetMetrics] = None
    metrics_pm10: Optional[TargetMetrics] = None
    limitations: List[str] = Field(default_factory=list)
    error_message: Optional[str] = None


class ForecastResponse(BaseModel):
    zone_id: str
    prediction_label: str = "AI Model Prediction (Not an Official Measurement)"
    uncertainty_method: Optional[str] = None
    forecast_horizon_hours: int
    points: List[ForecastPoint]
    model: ModelMetadataResponse
    freshness: FreshnessMetadata


class ZoneOverviewCard(BaseModel):
    zone: ZoneInfo
    aqi: Optional[int] = None
    aqi_status: str
    category: str
    category_hi: str
    color: str
    dominant_pollutant: Optional[str] = None
    pm2_5_current: Optional[float] = None
    pm10_current: Optional[float] = None
    wind_speed_10m: Optional[float] = None
    wind_direction_10m: Optional[float] = None
    temperature_2m: Optional[float] = None
    relative_humidity_2m: Optional[float] = None
    freshness: FreshnessMetadata


class DistrictOverviewResponse(BaseModel):
    district: str = "Bokaro, Jharkhand"
    district_aqi: Optional[int] = None
    district_category: str
    district_category_hi: str
    district_color: str
    aggregation_method: str
    valid_zone_count: int
    total_zone_count: int
    dominant_pollutant: Optional[str] = None
    last_updated: Optional[str] = None
    zones: List[ZoneOverviewCard]


class IndustrialZoneIntelligence(BaseModel):
    zone: ZoneInfo
    observed_data: Dict[str, Any]
    model_forecast_summary: Dict[str, Any]
    interpretation: str
    interpretation_hi: str
    unverified_attribution_notice: str
    unverified_attribution_notice_hi: str
    monitoring_priority: str
    monitoring_priority_hi: str


class AdvisoryItem(BaseModel):
    id: str
    severity: str  # "normal", "elevated", "high", "unavailable"
    title: str
    title_hi: str
    action: str
    action_hi: str
    trigger_reason: str
    trigger_reason_hi: str


class AdvisoryResponse(BaseModel):
    zone_id: str
    zone_name: str
    generated_at: str
    disclaimer: str = "AI-Assisted Environmental Decision Support — Not an Official Government Order"
    disclaimer_hi: str = "AI-सहायता प्राप्त पर्यावरण निर्णय सहायता — यह कोई आधिकारिक सरकारी आदेश नहीं है"
    current_aqi: Optional[int] = None
    current_category: str
    forecast_peak_pm25: Optional[float] = None
    forecast_peak_pm10: Optional[float] = None
    forecast_peak_time: Optional[str] = None
    forecast_peak_projected_aqi: Optional[int] = None
    advisories: List[AdvisoryItem]
    industrial_intelligence: List[IndustrialZoneIntelligence] = Field(default_factory=list)
    freshness: FreshnessMetadata


class HealthResponse(BaseModel):
    status: str
    timestamp: str
    xgboost_available: bool
    ml_backend: str
    open_meteo_air_quality_url: str
    open_meteo_weather_url: str
    zones_configured: int
    cached_zones: int
    zone_freshness: Dict[str, str]
