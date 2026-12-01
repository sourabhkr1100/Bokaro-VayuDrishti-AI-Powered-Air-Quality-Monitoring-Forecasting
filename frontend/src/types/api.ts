export type Language = "en" | "hi";

export interface ZoneInfo {
  id: string;
  name: string;
  name_hi: string;
  subtitle: string;
  subtitle_hi: string;
  zone_type: string;
  latitude: number;
  longitude: number;
  is_industrial_focus: boolean;
}

export interface FreshnessMetadata {
  data_status: "live" | "cached" | "stale_cache" | "unavailable";
  is_stale: boolean;
  source: string;
  source_timestamp: string | null;
  fetched_at: string | null;
  cache_age_seconds: number | null;
  disclaimer: string;
  disclaimer_hi: string;
  error_detail: string | null;
}

export interface SubIndexSchema {
  pollutant: string;
  display_name: string;
  unit: string;
  averaging_hours: number;
  valid_hours: number;
  required_hours: number;
  current_value: number | null;
  averaged_concentration: number | null;
  sub_index: number | null;
  status: string;
  out_of_range: boolean;
  category: string | null;
  category_hi: string | null;
  color: string | null;
  standard_limit: number;
  note: string | null;
}

export interface AQIResponse {
  zone_id: string;
  zone_name: string;
  aqi: number | null;
  status: string;
  category: string;
  category_hi: string;
  color: string;
  health_impact: string;
  health_impact_hi: string;
  dominant_pollutant: string | null;
  valid_pollutants: string[];
  sub_indices: Record<string, SubIndexSchema>;
  unavailable_reason: string | null;
  methodology: string;
  european_aqi_reference: number | null;
  freshness: FreshnessMetadata;
}

export interface WeatherResponse {
  zone_id: string;
  timestamp: string | null;
  temperature_2m: number | null;
  relative_humidity_2m: number | null;
  wind_speed_10m: number | null;
  wind_direction_10m: number | null;
  surface_pressure: number | null;
  units: Record<string, string>;
  freshness: FreshnessMetadata;
}

export interface HistoricalPoint {
  timestamp: string;
  pm2_5: number | null;
  pm10: number | null;
  no2: number | null;
  so2: number | null;
  co_mg_m3: number | null;
  o3: number | null;
  temperature_2m: number | null;
  relative_humidity_2m: number | null;
  wind_speed_10m: number | null;
  wind_direction_10m: number | null;
  surface_pressure: number | null;
}

export interface HistoryResponse {
  zone_id: string;
  hours_returned: number;
  points: HistoricalPoint[];
  freshness: FreshnessMetadata;
}

export interface ForecastPoint {
  timestamp: string;
  horizon_hour: number;
  pm2_5_pred: number | null;
  pm10_pred: number | null;
  pm2_5_lower: number | null;
  pm2_5_upper: number | null;
  pm10_lower: number | null;
  pm10_upper: number | null;
  projected_pm_aqi: number | null;
  projected_pm_category: string | null;
  temperature_2m: number | null;
  relative_humidity_2m: number | null;
  wind_speed_10m: number | null;
  wind_direction_10m: number | null;
  surface_pressure: number | null;
  is_model_prediction: boolean;
}

export interface FeatureImportanceItem {
  feature: string;
  label: string;
  importance: number;
}

export interface TargetMetrics {
  target: string;
  validation_scope?: string;
  mae: number | null;
  rmse: number | null;
  r2: number | null;
  baseline_mae: number | null;
  baseline_rmse: number | null;
  recursive_val_mae?: number | null;
  recursive_val_rmse?: number | null;
  recursive_horizon_hours?: number;
  feature_importance_method?: string;
  feature_importance: FeatureImportanceItem[];
}

export interface ModelMetadataResponse {
  zone_id: string;
  model_status: string;
  model_type: string;
  is_fallback_model: boolean;
  dataset_source_timestamp?: string | null;
  training_timestamp: string | null;
  training_duration_ms: number | null;
  total_raw_hours: number;
  usable_sample_count: number;
  training_sample_count: number;
  validation_sample_count: number;
  training_time_range: string | null;
  validation_time_range: string | null;
  forecast_horizon_hours: number;
  data_source: string;
  metrics_pm25: TargetMetrics | null;
  metrics_pm10: TargetMetrics | null;
  limitations: string[];
  error_message: string | null;
}

export interface ForecastResponse {
  zone_id: string;
  prediction_label: string;
  uncertainty_method: string | null;
  forecast_horizon_hours: number;
  points: ForecastPoint[];
  model: ModelMetadataResponse;
  freshness: FreshnessMetadata;
}

export interface ZoneOverviewCard {
  zone: ZoneInfo;
  aqi: number | null;
  aqi_status: string;
  category: string;
  category_hi: string;
  color: string;
  dominant_pollutant: string | null;
  pm2_5_current: number | null;
  pm10_current: number | null;
  wind_speed_10m: number | null;
  wind_direction_10m: number | null;
  temperature_2m: number | null;
  relative_humidity_2m: number | null;
  freshness: FreshnessMetadata;
}

export interface DistrictOverviewResponse {
  district: string;
  district_aqi: number | null;
  district_category: string;
  district_category_hi: string;
  district_color: string;
  aggregation_method: string;
  valid_zone_count: number;
  total_zone_count: number;
  dominant_pollutant: string | null;
  last_updated: string | null;
  zones: ZoneOverviewCard[];
}

export interface IndustrialZoneIntelligence {
  zone: ZoneInfo;
  observed_data: {
    source_timestamp: string;
    aqi: number | null;
    aqi_category: string;
    pm2_5_ug_m3: number | null;
    pm10_ug_m3: number | null;
    so2_ug_m3: number | null;
    no2_ug_m3: number | null;
    co_mg_m3: number | null;
    wind_speed_kmh: number | null;
    wind_direction_deg: number | null;
    wind_compass: string;
    temperature_c: number | null;
    humidity_pct: number | null;
  };
  model_forecast_summary: {
    model_status: string;
    horizon_hours: number;
    peak_pm2_5_pred: number | null;
    peak_pm10_pred: number | null;
    peak_timestamp: string | null;
  };
  interpretation: string;
  interpretation_hi: string;
  unverified_attribution_notice: string;
  unverified_attribution_notice_hi: string;
  monitoring_priority: string;
  monitoring_priority_hi: string;
}

export interface AdvisoryItem {
  id: string;
  severity: "normal" | "elevated" | "high" | "unavailable";
  title: string;
  title_hi: string;
  action: string;
  action_hi: string;
  trigger_reason: string;
  trigger_reason_hi: string;
}

export interface AdvisoryResponse {
  zone_id: string;
  zone_name: string;
  generated_at: string;
  disclaimer: string;
  disclaimer_hi: string;
  current_aqi: number | null;
  current_category: string;
  forecast_peak_pm25: number | null;
  forecast_peak_pm10: number | null;
  forecast_peak_time: string | null;
  forecast_peak_projected_aqi: number | null;
  advisories: AdvisoryItem[];
  industrial_intelligence: IndustrialZoneIntelligence[];
  freshness: FreshnessMetadata;
}
