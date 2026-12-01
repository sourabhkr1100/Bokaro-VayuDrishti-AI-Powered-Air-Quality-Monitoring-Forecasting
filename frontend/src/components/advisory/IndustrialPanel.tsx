import { Compass, Factory, ShieldAlert } from "lucide-react";
import { TRANSLATIONS } from "../../locales/translations";
import type { IndustrialZoneIntelligence, Language } from "../../types/api";
import { formatReadableTimestamp } from "../../utils/formatters";

interface IndustrialPanelProps {
  lang: Language;
  items: IndustrialZoneIntelligence[];
  selectedZoneId: string;
  onSelectZone: (zoneId: string) => void;
  isLoading: boolean;
  error: string | null;
}

export function IndustrialPanel({
  lang,
  items,
  selectedZoneId,
  onSelectZone,
  isLoading,
  error,
}: IndustrialPanelProps) {
  const t = TRANSLATIONS[lang];

  return (
    <section className="rounded-2xl border border-sand-border bg-sand p-4 shadow-sm sm:p-5">
      <div className="mb-4">
        <div className="flex items-center gap-2 text-sm font-bold text-ink sm:text-base">
          <Factory className="h-4 w-4 text-terracotta" />
          <h2>{t.industrialTitle}</h2>
        </div>
        <p className="text-xs text-ink-muted">{t.industrialSubtitle}</p>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          {[0, 1, 2].map((idx) => (
            <div key={idx} className="h-64 animate-pulse rounded-xl border border-sand-border bg-parchment" />
          ))}
        </div>
      ) : error ? (
        <div className="rounded-xl border border-aqi-very-poor/30 bg-parchment p-4 text-sm text-aqi-very-poor">
          {error}
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-xl border border-sand-border bg-parchment p-4 text-sm text-ink-muted">
          {t.noDataMessage}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          {items.map((item) => {
            const isSelected = item.zone.id === selectedZoneId;
            const obs = item.observed_data;
            const fc = item.model_forecast_summary;

            return (
              <div
                key={item.zone.id}
                className={`flex flex-col justify-between rounded-xl border p-4 transition ${
                  isSelected
                    ? "border-2 border-forest bg-parchment shadow-sm"
                    : "border-sand-border bg-parchment"
                }`}
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <button
                        type="button"
                        aria-pressed={isSelected}
                        onClick={() => onSelectZone(item.zone.id)}
                        className="text-left text-sm font-bold text-ink hover:text-forest hover:underline"
                      >
                        {lang === "hi" ? item.zone.name_hi : item.zone.name}
                      </button>
                      <div className="text-xs text-ink-muted">
                        {lang === "hi" ? item.zone.subtitle_hi : item.zone.subtitle}
                      </div>
                    </div>
                    <span className="rounded-md border border-terracotta/30 bg-terracotta/10 px-2 py-0.5 text-[11px] font-bold text-terracotta">
                      {lang === "hi" ? item.monitoring_priority_hi : item.monitoring_priority}
                    </span>
                  </div>

                  {/* Observed Data */}
                  <div className="rounded-lg border border-sand-border bg-sand/70 p-2.5">
                    <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wide text-forest">
                      {t.observedData} ({formatReadableTimestamp(obs.source_timestamp, lang)})
                    </div>
                    <div className="grid grid-cols-3 gap-2 font-mono text-xs">
                      <div>
                        <span className="block text-[10px] text-ink-muted">PM2.5</span>
                        <span className="font-bold text-ink">{obs.pm2_5_ug_m3 ?? "—"} µg/m³</span>
                      </div>
                      <div>
                        <span className="block text-[10px] text-ink-muted">PM10</span>
                        <span className="font-bold text-ink">{obs.pm10_ug_m3 ?? "—"} µg/m³</span>
                      </div>
                      <div>
                        <span className="block text-[10px] text-ink-muted">SO₂</span>
                        <span className="font-bold text-ink">{obs.so2_ug_m3 ?? "—"} µg/m³</span>
                      </div>
                      <div>
                        <span className="block text-[10px] text-ink-muted">NO₂</span>
                        <span className="font-bold text-ink">{obs.no2_ug_m3 ?? "—"} µg/m³</span>
                      </div>
                      <div>
                        <span className="block text-[10px] text-ink-muted">CO</span>
                        <span className="font-bold text-ink">{obs.co_mg_m3 ?? "—"} mg/m³</span>
                      </div>
                      <div>
                        <span className="block text-[10px] text-ink-muted">
                          <Compass className="mr-0.5 inline h-3 w-3" />
                          {t.windShortLabel}
                        </span>
                        <span className="font-bold text-ink">
                          {obs.wind_speed_kmh ?? "—"} km/h
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Model Forecast */}
                  <div className="rounded-lg border border-sand-border bg-sand/40 p-2.5 text-xs">
                    <div className="mb-1 text-[11px] font-bold uppercase tracking-wide text-ochre">
                      {t.modelForecast} ({fc.horizon_hours}h)
                    </div>
                    <div className="flex items-center justify-between font-mono">
                      <span>
                        {t.peakPm25Label}: {fc.peak_pm2_5_pred ?? "—"} µg/m³
                      </span>
                      <span>
                        {t.peakPm10Label}: {fc.peak_pm10_pred ?? "—"} µg/m³
                      </span>
                    </div>
                    {fc.peak_timestamp && (
                      <div className="mt-0.5 text-[11px] text-ink-muted">
                        {t.peakWindowLabel}: {formatReadableTimestamp(fc.peak_timestamp, lang)}
                      </div>
                    )}
                  </div>

                  {/* Scientific Interpretation */}
                  <div>
                    <div className="text-[11px] font-bold uppercase tracking-wide text-ink-muted">
                      {t.interpretation}
                    </div>
                    <p className="mt-0.5 text-xs leading-relaxed text-ink">
                      {lang === "hi" ? item.interpretation_hi : item.interpretation}
                    </p>
                  </div>
                </div>

                {/* Unverified Source Attribution Notice */}
                <div className="mt-3 flex items-start gap-1.5 rounded-lg border border-sand-border bg-sand p-2 text-[11px] text-ink-muted">
                  <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-terracotta" />
                  <span>
                    {lang === "hi"
                      ? item.unverified_attribution_notice_hi
                      : item.unverified_attribution_notice}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
