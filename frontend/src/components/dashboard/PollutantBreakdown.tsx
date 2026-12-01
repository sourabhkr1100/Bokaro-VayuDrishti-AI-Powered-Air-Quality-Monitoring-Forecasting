import { Beaker } from "lucide-react";
import { TRANSLATIONS } from "../../locales/translations";
import type { AQIResponse, Language } from "../../types/api";
import { formatReadableTimestamp } from "../../utils/formatters";

interface PollutantBreakdownProps {
  lang: Language;
  airQuality: AQIResponse | null;
  isLoading: boolean;
  error: string | null;
}

const POLLUTANT_ORDER = ["pm2_5", "pm10", "so2", "no2", "co", "o3"];

export function PollutantBreakdown({ lang, airQuality, isLoading, error }: PollutantBreakdownProps) {
  const t = TRANSLATIONS[lang];

  return (
    <section className="rounded-2xl border border-sand-border bg-sand p-4 shadow-sm sm:p-5">
      <div className="mb-4 flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-sm font-bold text-ink sm:text-base">
            <Beaker className="h-4 w-4 text-forest" />
            <h2>{t.pollutantTitle}</h2>
          </div>
          <p className="text-xs text-ink-muted">{t.pollutantSubtitle}</p>
        </div>
        {airQuality?.freshness.source_timestamp && (
          <span className="font-mono text-xs text-ink-muted">
            {t.sourceTimestamp}: {formatReadableTimestamp(airQuality.freshness.source_timestamp, lang)}
          </span>
        )}
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {POLLUTANT_ORDER.map((k) => (
            <div key={k} className="h-40 animate-pulse rounded-xl border border-sand-border bg-parchment" />
          ))}
        </div>
      ) : error ? (
        <div className="rounded-xl border border-aqi-very-poor/30 bg-parchment p-4 text-sm text-aqi-very-poor">
          {error}
        </div>
      ) : !airQuality ? (
        <div className="rounded-xl border border-sand-border bg-parchment p-4 text-sm text-ink-muted">
          {t.noDataMessage}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {POLLUTANT_ORDER.map((key) => {
            const sub = airQuality.sub_indices[key];
            if (!sub) return null;
            const isValid = sub.status === "valid" && sub.sub_index !== null;
            const badgeColor = sub.color ?? "#555B54";
            const ratioPct =
              sub.averaged_concentration !== null && sub.standard_limit > 0
                ? Math.min(100, Math.round((sub.averaged_concentration / (sub.standard_limit * 2)) * 100))
                : 0;

            return (
              <div
                key={key}
                className="flex flex-col justify-between rounded-xl border border-sand-border bg-parchment p-4"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="text-base font-extrabold text-ink">{sub.display_name}</h3>
                    <span className="text-[11px] font-medium text-ink-muted">
                      {t.averagingPeriod}: {sub.averaging_hours}h ({t.validHours}: {sub.valid_hours}/
                      {sub.averaging_hours}h)
                    </span>
                  </div>
                  <span
                    className="rounded-md px-2.5 py-0.5 text-xs font-bold text-parchment"
                    style={{ backgroundColor: isValid ? badgeColor : "#555B54" }}
                  >
                    {isValid
                      ? lang === "hi"
                        ? sub.category_hi
                        : sub.category
                      : t.unavailableStatus}
                  </span>
                </div>

                <div className="my-3 grid grid-cols-2 gap-2 border-y border-sand-border py-2.5">
                  <div>
                    <div className="text-[11px] text-ink-muted">{t.currentHourReading}</div>
                    <div className="font-mono text-lg font-bold text-ink tabular-nums">
                      {sub.current_value !== null ? sub.current_value : "—"}
                      <span className="ml-1 text-xs font-normal text-ink-muted">{sub.unit}</span>
                    </div>
                  </div>
                  <div>
                    <div className="text-[11px] text-ink-muted">
                      {sub.averaging_hours}h / {t.subIndex}
                    </div>
                    <div className="font-mono text-lg font-bold tabular-nums" style={{ color: badgeColor }}>
                      {sub.averaged_concentration !== null ? sub.averaged_concentration : "—"}
                      <span className="ml-1.5 text-xs font-semibold">
                        (I={isValid ? sub.sub_index : t.unavailableShort})
                      </span>
                    </div>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-sand">
                    <div
                      className="h-full rounded-full transition-all duration-300"
                      style={{ width: `${ratioPct}%`, backgroundColor: badgeColor }}
                    />
                  </div>
                  <div className="flex items-center justify-between text-[11px] text-ink-muted">
                    <span className="font-mono">
                      {t.cpcbLimit}: {sub.standard_limit} {sub.unit}
                    </span>
                    <span className="truncate pl-2" title={sub.note ?? undefined}>
                      {sub.valid_hours}/{sub.averaging_hours}h {t.validHours}
                    </span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
