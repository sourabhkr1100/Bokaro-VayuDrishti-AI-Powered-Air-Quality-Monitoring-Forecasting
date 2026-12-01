import { Download, Info, RefreshCw, ShieldCheck, Wind } from "lucide-react";
import { TRANSLATIONS } from "../../locales/translations";
import type { DistrictOverviewResponse, FreshnessMetadata, Language, ZoneInfo } from "../../types/api";
import { formatAge, formatReadableTimestamp } from "../../utils/formatters";

interface HeaderProps {
  lang: Language;
  onToggleLang: (lang: Language) => void;
  overview: DistrictOverviewResponse | null;
  zones: ZoneInfo[];
  selectedZoneId: string;
  onSelectZone: (zoneId: string) => void;
  freshness: FreshnessMetadata | null;
  isRefreshing: boolean;
  onRefresh: () => void;
  onOpenAiDrawer: () => void;
  onDownloadReport: () => void;
  isDownloading: boolean;
}

export function Header({
  lang,
  onToggleLang,
  overview,
  zones,
  selectedZoneId,
  onSelectZone,
  freshness,
  isRefreshing,
  onRefresh,
  onOpenAiDrawer,
  onDownloadReport,
  isDownloading,
}: HeaderProps) {
  const t = TRANSLATIONS[lang];

  const statusConfig = (() => {
    const status = freshness?.data_status ?? "unavailable";
    if (status === "live") {
      return {
        label: t.liveStatus,
        bg: "bg-aqi-good/15 border-aqi-good/40 text-aqi-good",
        dot: "bg-aqi-good animate-pulse",
      };
    }
    if (status === "cached") {
      return {
        label: `${t.cachedStatus} · ${formatAge(freshness?.cache_age_seconds, lang)}`,
        bg: "bg-forest/10 border-forest/30 text-forest",
        dot: "bg-forest",
      };
    }
    if (status === "stale_cache") {
      return {
        label: `${t.staleStatus} · ${formatAge(freshness?.cache_age_seconds, lang)}`,
        bg: "bg-ochre/20 border-ochre/60 text-ink",
        dot: "bg-ochre",
      };
    }
    return {
      label: t.unavailableStatus,
      bg: "bg-aqi-very-poor/15 border-aqi-very-poor/40 text-aqi-very-poor",
      dot: "bg-aqi-very-poor",
    };
  })();

  return (
    <header className="sticky top-0 z-30 border-b border-sand-border bg-parchment/95 backdrop-blur-md">
      {/* Top Executive Governance Strip */}
      <div className="bg-forest text-parchment">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-2 px-4 py-1.5 text-[11px] font-medium sm:px-6">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-3.5 w-3.5 text-ochre" aria-hidden="true" />
            <span className="uppercase tracking-wide">{t.commandCenterTag}</span>
            <span className="hidden opacity-40 sm:inline">|</span>
            <span className="hidden opacity-90 sm:inline">{t.districtLabel}</span>
          </div>
          <div className="flex items-center gap-3 font-mono text-[11px]">
            <span className="opacity-90">
              {t.sourceTimestamp}:{" "}
              <strong className="font-semibold">
                {formatReadableTimestamp(freshness?.source_timestamp ?? overview?.last_updated, lang)}
              </strong>
            </span>
          </div>
        </div>
      </div>

      {/* Main Command Bar */}
      <div className="mx-auto max-w-[1440px] px-4 py-3 sm:px-6">
        <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
          {/* Brand & Live Telemetry Status */}
          <div className="flex items-center gap-3.5">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-forest/25 bg-forest text-parchment shadow-sm">
              <Wind className="h-6 w-6" aria-hidden="true" />
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2.5">
                <h1 className="text-lg font-extrabold tracking-tight text-ink sm:text-xl">
                  {t.brandTitle}
                </h1>
                <span
                  className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-bold tracking-wide ${statusConfig.bg}`}
                >
                  <span className={`h-2 w-2 rounded-full ${statusConfig.dot}`} />
                  {statusConfig.label}
                </span>
              </div>
              <p className="truncate text-xs text-ink-muted sm:text-sm">{t.brandSubtitle}</p>
            </div>
          </div>

          {/* Right Action & Navigation Cluster */}
          <div className="flex flex-wrap items-center gap-1.5 xl:flex-nowrap">
            <div className="flex items-center gap-1.5 whitespace-nowrap rounded-lg border border-sand-border bg-sand px-2.5 py-1.5">
              <span className="text-[11px] font-medium text-ink-muted">{t.districtAqiLabel}:</span>
              <span
                className="font-mono text-xs font-extrabold tabular-nums"
                style={{ color: overview?.district_color ?? "#555B54" }}
              >
                {overview?.district_aqi !== null && overview?.district_aqi !== undefined
                  ? `${overview.district_aqi} (${lang === "hi" ? overview.district_category_hi : overview.district_category})`
                  : t.unavailableShort}
              </span>
            </div>

            <label className="sr-only" htmlFor="header-zone-select">
              {t.selectedZone}
            </label>
            <select
              id="header-zone-select"
              value={selectedZoneId}
              onChange={(e) => onSelectZone(e.target.value)}
              className="rounded-lg border border-sand-border bg-sand px-2.5 py-1.5 text-xs font-semibold text-ink transition hover:border-forest"
            >
              {zones.map((z) => (
                <option key={z.id} value={z.id}>
                  {lang === "hi" ? z.name_hi : z.name}
                </option>
              ))}
            </select>

            <div
              className="inline-flex shrink-0 rounded-lg border border-sand-border bg-sand p-0.5"
              role="group"
              aria-label={lang === "hi" ? "भाषा चयनकर्ता" : "Language selector"}
            >
              <button
                type="button"
                aria-pressed={lang === "en"}
                onClick={() => onToggleLang("en")}
                className={`rounded-md px-2 py-1 text-xs font-bold transition ${
                  lang === "en"
                    ? "bg-forest text-parchment shadow-sm"
                    : "text-ink-muted hover:text-ink"
                }`}
              >
                English
              </button>
              <button
                type="button"
                aria-pressed={lang === "hi"}
                onClick={() => onToggleLang("hi")}
                className={`rounded-md px-2 py-1 text-xs font-bold transition ${
                  lang === "hi"
                    ? "bg-forest text-parchment shadow-sm"
                    : "text-ink-muted hover:text-ink"
                }`}
              >
                हिन्दी
              </button>
            </div>

            <button
              type="button"
              onClick={onRefresh}
              disabled={isRefreshing}
              title={t.refreshData}
              className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-sand-border bg-sand px-2.5 py-1.5 text-xs font-semibold text-ink transition hover:border-forest hover:bg-sand-deep disabled:opacity-60"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin" : ""}`} />
              <span className="hidden sm:inline">{t.refreshData}</span>
            </button>

            <button
              type="button"
              onClick={onOpenAiDrawer}
              className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-forest/35 bg-forest/10 px-2.5 py-1.5 text-xs font-bold text-forest transition hover:bg-forest hover:text-parchment"
            >
              <Info className="h-3.5 w-3.5" />
              <span>{t.howAiWorks}</span>
            </button>

            <button
              type="button"
              onClick={onDownloadReport}
              disabled={isDownloading}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-forest px-3 py-1.5 text-xs font-bold text-parchment shadow-sm transition hover:bg-forest-hover disabled:opacity-60"
            >
              <Download className="h-3.5 w-3.5" />
              <span>{t.downloadReport}</span>
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}
