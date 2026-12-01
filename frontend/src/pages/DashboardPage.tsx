import { useState } from "react";
import { AlertTriangle } from "lucide-react";
import { AdvisoryPanel } from "../components/advisory/AdvisoryPanel";
import { IndustrialPanel } from "../components/advisory/IndustrialPanel";
import { AiTransparencyDrawer } from "../components/ai/AiTransparencyDrawer";
import { ForecastChart } from "../components/charts/ForecastChart";
import { PollutionTrendChart } from "../components/charts/PollutionTrendChart";
import { DistrictOverview } from "../components/dashboard/DistrictOverview";
import { Header } from "../components/dashboard/Header";
import { PollutantBreakdown } from "../components/dashboard/PollutantBreakdown";
import { ZoneDetailBanner } from "../components/dashboard/ZoneDetailBanner";
import { BokaroMap } from "../components/map/BokaroMap";
import { useDashboardData } from "../hooks/useDashboardData";
import { TRANSLATIONS } from "../locales/translations";
import type { Language } from "../types/api";

export function DashboardPage() {
  const [lang, setLang] = useState<Language>("en");
  const [selectedZoneId, setSelectedZoneId] = useState<string>("bokaro_steel_city");
  const [isAiDrawerOpen, setIsAiDrawerOpen] = useState<boolean>(false);

  const {
    zonesList,
    overview,
    airQuality,
    weather,
    history,
    forecast,
    advisory,
    isLoadingOverview,
    isLoadingZone,
    isLoadingForecast,
    isLoadingAdvisory,
    isRefreshing,
    isDownloading,
    overviewError,
    zoneError,
    forecastError,
    advisoryError,
    reportError,
    retrainFeedback,
    refreshNow,
    triggerRetrain,
    downloadReport,
  } = useDashboardData(selectedZoneId);

  const t = TRANSLATIONS[lang];
  const zones = overview?.zones.map((c) => c.zone) ?? zonesList;
  const selectedZone = zones.find((z) => z.id === selectedZoneId) ?? null;
  const activeFreshness = airQuality?.freshness ?? forecast?.freshness ?? null;
  const bannerNotice = overviewError || zoneError || reportError || activeFreshness?.error_detail;

  return (
    <div className="min-h-screen bg-parchment text-ink">
      <Header
        lang={lang}
        onToggleLang={setLang}
        overview={overview}
        zones={zones}
        selectedZoneId={selectedZoneId}
        onSelectZone={setSelectedZoneId}
        freshness={activeFreshness}
        isRefreshing={isRefreshing}
        onRefresh={refreshNow}
        onOpenAiDrawer={() => setIsAiDrawerOpen(true)}
        onDownloadReport={downloadReport}
        isDownloading={isDownloading}
      />

      <main className="mx-auto max-w-[1440px] space-y-6 px-4 py-6 sm:px-6">
        {/* Global, Report, or Stale Data Alert Banner */}
        {(bannerNotice || activeFreshness?.is_stale) && (
          <div
            role="alert"
            className="flex items-start gap-2.5 rounded-xl border border-terracotta/40 bg-terracotta/10 px-4 py-3 text-xs text-ink sm:text-sm"
          >
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-terracotta" />
            <div>
              <strong>{t.dataAvailabilityNotice}:</strong> {bannerNotice}
            </div>
          </div>
        )}

        {/* Section A: District Overview & 5 Zone Selector Strip */}
        {isLoadingOverview && !overview ? (
          <div className="h-44 animate-pulse rounded-2xl border border-sand-border bg-sand" />
        ) : (
          <DistrictOverview
            lang={lang}
            overview={overview}
            selectedZoneId={selectedZoneId}
            onSelectZone={setSelectedZoneId}
            error={overviewError}
            onRetry={refreshNow}
          />
        )}

        {/* Section B: Command-Center Geospatial Map + Selected Zone Telemetry & Feature Snapshot */}
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
          <div className="xl:col-span-7">
            {isLoadingOverview && !overview ? (
              <div className="h-[460px] animate-pulse rounded-2xl border border-sand-border bg-sand" />
            ) : overview ? (
              <BokaroMap
                lang={lang}
                zones={overview.zones}
                selectedZoneId={selectedZoneId}
                onSelectZone={setSelectedZoneId}
              />
            ) : (
              <div className="flex h-[460px] flex-col items-center justify-center gap-3 rounded-2xl border border-terracotta/40 bg-sand p-6 text-center text-sm text-ink-muted">
                <AlertTriangle className="h-6 w-6 text-terracotta" />
                <p>{overviewError ?? t.noDataMessage}</p>
              </div>
            )}
          </div>
          <div className="xl:col-span-5">
            <ZoneDetailBanner
              lang={lang}
              selectedZone={selectedZone}
              airQuality={airQuality}
              weather={weather}
              forecast={forecast}
              isLoadingZone={isLoadingZone}
              isLoadingForecast={isLoadingForecast}
              zoneError={zoneError}
              forecastError={forecastError}
              retrainFeedback={retrainFeedback}
              onOpenAiDrawer={() => setIsAiDrawerOpen(true)}
            />
          </div>
        </div>

        {/* Section C & D: Historical Trend & Recursive ML Forecast */}
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
          <PollutionTrendChart
            lang={lang}
            points={history?.points ?? []}
            isLoading={isLoadingZone}
            error={zoneError}
          />
          <ForecastChart
            lang={lang}
            historyPoints={history?.points ?? []}
            forecast={forecast}
            isLoading={isLoadingForecast}
            isRetraining={retrainFeedback.status === "running"}
            onRetrain={triggerRetrain}
            retrainFeedback={retrainFeedback}
            error={forecastError}
          />
        </div>

        {/* Section E: Pollutant Sub-Index Breakdown */}
        <PollutantBreakdown
          lang={lang}
          airQuality={airQuality}
          isLoading={isLoadingZone}
          error={zoneError}
        />

        {/* Section F: Industrial Emission Intelligence */}
        <IndustrialPanel
          lang={lang}
          items={advisory?.industrial_intelligence ?? []}
          selectedZoneId={selectedZoneId}
          onSelectZone={setSelectedZoneId}
          isLoading={isLoadingAdvisory}
          error={advisoryError}
        />

        {/* Section G: AI-Assisted Governance & Citizen Advisory */}
        <AdvisoryPanel
          lang={lang}
          advisory={advisory}
          isLoading={isLoadingAdvisory}
          error={advisoryError}
        />

        {/* Footer Attribution & CPCB Legend */}
        <footer className="rounded-2xl border border-sand-border bg-sand px-5 py-4 text-xs text-ink-muted">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <strong className="text-ink">{t.aqiScale}:</strong>{" "}
              <span className="font-semibold text-aqi-good">0–50 {t.cpcbGood}</span> •{" "}
              <span className="font-semibold text-aqi-satisfactory">51–100 {t.cpcbSat}</span> •{" "}
              <span className="font-semibold text-aqi-moderate">101–200 {t.cpcbMod}</span> •{" "}
              <span className="font-semibold text-aqi-poor">201–300 {t.cpcbPoor}</span> •{" "}
              <span className="font-semibold text-aqi-very-poor">301–400 {t.cpcbVeryPoor}</span> •{" "}
              <span className="font-semibold text-aqi-severe">401–500 {t.cpcbSevere}</span>
            </div>
            <div>{t.cpcbNotice}</div>
          </div>
        </footer>
      </main>

      <AiTransparencyDrawer
        isOpen={isAiDrawerOpen}
        onClose={() => setIsAiDrawerOpen(false)}
        lang={lang}
        model={forecast?.model ?? null}
        isRetraining={retrainFeedback.status === "running"}
        retrainFeedback={retrainFeedback}
        onRetrain={triggerRetrain}
      />
    </div>
  );
}
