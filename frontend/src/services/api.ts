import type {
  AQIResponse,
  AdvisoryResponse,
  DistrictOverviewResponse,
  ForecastResponse,
  HistoryResponse,
  WeatherResponse,
  ZoneInfo,
} from "../types/api";

const API_BASE = "/api";

async function extractErrorMessage(response: Response, fallback: string): Promise<string> {
  let message = `${fallback} (HTTP ${response.status})`;
  try {
    const payload = await response.json();
    if (payload?.detail) {
      message = String(payload.detail);
    }
  } catch {
    // ignore non-JSON body
  }
  return message;
}

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      Accept: "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    throw new Error(await extractErrorMessage(response, "Request failed"));
  }

  return (await response.json()) as T;
}

export const api = {
  getZones: (signal?: AbortSignal) =>
    fetchJson<ZoneInfo[]>("/zones", { signal }),

  getOverview: (refresh = false, signal?: AbortSignal) =>
    fetchJson<DistrictOverviewResponse>(`/overview${refresh ? "?refresh=true" : ""}`, { signal }),

  getAirQuality: (zoneId: string, refresh = false, signal?: AbortSignal) =>
    fetchJson<AQIResponse>(`/air-quality/${zoneId}${refresh ? "?refresh=true" : ""}`, { signal }),

  getWeather: (zoneId: string, refresh = false, signal?: AbortSignal) =>
    fetchJson<WeatherResponse>(`/weather/${zoneId}${refresh ? "?refresh=true" : ""}`, { signal }),

  getHistory: (zoneId: string, hours = 24, refresh = false, signal?: AbortSignal) =>
    fetchJson<HistoryResponse>(
      `/history/${zoneId}?hours=${hours}${refresh ? "&refresh=true" : ""}`,
      { signal }
    ),

  getForecast: (zoneId: string, refresh = false, signal?: AbortSignal) =>
    fetchJson<ForecastResponse>(`/forecast/${zoneId}${refresh ? "?refresh=true" : ""}`, { signal }),

  trainModelLive: (zoneId: string, signal?: AbortSignal) =>
    fetchJson<ForecastResponse>(`/train/${zoneId}`, { method: "POST", signal }),

  getAdvisory: (zoneId: string, refresh = false, signal?: AbortSignal) =>
    fetchJson<AdvisoryResponse>(`/advisory/${zoneId}${refresh ? "?refresh=true" : ""}`, { signal }),

  downloadSituationReport: async (zoneId: string): Promise<void> => {
    const response = await fetch(`${API_BASE}/report/${zoneId}`);
    if (!response.ok) {
      throw new Error(await extractErrorMessage(response, "CSV export failed"));
    }
    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `bokaro_vayudristi_${zoneId}_situation_report.csv`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => window.URL.revokeObjectURL(url), 1500);
  },
};
