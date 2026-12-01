import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../services/api";
import type {
  AQIResponse,
  AdvisoryResponse,
  DistrictOverviewResponse,
  ForecastResponse,
  HistoryResponse,
  WeatherResponse,
  ZoneInfo,
} from "../types/api";

export interface RetrainFeedback {
  status: "idle" | "running" | "success" | "error";
  message: string | null;
  completedAt: string | null;
}

function isAbortError(err: unknown): boolean {
  return err instanceof DOMException && err.name === "AbortError";
}

export function useDashboardData(selectedZoneId: string) {
  const [zonesList, setZonesList] = useState<ZoneInfo[]>([]);
  const [overview, setOverview] = useState<DistrictOverviewResponse | null>(null);
  const [airQuality, setAirQuality] = useState<AQIResponse | null>(null);
  const [weather, setWeather] = useState<WeatherResponse | null>(null);
  const [history, setHistory] = useState<HistoryResponse | null>(null);
  const [forecast, setForecast] = useState<ForecastResponse | null>(null);
  const [advisory, setAdvisory] = useState<AdvisoryResponse | null>(null);

  const [isLoadingOverview, setIsLoadingOverview] = useState(true);
  const [isLoadingZone, setIsLoadingZone] = useState(true);
  const [isLoadingForecast, setIsLoadingForecast] = useState(true);
  const [isLoadingAdvisory, setIsLoadingAdvisory] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [isDownloading, setIsDownloading] = useState(false);

  const [overviewError, setOverviewError] = useState<string | null>(null);
  const [zoneError, setZoneError] = useState<string | null>(null);
  const [forecastError, setForecastError] = useState<string | null>(null);
  const [advisoryError, setAdvisoryError] = useState<string | null>(null);
  const [reportError, setReportError] = useState<string | null>(null);

  const [retrainFeedback, setRetrainFeedback] = useState<RetrainFeedback>({
    status: "idle",
    message: null,
    completedAt: null,
  });

  const activeZoneRef = useRef<string>(selectedZoneId);
  const requestSeqRef = useRef<number>(0);
  const zoneAbortRef = useRef<AbortController | null>(null);
  const retrainInFlightRef = useRef<boolean>(false);

  useEffect(() => {
    activeZoneRef.current = selectedZoneId;
  }, [selectedZoneId]);

  // Fetch canonical zone list from /api/zones once
  useEffect(() => {
    const controller = new AbortController();
    api
      .getZones(controller.signal)
      .then(setZonesList)
      .catch(() => undefined);
    return () => controller.abort();
  }, []);

  const loadAll = useCallback((zoneId: string, forceRefresh = false) => {
    // Cancel any previous in-flight zone requests so rapid zone switches never stall or race
    zoneAbortRef.current?.abort();
    const controller = new AbortController();
    zoneAbortRef.current = controller;

    requestSeqRef.current += 1;
    const seq = requestSeqRef.current;

    if (!forceRefresh) {
      // Clear previous zone state immediately so Zone A telemetry is never displayed under Zone B
      setAirQuality(null);
      setWeather(null);
      setHistory(null);
      setForecast(null);
      setAdvisory(null);
      setZoneError(null);
      setForecastError(null);
      setAdvisoryError(null);
      setRetrainFeedback({ status: "idle", message: null, completedAt: null });
      setIsLoadingZone(true);
      setIsLoadingForecast(true);
      setIsLoadingAdvisory(true);
    } else {
      setIsRefreshing(true);
    }
    setReportError(null);

    const isCurrent = () => seq === requestSeqRef.current && activeZoneRef.current === zoneId;

    const ovPromise = api
      .getOverview(forceRefresh, controller.signal)
      .then((res) => {
        if (seq !== requestSeqRef.current) return;
        setOverview(res);
        setOverviewError(null);
      })
      .catch((err: unknown) => {
        if (isAbortError(err) || seq !== requestSeqRef.current) return;
        setOverviewError(err instanceof Error ? err.message : "Failed to load Bokaro overview");
      })
      .finally(() => {
        if (seq === requestSeqRef.current) setIsLoadingOverview(false);
      });

    const zoneCorePromise = Promise.all([
      api.getAirQuality(zoneId, forceRefresh, controller.signal),
      api.getWeather(zoneId, forceRefresh, controller.signal),
      api.getHistory(zoneId, 24, forceRefresh, controller.signal),
    ])
      .then(([aqRes, wxRes, histRes]) => {
        if (!isCurrent()) return;
        setAirQuality(aqRes);
        setWeather(wxRes);
        setHistory(histRes);
        setZoneError(null);
      })
      .catch((err: unknown) => {
        if (isAbortError(err) || !isCurrent()) return;
        setAirQuality(null);
        setWeather(null);
        setHistory(null);
        setZoneError(err instanceof Error ? err.message : "Zone telemetry unavailable");
      })
      .finally(() => {
        if (isCurrent()) setIsLoadingZone(false);
      });

    const fcPromise = api
      .getForecast(zoneId, forceRefresh, controller.signal)
      .then((fcRes) => {
        if (!isCurrent()) return;
        setForecast(fcRes);
        setForecastError(null);
      })
      .catch((err: unknown) => {
        if (isAbortError(err) || !isCurrent()) return;
        setForecast(null);
        setForecastError(err instanceof Error ? err.message : "ML forecast unavailable");
      })
      .finally(() => {
        if (isCurrent()) setIsLoadingForecast(false);
      });

    const advPromise = api
      .getAdvisory(zoneId, forceRefresh, controller.signal)
      .then((advRes) => {
        if (!isCurrent()) return;
        setAdvisory(advRes);
        setAdvisoryError(null);
      })
      .catch((err: unknown) => {
        if (isAbortError(err) || !isCurrent()) return;
        setAdvisory(null);
        setAdvisoryError(err instanceof Error ? err.message : "Advisory service unavailable");
      })
      .finally(() => {
        if (isCurrent()) setIsLoadingAdvisory(false);
      });

    Promise.all([ovPromise, zoneCorePromise, fcPromise, advPromise]).finally(() => {
      if (seq === requestSeqRef.current) {
        setIsRefreshing(false);
      }
    });
  }, []);

  useEffect(() => {
    loadAll(selectedZoneId, false);
    return () => {
      zoneAbortRef.current?.abort();
    };
  }, [selectedZoneId, loadAll]);

  // Auto-refresh every 5 minutes
  useEffect(() => {
    const id = window.setInterval(() => {
      loadAll(selectedZoneId, true);
    }, 300_000);
    return () => window.clearInterval(id);
  }, [selectedZoneId, loadAll]);

  const triggerRetrain = useCallback(async () => {
    if (retrainInFlightRef.current) return;
    const targetZone = selectedZoneId;
    retrainInFlightRef.current = true;
    setRetrainFeedback({
      status: "running",
      message: "Fetching latest 14-day observations and training ML models...",
      completedAt: null,
    });

    try {
      const updated = await api.trainModelLive(targetZone);
      // Do not overwrite state if user switched to a different zone mid-training
      if (activeZoneRef.current !== targetZone) return;

      setForecast(updated);
      setForecastError(null);
      if (updated.model.model_status === "trained") {
        setRetrainFeedback({
          status: "success",
          message: `Trained ${updated.model.model_type} in ${updated.model.training_duration_ms} ms (${updated.model.training_sample_count} train / ${updated.model.validation_sample_count} val rows).`,
          completedAt: updated.model.training_timestamp,
        });
      } else {
        setRetrainFeedback({
          status: "error",
          message: updated.model.error_message ?? "Model training did not complete.",
          completedAt: updated.model.training_timestamp,
        });
      }

      api
        .getAdvisory(targetZone)
        .then((advRes) => {
          if (activeZoneRef.current === targetZone) {
            setAdvisory(advRes);
            setAdvisoryError(null);
          }
        })
        .catch((err: unknown) => {
          if (activeZoneRef.current === targetZone) {
            setAdvisoryError(err instanceof Error ? err.message : "Failed to refresh advisory");
          }
        });
    } catch (err) {
      if (activeZoneRef.current === targetZone) {
        setRetrainFeedback({
          status: "error",
          message: err instanceof Error ? err.message : "Live retraining request failed.",
          completedAt: null,
        });
      }
    } finally {
      retrainInFlightRef.current = false;
    }
  }, [selectedZoneId]);

  const downloadReport = useCallback(async () => {
    setIsDownloading(true);
    setReportError(null);
    try {
      await api.downloadSituationReport(selectedZoneId);
    } catch (err) {
      setReportError(err instanceof Error ? err.message : "Failed to download situation report.");
    } finally {
      setIsDownloading(false);
    }
  }, [selectedZoneId]);

  return {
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
    refreshNow: () => loadAll(selectedZoneId, true),
    triggerRetrain,
    downloadReport,
  };
}
