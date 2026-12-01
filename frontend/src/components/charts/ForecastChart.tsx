import { useMemo } from "react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertTriangle, CheckCircle2, Cpu, Sparkles } from "lucide-react";
import { TRANSLATIONS } from "../../locales/translations";
import type { RetrainFeedback } from "../../hooks/useDashboardData";
import type { ForecastResponse, HistoricalPoint, Language } from "../../types/api";
import { formatShortHour } from "../../utils/formatters";

interface ForecastChartProps {
  lang: Language;
  historyPoints: HistoricalPoint[];
  forecast: ForecastResponse | null;
  isLoading: boolean;
  isRetraining: boolean;
  onRetrain: () => void;
  retrainFeedback: RetrainFeedback;
  error: string | null;
}

export function ForecastChart({
  lang,
  historyPoints,
  forecast,
  isLoading,
  isRetraining,
  onRetrain,
  retrainFeedback,
  error,
}: ForecastChartProps) {
  const t = TRANSLATIONS[lang];

  const { mergedData, currentHourLabel, forecastStartLabel, forecastEndLabel } = useMemo(() => {
    const obsTail = historyPoints.slice(-24);
    const currentLabel = obsTail.length > 0 ? formatShortHour(obsTail[obsTail.length - 1].timestamp) : "";
    const fcPts = forecast?.points ?? [];
    const fcStart = fcPts.length > 0 ? formatShortHour(fcPts[0].timestamp) : "";
    const fcEnd = fcPts.length > 0 ? formatShortHour(fcPts[fcPts.length - 1].timestamp) : "";

    const rows = [
      ...obsTail.map((p) => ({
        time: formatShortHour(p.timestamp),
        obs_pm25: p.pm2_5,
        obs_pm10: p.pm10,
        pred_pm25: null as number | null,
        pred_pm10: null as number | null,
        pm25_band: null as [number, number] | null,
      })),
      ...fcPts.map((fp) => ({
        time: formatShortHour(fp.timestamp),
        obs_pm25: null as number | null,
        obs_pm10: null as number | null,
        pred_pm25: fp.pm2_5_pred,
        pred_pm10: fp.pm10_pred,
        pm25_band:
          fp.pm2_5_lower !== null && fp.pm2_5_upper !== null
            ? ([fp.pm2_5_lower, fp.pm2_5_upper] as [number, number])
            : null,
      })),
    ];
    return {
      mergedData: rows,
      currentHourLabel: currentLabel,
      forecastStartLabel: fcStart,
      forecastEndLabel: fcEnd,
    };
  }, [historyPoints, forecast]);

  return (
    <section className="rounded-2xl border border-sand-border bg-sand p-4 shadow-sm sm:p-5">
      <div className="mb-3 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <Sparkles className="h-4 w-4 text-forest" />
            <h2 className="text-sm font-bold text-ink sm:text-base">{t.forecastTitle}</h2>
            <span className="rounded-md border border-ochre/45 bg-ochre/15 px-2 py-0.5 text-[11px] font-semibold text-ink">
              {t.modelNotOfficial}
            </span>
          </div>
          <p className="mt-0.5 text-xs text-ink-muted">{t.forecastSubtitle}</p>
        </div>

        <button
          type="button"
          onClick={onRetrain}
          disabled={isRetraining}
          className="inline-flex shrink-0 items-center gap-2 rounded-lg bg-forest px-3.5 py-2 text-xs font-bold tracking-wide text-parchment shadow-sm transition hover:bg-forest-hover disabled:cursor-not-allowed disabled:opacity-60"
        >
          <Cpu className={`h-4 w-4 ${isRetraining ? "animate-spin" : ""}`} />
          <span>{isRetraining ? t.retraining : t.retrainModel}</span>
        </button>
      </div>

      {retrainFeedback.status !== "idle" && (
        <div
          className={`mb-3 flex items-center gap-2 rounded-lg border px-3 py-2 text-xs ${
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

      {isLoading ? (
        <div className="flex h-[310px] items-center justify-center rounded-xl border border-sand-border bg-parchment text-sm text-ink-muted">
          {t.loadingForecast}
        </div>
      ) : error ? (
        <div className="flex h-[310px] items-center justify-center rounded-xl border border-aqi-very-poor/30 bg-parchment p-4 text-center text-sm text-aqi-very-poor">
          {error}
        </div>
      ) : forecast?.model.model_status !== "trained" || forecast.points.length === 0 ? (
        <div className="flex h-[310px] items-center justify-center rounded-xl border border-sand-border bg-parchment p-4 text-center text-sm text-ink-muted">
          {forecast?.model.error_message ?? t.noDataMessage}
        </div>
      ) : (
        <>
          <div className="h-[310px] w-full rounded-xl border border-sand-border bg-parchment p-3">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={mergedData} margin={{ top: 20, right: 28, left: 4, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#DCD6C8" />
                <XAxis
                  dataKey="time"
                  tick={{ fill: "#555B54", fontSize: 11 }}
                  stroke="#DCD6C8"
                  minTickGap={34}
                  padding={{ left: 8, right: 14 }}
                />
                <YAxis
                  tick={{ fill: "#555B54", fontSize: 11 }}
                  stroke="#DCD6C8"
                  width={58}
                  unit=" µg/m³"
                />
                <Tooltip
                  formatter={(value: unknown, name: string) => {
                    if (Array.isArray(value) && value.length === 2) {
                      return [`${value[0]} – ${value[1]} µg/m³`, name];
                    }
                    return [typeof value === "number" ? `${value} µg/m³` : String(value ?? "—"), name];
                  }}
                  contentStyle={{
                    backgroundColor: "#F7F5F0",
                    borderColor: "#DCD6C8",
                    borderRadius: "10px",
                    color: "#1C1F1D",
                    fontSize: "12px",
                  }}
                />
                <Legend wrapperStyle={{ fontSize: "12px", color: "#1C1F1D", paddingTop: "6px" }} />

                {forecastStartLabel && forecastEndLabel && (
                  <ReferenceArea
                    x1={forecastStartLabel}
                    x2={forecastEndLabel}
                    fill="#C48B28"
                    fillOpacity={0.07}
                    ifOverflow="extendDomain"
                    label={{
                      value: t.forecastHorizonLabel,
                      fill: "#8A6218",
                      fontSize: 11,
                      position: "insideTopRight",
                    }}
                  />
                )}

                {currentHourLabel && (
                  <ReferenceLine
                    x={currentHourLabel}
                    stroke="#1C1F1D"
                    strokeWidth={1.6}
                    strokeDasharray="3 3"
                    label={{
                      value: t.currentTimeMarker,
                      fill: "#1C1F1D",
                      fontSize: 11,
                      position: "insideTopLeft",
                    }}
                  />
                )}

                <Area
                  type="monotone"
                  dataKey="pm25_band"
                  name={t.seriesUncertaintyBand}
                  stroke="none"
                  fill="#B85328"
                  fillOpacity={0.14}
                  connectNulls={false}
                />

                <Line
                  type="monotone"
                  dataKey="obs_pm25"
                  name={t.seriesObservedPm25}
                  stroke="#B85328"
                  strokeWidth={2.5}
                  dot={false}
                  connectNulls={false}
                />
                <Line
                  type="monotone"
                  dataKey="obs_pm10"
                  name={t.seriesObservedPm10}
                  stroke="#1E4D3B"
                  strokeWidth={2.2}
                  dot={false}
                  connectNulls={false}
                />
                <Line
                  type="monotone"
                  dataKey="pred_pm25"
                  name={t.seriesPredPm25}
                  stroke="#B85328"
                  strokeWidth={2.5}
                  strokeDasharray="6 4"
                  dot={false}
                  connectNulls={false}
                />
                <Line
                  type="monotone"
                  dataKey="pred_pm10"
                  name={t.seriesPredPm10}
                  stroke="#1E4D3B"
                  strokeWidth={2.2}
                  strokeDasharray="6 4"
                  dot={false}
                  connectNulls={false}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-ink-muted">
            <span>
              <strong className="text-ink">{forecast.model.model_type}</strong> •{" "}
              <strong className="text-ink">1h Holdout MAE:</strong>{" "}
              {forecast.model.metrics_pm25?.mae ?? t.unavailableShort} µg/m³ (R²{" "}
              {forecast.model.metrics_pm25?.r2 ?? t.unavailableShort}) •{" "}
              <strong className="text-ink">
                Recursive ({forecast.model.metrics_pm25?.recursive_horizon_hours ?? 0}h) MAE:
              </strong>{" "}
              {forecast.model.metrics_pm25?.recursive_val_mae ?? t.unavailableShort} µg/m³
            </span>
            {forecast.uncertainty_method && (
              <span className="text-[11px]">{forecast.uncertainty_method}</span>
            )}
          </div>
        </>
      )}
    </section>
  );
}
