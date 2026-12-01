import { Activity, AlertTriangle, CheckCircle2, Compass, Factory, MapPin } from "lucide-react";
import { TRANSLATIONS } from "../../locales/translations";
import type { DistrictOverviewResponse, Language } from "../../types/api";
import { formatCompassDirection, formatReadableTimestamp } from "../../utils/formatters";

interface DistrictOverviewProps {
  lang: Language;
  overview: DistrictOverviewResponse | null;
  selectedZoneId: string;
  onSelectZone: (zoneId: string) => void;
  error: string | null;
  onRetry: () => void;
}

const CPCB_BAR_SEGMENTS = [
  { label: "0–50", color: "#2E7D32", widthPct: 10 },
  { label: "51–100", color: "#689F38", widthPct: 10 },
  { label: "101–200", color: "#D9A01C", widthPct: 20 },
  { label: "201–300", color: "#E66A1F", widthPct: 20 },
  { label: "301–400", color: "#C62828", widthPct: 20 },
  { label: "401–500", color: "#7B1E26", widthPct: 20 },
];

export function DistrictOverview({
  lang,
  overview,
  selectedZoneId,
  onSelectZone,
  error,
  onRetry,
}: DistrictOverviewProps) {
  const t = TRANSLATIONS[lang];

  if (!overview) {
    return (
      <section className="rounded-2xl border border-terracotta/40 bg-sand p-5 text-sm text-ink">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-terracotta">
            <AlertTriangle className="h-5 w-5" />
            <span className="font-bold">{error ?? t.noDataMessage}</span>
          </div>
          <button
            type="button"
            onClick={onRetry}
            className="rounded-lg bg-forest px-3.5 py-1.5 text-xs font-bold text-parchment hover:bg-forest-hover"
          >
            {t.refreshData}
          </button>
        </div>
      </section>
    );
  }

  const markerLeftPct =
    overview.district_aqi !== null
      ? Math.max(1, Math.min(99, (overview.district_aqi / 500) * 100))
      : null;

  const aggregationText =
    lang === "hi"
      ? `${t.aggregationPrefix} ${overview.total_zone_count} ${t.aggregationMiddle} ${overview.valid_zone_count} ${t.aggregationSuffix}`
      : `${t.aggregationPrefix} ${overview.valid_zone_count} ${t.aggregationMiddle} ${overview.total_zone_count} ${t.aggregationSuffix}`;

  return (
    <section aria-labelledby="district-overview-heading" className="space-y-4">
      {/* Executive Hero Command Card */}
      <div className="rounded-2xl border border-sand-border bg-sand p-5 shadow-sm sm:p-6">
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12 lg:items-center">
          <div className="space-y-3 lg:col-span-7">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-forest">
              <Activity className="h-4 w-4" />
              <span id="district-overview-heading">{t.districtOverviewTitle}</span>
            </div>

            <div className="flex flex-wrap items-center gap-4">
              <div className="flex items-baseline gap-2.5">
                <span
                  className="font-mono text-5xl font-extrabold leading-none tracking-tight tabular-nums sm:text-6xl"
                  style={{ color: overview.district_color }}
                >
                  {overview.district_aqi !== null ? overview.district_aqi : t.unavailableShort}
                </span>
                <span className="text-sm font-bold tracking-wide text-ink-muted">
                  CPCB {t.districtAqiLabel}
                </span>
              </div>
              <span
                className="rounded-lg px-3.5 py-1.5 text-sm font-extrabold tracking-wide text-parchment shadow-sm"
                style={{ backgroundColor: overview.district_color }}
              >
                {lang === "hi" ? overview.district_category_hi : overview.district_category}
              </span>
            </div>

            {/* Indian CPCB 0-500 Scale Bar */}
            <div className="max-w-xl space-y-1 pt-1">
              <div className="relative h-2.5 w-full overflow-visible rounded-full bg-parchment">
                <div className="flex h-full w-full overflow-hidden rounded-full border border-sand-border">
                  {CPCB_BAR_SEGMENTS.map((seg) => (
                    <div
                      key={seg.label}
                      style={{ width: `${seg.widthPct}%`, backgroundColor: seg.color }}
                      title={`CPCB AQI ${seg.label}`}
                    />
                  ))}
                </div>
                {markerLeftPct !== null && (
                  <div
                    className="absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-parchment bg-ink shadow"
                    style={{ left: `${markerLeftPct}%` }}
                    aria-hidden="true"
                  />
                )}
              </div>
              <div className="flex justify-between font-mono text-[10px] font-medium text-ink-muted">
                <span>0 {t.cpcbGood}</span>
                <span>100 {t.cpcbSat}</span>
                <span>200 {t.cpcbMod}</span>
                <span>300 {t.cpcbPoor}</span>
                <span>400 {t.cpcbVeryPoor}</span>
                <span>500 {t.cpcbSevere}</span>
              </div>
            </div>

            <p className="text-xs leading-relaxed text-ink-muted sm:text-sm">
              {aggregationText} {t.cpcbNotice}
            </p>
          </div>

          {/* Right: Structured Summary KPIs */}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 lg:col-span-5">
            <div className="rounded-xl border border-sand-border bg-parchment px-4 py-3.5">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-ink-muted">
                {t.dominantPollutant}
              </div>
              <div className="mt-1.5 text-xl font-extrabold text-ink">
                {overview.dominant_pollutant ?? "—"}
              </div>
            </div>

            <div className="rounded-xl border border-sand-border bg-parchment px-4 py-3.5">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-ink-muted">
                {t.validZones}
              </div>
              <div className="mt-1.5 font-mono text-xl font-extrabold text-forest tabular-nums">
                {overview.valid_zone_count} / {overview.total_zone_count}
              </div>
            </div>

            <div className="rounded-xl border border-sand-border bg-parchment px-4 py-3.5">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-ink-muted">
                {t.sourceTimestamp}
              </div>
              <div className="mt-1.5 font-mono text-xs font-bold leading-snug text-ink sm:text-[13px]">
                {formatReadableTimestamp(overview.last_updated, lang)}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* 5 Configured Bokaro Zone Selector Strip */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {overview.zones.map((card) => {
          const isSelected = card.zone.id === selectedZoneId;
          const isUnavailable = card.aqi_status !== "valid" || card.aqi === null;

          return (
            <button
              key={card.zone.id}
              type="button"
              onClick={() => onSelectZone(card.zone.id)}
              aria-pressed={isSelected}
              className={`group relative flex flex-col justify-between overflow-hidden rounded-xl border p-4 pl-5 text-left transition-all duration-150 ${
                isSelected
                  ? "border-2 border-forest bg-parchment shadow-md"
                  : "border-sand-border bg-sand hover:border-forest/60 hover:bg-parchment hover:shadow-sm"
              }`}
            >
              <span
                className="absolute inset-y-0 left-0 w-1.5"
                style={{ backgroundColor: card.color }}
                aria-hidden="true"
              />

              <div>
                <div className="flex items-start justify-between gap-2">
                  <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-ink-muted">
                    {card.zone.is_industrial_focus ? (
                      <Factory className="h-3.5 w-3.5 shrink-0 text-terracotta" />
                    ) : (
                      <MapPin className="h-3.5 w-3.5 shrink-0 text-forest" />
                    )}
                    <span className="line-clamp-1">
                      {lang === "hi" ? card.zone.subtitle_hi : card.zone.subtitle}
                    </span>
                  </span>
                  {isSelected ? (
                    <span className="shrink-0 rounded bg-forest px-1.5 py-0.5 text-[10px] font-bold tracking-wide text-parchment">
                      {t.selectedBadge}
                    </span>
                  ) : card.freshness.data_status === "live" || card.freshness.data_status === "cached" ? (
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-aqi-good" />
                  ) : (
                    <AlertTriangle className="h-4 w-4 shrink-0 text-ochre" />
                  )}
                </div>

                <h3 className="mt-1.5 text-sm font-extrabold leading-snug text-ink">
                  {lang === "hi" ? card.zone.name_hi : card.zone.name}
                </h3>
              </div>

              <div className="mt-3.5 flex items-end justify-between border-t border-sand-border pt-3">
                <div>
                  <div
                    className="font-mono text-3xl font-extrabold leading-none tabular-nums"
                    style={{ color: card.color }}
                  >
                    {isUnavailable ? t.unavailableShort : card.aqi}
                  </div>
                  <div className="mt-1 text-xs font-bold" style={{ color: card.color }}>
                    {lang === "hi" ? card.category_hi : card.category}
                  </div>
                </div>

                <div className="text-right text-[11px] text-ink-muted">
                  <div className="font-mono font-bold text-ink">
                    PM2.5: {card.pm2_5_current !== null && card.pm2_5_current !== undefined ? `${card.pm2_5_current}` : "—"}
                  </div>
                  <div className="mt-0.5 inline-flex items-center justify-end gap-1 font-mono">
                    <Compass className="h-3 w-3 text-forest" />
                    <span>
                      {card.wind_speed_10m !== null && card.wind_speed_10m !== undefined
                        ? `${card.wind_speed_10m} km/h`
                        : formatCompassDirection(card.wind_direction_10m, lang)}
                    </span>
                  </div>
                </div>
              </div>
            </button>
          );
        })}
      </div>
    </section>
  );
}
