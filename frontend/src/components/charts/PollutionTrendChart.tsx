import { useMemo } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { TrendingUp } from "lucide-react";
import { TRANSLATIONS } from "../../locales/translations";
import type { HistoricalPoint, Language } from "../../types/api";
import { formatShortHour } from "../../utils/formatters";

interface PollutionTrendChartProps {
  lang: Language;
  points: HistoricalPoint[];
  isLoading: boolean;
  error: string | null;
}

export function PollutionTrendChart({
  lang,
  points,
  isLoading,
  error,
}: PollutionTrendChartProps) {
  const t = TRANSLATIONS[lang];

  const chartData = useMemo(
    () =>
      points.map((p) => ({
        time: formatShortHour(p.timestamp),
        pm2_5: p.pm2_5,
        pm10: p.pm10,
      })),
    [points]
  );

  return (
    <section className="rounded-2xl border border-sand-border bg-sand p-4 shadow-sm sm:p-5">
      <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2 text-sm font-bold text-ink sm:text-base">
            <TrendingUp className="h-4 w-4 text-terracotta" />
            <h2>{t.historicalTitle}</h2>
          </div>
          <p className="text-xs text-ink-muted">{t.historicalSubtitle}</p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5 text-[11px] font-semibold">
          <span className="rounded-md border border-ochre/40 bg-parchment px-2 py-0.5 font-mono text-ochre">
            24h PM2.5 Std: 60 µg/m³
          </span>
          <span className="rounded-md border border-forest/30 bg-parchment px-2 py-0.5 font-mono text-forest">
            24h PM10 Std: 100 µg/m³
          </span>
          <span className="rounded-md border border-sand-border bg-parchment px-2 py-0.5 font-mono text-ink-muted">
            {points.length}h
          </span>
        </div>
      </div>

      {isLoading ? (
        <div className="flex h-[300px] items-center justify-center rounded-xl border border-sand-border bg-parchment text-sm text-ink-muted">
          {t.loadingHistory}
        </div>
      ) : error ? (
        <div className="flex h-[300px] items-center justify-center rounded-xl border border-aqi-very-poor/30 bg-parchment p-4 text-center text-sm text-aqi-very-poor">
          {error}
        </div>
      ) : chartData.length === 0 ? (
        <div className="flex h-[300px] items-center justify-center rounded-xl border border-sand-border bg-parchment text-sm text-ink-muted">
          {t.noDataMessage}
        </div>
      ) : (
        <div className="h-[310px] w-full rounded-xl border border-sand-border bg-parchment p-3">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData} margin={{ top: 16, right: 28, left: 4, bottom: 8 }}>
              <defs>
                <linearGradient id="pm25EarthGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#B85328" stopOpacity={0.28} />
                  <stop offset="95%" stopColor="#B85328" stopOpacity={0.02} />
                </linearGradient>
                <linearGradient id="pm10EarthGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#1E4D3B" stopOpacity={0.2} />
                  <stop offset="95%" stopColor="#1E4D3B" stopOpacity={0.02} />
                </linearGradient>
              </defs>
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
                contentStyle={{
                  backgroundColor: "#F7F5F0",
                  borderColor: "#DCD6C8",
                  borderRadius: "10px",
                  color: "#1C1F1D",
                  fontSize: "12px",
                }}
              />
              <Legend wrapperStyle={{ fontSize: "12px", color: "#1C1F1D", paddingTop: "6px" }} />
              <ReferenceLine y={60} stroke="#C48B28" strokeDasharray="5 4" strokeWidth={1.3} />
              <ReferenceLine y={100} stroke="#1E4D3B" strokeDasharray="5 4" strokeWidth={1.3} />
              <Area
                type="monotone"
                dataKey="pm10"
                name={t.seriesObservedPm10}
                stroke="#1E4D3B"
                strokeWidth={2.4}
                fill="url(#pm10EarthGrad)"
                connectNulls={false}
              />
              <Area
                type="monotone"
                dataKey="pm2_5"
                name={t.seriesObservedPm25}
                stroke="#B85328"
                strokeWidth={2.4}
                fill="url(#pm25EarthGrad)"
                connectNulls={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}
    </section>
  );
}
