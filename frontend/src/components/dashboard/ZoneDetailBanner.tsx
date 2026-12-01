import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertTriangle, CheckCircle2, CloudRainWind, Droplets, Gauge, Thermometer } from "lucide-react";
import { TRANSLATIONS } from "../../locales/translations";
import type { RetrainFeedback } from "../../hooks/useDashboardData";
import type { AQIResponse, ForecastResponse, Language, WeatherResponse, ZoneInfo } from "../../types/api";
import { formatCompassDirection } from "../../utils/formatters";

interface ZoneDetailBannerProps {
  lang: Language;
  selectedZone: ZoneInfo | null;
  airQuality: AQIResponse | null;
  weather: WeatherResponse | null;
  forecast: ForecastResponse | null;
  isLoadingZone: boolean;
  isLoadingForecast: boolean;
  zoneError: string | null;
  forecastError: string | null;
  retrainFeedback: RetrainFeedback;
  onOpenAiDrawer: () => void;
}

export function ZoneDetailBanner({
  lang,
  selectedZone,
  airQuality,
  weather,
  forecast,
  isLoadingZone,
  isLoadingForecast,
  zoneError,
  forecastError,
  retrainFeedback,
  onOpenAiDrawer,
}: ZoneDetailBannerProps) {
  const t = TRANSLATIONS[lang];
  const topFeatures = (forecast?.model.metrics_pm25?.feature_importance ?? [])
    .slice(0, 6)
    .map((f) => ({
      name: f.label,
      pct: Number((f.importance * 100).toFixed(1)),
    }));

  const zoneTitle = selectedZone
    ? lang === "hi"
      ? selectedZone.name_hi
      : selectedZone.name
    : airQuality?.zone_name ?? "—";

  const tempUnit = weather?.units?.temperature_2m || "°C";
  const humUnit = weather?.units?.relative_humidity_2m || "%";
  const windUnit = weather?.units?.wind_speed_10m || "km/h";
  const pressUnit = weather?.units?.surface_pressure || "hPa";

  return (
    <section className="flex h-full flex-col justify-between gap-4">
      {/* Top: Selected Zone Meteorology & CPCB AQI Summary */}
      <div className="flex flex-col justify-between rounded-2xl border border-sand-border bg-sand p-4 shadow-sm sm:p-5">
        <div>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <span className="text-[11px] font-bold uppercase tracking-wider text-forest">
                {t.selectedZone}
              </span>
              <h2 className="text-xl font-extrabold text-ink">{zoneTitle}</h2>
              {selectedZone && (
                <p className="font-mono text-[11px] text-ink-muted">
                  {selectedZone.latitude.toFixed(4)}° N, {selectedZone.longitude.toFixed(4)}° E •{" "}
                  {lang === "hi" ? selectedZone.subtitle_hi : selectedZone.subtitle}
                </p>
              )}
            </div>

            {isLoadingZone ? (
              <div className="h-14 w-36 animate-pulse rounded-xl border border-sand-border bg-parchment" />
            ) : airQuality ? (
              <div className="flex items-center gap-3 rounded-xl border border-sand-border bg-parchment px-3.5 py-2">
                <div
                  className="font-mono text-3xl font-extrabold tabular-nums"
                  style={{ color: airQuality.color }}
                >
                  {airQuality.aqi !== null ? airQuality.aqi : t.unavailableShort}
                </div>
                <div className="text-xs">
                  <div className="font-bold" style={{ color: airQuality.color }}>
                    {lang === "hi" ? airQuality.category_hi : airQuality.category}
                  </div>
                  <div className="text-ink-muted">
                    {airQuality.dominant_pollutant
                      ? `${t.dominantPollutant}: ${airQuality.dominant_pollutant}`
                      : airQuality.unavailable_reason}
                  </div>
                </div>
              </div>
            ) : zoneError ? (
              <div className="rounded-lg border border-aqi-very-poor/40 bg-parchment px-3 py-1.5 text-xs font-semibold text-aqi-very-poor">
                {zoneError}
              </div>
            ) : null}
          </div>

          {airQuality && (
            <p className="mt-2.5 text-xs leading-relaxed text-ink-muted">
              {lang === "hi" ? airQuality.health_impact_hi : airQuality.health_impact}
            </p>
          )}
        </div>

        {/* Meteorology Grid */}
        <div className="mt-4 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
          <div className="rounded-xl border border-sand-border bg-parchment p-3">
            <div className="flex items-center gap-1.5 text-[11px] font-medium text-ink-muted">
              <Thermometer className="h-3.5 w-3.5 text-terracotta" />
              <span>{t.temperature}</span>
            </div>
            <div className="mt-1 font-mono text-base font-bold text-ink sm:text-lg">
              {weather?.temperature_2m !== null && weather?.temperature_2m !== undefined
                ? `${weather.temperature_2m} ${tempUnit}`
                : "—"}
            </div>
          </div>

          <div className="rounded-xl border border-sand-border bg-parchment p-3">
            <div className="flex items-center gap-1.5 text-[11px] font-medium text-ink-muted">
              <Droplets className="h-3.5 w-3.5 text-forest" />
              <span>{t.humidity}</span>
            </div>
            <div className="mt-1 font-mono text-base font-bold text-ink sm:text-lg">
              {weather?.relative_humidity_2m !== null && weather?.relative_humidity_2m !== undefined
                ? `${weather.relative_humidity_2m}${humUnit}`
                : "—"}
            </div>
          </div>

          <div className="rounded-xl border border-sand-border bg-parchment p-3">
            <div className="flex items-center gap-1.5 text-[11px] font-medium text-ink-muted">
              <CloudRainWind className="h-3.5 w-3.5 text-forest" />
              <span>{t.windSpeed}</span>
            </div>
            <div className="mt-1 font-mono text-sm font-bold text-ink sm:text-base">
              {weather?.wind_speed_10m !== null && weather?.wind_speed_10m !== undefined
                ? `${weather.wind_speed_10m} ${windUnit}`
                : "—"}
            </div>
            <div className="text-[11px] text-ink-muted">
              {formatCompassDirection(weather?.wind_direction_10m, lang)}
            </div>
          </div>

          <div className="rounded-xl border border-sand-border bg-parchment p-3">
            <div className="flex items-center gap-1.5 text-[11px] font-medium text-ink-muted">
              <Gauge className="h-3.5 w-3.5 text-ochre" />
              <span>{t.pressure}</span>
            </div>
            <div className="mt-1 font-mono text-sm font-bold text-ink sm:text-base">
              {weather?.surface_pressure !== null && weather?.surface_pressure !== undefined
                ? `${weather.surface_pressure} ${pressUnit}`
                : "—"}
            </div>
          </div>
        </div>

        {/* Live Retraining Feedback */}
        {retrainFeedback.status !== "idle" && (
          <div
            className={`mt-3 flex items-center gap-2 rounded-lg border px-3 py-2 text-xs ${
              retrainFeedback.status === "success"
                ? "border-aqi-good/40 bg-aqi-good/10 text-ink"
                : retrainFeedback.status === "error"
                ? "border-aqi-very-poor/40 bg-aqi-very-poor/10 text-aqi-very-poor"
                : "border-ochre/40 bg-ochre/15 text-ink"
            }`}
          >
            {retrainFeedback.status === "success" ? (
              <CheckCircle2 className="h-4 w-4 shrink-0 text-aqi-good" />
            ) : (
              <AlertTriangle className="h-4 w-4 shrink-0 text-terracotta" />
            )}
            <span>{retrainFeedback.message}</span>
          </div>
        )}
      </div>

      {/* Bottom: Feature Importance Snapshot */}
      <div className="flex flex-1 flex-col justify-between rounded-2xl border border-sand-border bg-sand p-4 shadow-sm sm:p-5">
        <div className="mb-2 flex items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold text-ink">{t.featureImportance}</h3>
            <p className="text-[11px] text-ink-muted">
              {forecast?.model
                ? `${forecast.model.model_type} • ${forecast.model.training_sample_count} train / ${forecast.model.validation_sample_count} val`
                : isLoadingForecast
                ? t.loadingForecast
                : forecastError ?? t.unavailableStatus}
            </p>
          </div>
          <button
            type="button"
            onClick={onOpenAiDrawer}
            className="shrink-0 rounded-lg border border-forest/30 bg-parchment px-2.5 py-1 text-xs font-bold text-forest transition hover:bg-forest hover:text-parchment"
          >
            {t.howAiWorks}
          </button>
        </div>

        {isLoadingForecast ? (
          <div className="flex h-[225px] items-center justify-center rounded-xl border border-sand-border bg-parchment text-xs text-ink-muted">
            {t.loadingForecast}
          </div>
        ) : forecastError ? (
          <div className="flex h-[225px] items-center justify-center rounded-xl border border-aqi-very-poor/30 bg-parchment p-4 text-center text-xs text-aqi-very-poor">
            {forecastError}
          </div>
        ) : topFeatures.length === 0 ? (
          <div className="flex h-[225px] items-center justify-center rounded-xl border border-sand-border bg-parchment text-xs text-ink-muted">
            {t.featureImportanceUnavailable}
          </div>
        ) : (
          <div className="h-[225px] w-full rounded-xl border border-sand-border bg-parchment p-2">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={topFeatures}
                layout="vertical"
                margin={{ top: 6, right: 20, left: 6, bottom: 4 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#DCD6C8" />
                <XAxis
                  type="number"
                  tick={{ fill: "#555B54", fontSize: 10 }}
                  unit="%"
                  stroke="#DCD6C8"
                />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={195}
                  tick={{ fill: "#1C1F1D", fontSize: 10.5 }}
                  stroke="#DCD6C8"
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#F7F5F0",
                    borderColor: "#DCD6C8",
                    borderRadius: "8px",
                    fontSize: "11px",
                    color: "#1C1F1D",
                  }}
                />
                <Bar
                  dataKey="pct"
                  name={lang === "hi" ? "महत्व (%)" : "Importance (%)"}
                  fill="#B85328"
                  radius={[0, 4, 4, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </section>
  );
}
