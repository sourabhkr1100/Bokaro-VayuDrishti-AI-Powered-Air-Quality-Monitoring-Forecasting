"""Async Open-Meteo Air Quality and Weather API client with validation & transparent caching."""

from __future__ import annotations

import asyncio
import logging
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Dict, Optional, Tuple
from weakref import WeakKeyDictionary

import httpx
import numpy as np
import pandas as pd

from backend.config import (
    AQ_FORECAST_DAYS,
    CACHE_TTL_SECONDS,
    DATA_SOURCE_DISCLAIMER,
    DATA_SOURCE_DISCLAIMER_HI,
    HTTP_MAX_RETRIES,
    HTTP_TIMEOUT_SECONDS,
    OPEN_METEO_AIR_QUALITY_URL,
    OPEN_METEO_WEATHER_URL,
    PAST_DAYS,
    TIMEZONE,
    WEATHER_FORECAST_DAYS,
    ZONES,
    ZONE_MAP,
    ZoneConfig,
)

logger = logging.getLogger(__name__)

AQ_HOURLY_VARS = [
    "pm2_5",
    "pm10",
    "nitrogen_dioxide",
    "sulphur_dioxide",
    "carbon_monoxide",
    "ozone",
    "european_aqi",
]

WX_HOURLY_VARS = [
    "temperature_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    "wind_direction_10m",
    "surface_pressure",
]


class DataUnavailableError(RuntimeError):
    """Raised when live API fails and no cached dataset is available."""


@dataclass
class ZoneDataset:
    """Validated air-quality + weather dataset for a Bokaro zone."""

    zone: ZoneConfig
    source_timestamp: str
    current_hour_iso: str
    fetched_at_utc: datetime
    current_aq: Dict[str, Optional[float]]
    current_wx: Dict[str, Optional[float]]
    aq_units: Dict[str, str]
    wx_units: Dict[str, str]
    historical_df: pd.DataFrame
    future_weather_df: pd.DataFrame
    is_stale: bool = False
    data_status: str = "live"
    cache_age_seconds: int = 0
    error_detail: Optional[str] = None


def _clean_finite_float(value: Any) -> Optional[float]:
    """Convert value to finite float, returning None for None/bool/NaN/Inf."""
    if value is None or isinstance(value, bool):
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _floor_hour_iso(timestamp_str: str) -> str:
    """Floor an ISO-like Open-Meteo timestamp (e.g. '2026-12-01T19:30') to '2026-12-01T19:00'."""
    dt = pd.Timestamp(timestamp_str)
    floored = dt.floor("h")
    return floored.strftime("%Y-%m-%dT%H:%M")


def _parse_retry_after(header_value: Optional[str], default_seconds: float) -> float:
    """Parse numeric or HTTP-date Retry-After header safely, bounded to [0.5, 5.0]."""
    if not header_value:
        return min(5.0, max(0.5, default_seconds))
    try:
        secs = float(header_value)
        return min(5.0, max(0.5, secs))
    except ValueError:
        pass
    try:
        target_dt = parsedate_to_datetime(header_value)
        if target_dt.tzinfo is None:
            target_dt = target_dt.replace(tzinfo=timezone.utc)
        delta = (target_dt - datetime.now(timezone.utc)).total_seconds()
        return min(5.0, max(0.5, delta))
    except Exception:
        return min(5.0, max(0.5, default_seconds))


def parse_open_meteo_payloads(
    zone: ZoneConfig,
    aq_payload: Dict[str, Any],
    wx_payload: Dict[str, Any],
    fetched_at_utc: Optional[datetime] = None,
) -> ZoneDataset:
    """Parse and validate Open-Meteo Air Quality & Weather payloads into a ZoneDataset.

    Deduplicates timestamps, enforces a contiguous 1-hour historical grid up to current_hour
    (preserving missing hours as NaN without inventing values), and keeps future weather strictly
    after current_hour.
    """
    if "hourly" not in aq_payload or "time" not in aq_payload["hourly"]:
        raise ValueError("Invalid Open-Meteo Air Quality payload: missing 'hourly.time'.")
    if "hourly" not in wx_payload or "time" not in wx_payload["hourly"]:
        raise ValueError("Invalid Open-Meteo Weather payload: missing 'hourly.time'.")

    fetched_at = fetched_at_utc or datetime.now(timezone.utc)
    aq_hourly = aq_payload["hourly"]
    wx_hourly = wx_payload["hourly"]

    aq_df = pd.DataFrame({"timestamp": aq_hourly["time"]})
    for col in AQ_HOURLY_VARS:
        vals = aq_hourly.get(col)
        if vals is not None:
            arr = pd.to_numeric(pd.Series(vals), errors="coerce").to_numpy(dtype=float)
            aq_df[col] = np.where(np.isfinite(arr), arr, np.nan)
        else:
            aq_df[col] = float("nan")
    aq_df["dt"] = pd.to_datetime(aq_df["timestamp"])
    aq_df = aq_df.sort_values("dt").drop_duplicates(subset=["dt"], keep="last").drop(columns=["dt"])

    wx_df = pd.DataFrame({"timestamp": wx_hourly["time"]})
    for col in WX_HOURLY_VARS:
        vals = wx_hourly.get(col)
        if vals is not None:
            arr = pd.to_numeric(pd.Series(vals), errors="coerce").to_numpy(dtype=float)
            wx_df[col] = np.where(np.isfinite(arr), arr, np.nan)
        else:
            wx_df[col] = float("nan")
    wx_df["dt"] = pd.to_datetime(wx_df["timestamp"])
    wx_df = wx_df.sort_values("dt").drop_duplicates(subset=["dt"], keep="last")

    current_aq = aq_payload.get("current") or {}
    current_wx = wx_payload.get("current") or {}
    aq_time = current_aq.get("time")
    wx_time = current_wx.get("time")
    source_timestamp = str(aq_time or wx_time or "")
    if not source_timestamp:
        raise ValueError("Open-Meteo response missing 'current.time' timestamp.")

    # Use the earliest available current hour when both exist so future CAMS forecasts never enter historical_df
    if aq_time and wx_time:
        aq_floor = pd.Timestamp(aq_time).floor("h")
        wx_floor = pd.Timestamp(wx_time).floor("h")
        cutoff_dt = min(aq_floor, wx_floor)
        current_hour_iso = cutoff_dt.strftime("%Y-%m-%dT%H:%M")
    else:
        current_hour_iso = _floor_hour_iso(source_timestamp)
        cutoff_dt = pd.to_datetime(current_hour_iso)

    merged = pd.merge(aq_df, wx_df.drop(columns=["dt"]), on="timestamp", how="outer")
    merged["dt"] = pd.to_datetime(merged["timestamp"])
    merged = merged.sort_values("dt").drop_duplicates(subset=["dt"], keep="last").reset_index(drop=True)

    # Strictly historical <= cutoff_dt, reindexed onto a contiguous 1h grid (NaN preserved, never fabricated)
    hist_raw = merged[merged["dt"] <= cutoff_dt].copy()
    if not hist_raw.empty:
        min_dt = hist_raw["dt"].min()
        full_grid = pd.date_range(min_dt, cutoff_dt, freq="1h")
        hist_indexed = hist_raw.set_index("dt").reindex(full_grid)
        hist_indexed.index.name = "dt"
        historical_df = hist_indexed.reset_index()
        historical_df["timestamp"] = historical_df["dt"].dt.strftime("%Y-%m-%dT%H:%M")
    else:
        historical_df = hist_raw.reset_index(drop=True)

    # Strictly future weather > cutoff_dt (up to 48 hours of weather forecast ONLY)
    future_weather_df = (
        wx_df[wx_df["dt"] > cutoff_dt]
        .sort_values("dt")
        .head(48)
        .reset_index(drop=True)
    )

    clean_cur_aq = {k: _clean_finite_float(current_aq.get(k)) for k in AQ_HOURLY_VARS}
    clean_cur_wx = {k: _clean_finite_float(current_wx.get(k)) for k in WX_HOURLY_VARS}

    return ZoneDataset(
        zone=zone,
        source_timestamp=source_timestamp,
        current_hour_iso=current_hour_iso,
        fetched_at_utc=fetched_at,
        current_aq=clean_cur_aq,
        current_wx=clean_cur_wx,
        aq_units=dict(aq_payload.get("hourly_units") or {}),
        wx_units=dict(wx_payload.get("hourly_units") or {}),
        historical_df=historical_df,
        future_weather_df=future_weather_df,
        is_stale=False,
        data_status="live",
        cache_age_seconds=0,
        error_detail=None,
    )


class OpenMeteoClient:
    """Async client with pooled connections, retries, rate-limit backoff, and transparent per-zone caching."""

    def __init__(self) -> None:
        self._cache: Dict[str, ZoneDataset] = {}
        self._loop_locks: WeakKeyDictionary[asyncio.AbstractEventLoop, Dict[str, asyncio.Lock]] = (
            WeakKeyDictionary()
        )
        self._last_errors: Dict[str, str] = {}
        self._clients: WeakKeyDictionary[asyncio.AbstractEventLoop, httpx.AsyncClient] = (
            WeakKeyDictionary()
        )

    def _get_lock(self, zone_id: str) -> asyncio.Lock:
        loop = asyncio.get_running_loop()
        locks = self._loop_locks.get(loop)
        if locks is None:
            locks = {z.id: asyncio.Lock() for z in ZONES}
            self._loop_locks[loop] = locks
        if zone_id not in locks:
            locks[zone_id] = asyncio.Lock()
        return locks[zone_id]

    def _get_http_client(self) -> httpx.AsyncClient:
        loop = asyncio.get_running_loop()
        client = self._clients.get(loop)
        if client is None or client.is_closed:
            client = httpx.AsyncClient(
                timeout=HTTP_TIMEOUT_SECONDS,
                limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
            )
            self._clients[loop] = client
        return client

    async def _get_json_with_retry(
        self,
        client: httpx.AsyncClient,
        url: str,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        last_exc: Optional[Exception] = None
        for attempt in range(HTTP_MAX_RETRIES + 1):
            try:
                resp = await client.get(url, params=params)
                if resp.status_code == 429:
                    last_exc = RuntimeError("Upstream API rate limit (HTTP 429)")
                    logger.warning("Open-Meteo rate limit 429 on %s (attempt %d)", url, attempt + 1)
                    if attempt < HTTP_MAX_RETRIES:
                        delay = _parse_retry_after(resp.headers.get("Retry-After"), 1.5 * (attempt + 1))
                        await asyncio.sleep(delay)
                        continue
                    break

                if 400 <= resp.status_code < 500:
                    raise DataUnavailableError(f"Upstream API returned client error HTTP {resp.status_code}")

                resp.raise_for_status()
                data = resp.json()
                if isinstance(data, dict) and data.get("error"):
                    raise DataUnavailableError(
                        f"Upstream API reported error: {data.get('reason', 'unknown error')}"
                    )
                return data
            except DataUnavailableError:
                raise
            except (httpx.TimeoutException, httpx.HTTPError, ValueError) as exc:
                last_exc = exc
                if attempt < HTTP_MAX_RETRIES:
                    await asyncio.sleep(0.8 * (attempt + 1))
        raise DataUnavailableError(f"Upstream API request failed: {last_exc or 'unknown error'}")

    async def _fetch_zone_live_unlocked(self, zone_id: str) -> ZoneDataset:
        if zone_id not in ZONE_MAP:
            raise KeyError(f"Unknown zone_id: {zone_id}")
        zone = ZONE_MAP[zone_id]

        aq_params = {
            "latitude": zone.latitude,
            "longitude": zone.longitude,
            "hourly": ",".join(AQ_HOURLY_VARS),
            "current": ",".join(AQ_HOURLY_VARS),
            "past_days": PAST_DAYS,
            "forecast_days": AQ_FORECAST_DAYS,
            "timezone": TIMEZONE,
        }
        wx_params = {
            "latitude": zone.latitude,
            "longitude": zone.longitude,
            "hourly": ",".join(WX_HOURLY_VARS),
            "current": ",".join(WX_HOURLY_VARS),
            "past_days": PAST_DAYS,
            "forecast_days": WEATHER_FORECAST_DAYS,
            "timezone": TIMEZONE,
        }

        client = self._get_http_client()
        aq_payload, wx_payload = await asyncio.gather(
            self._get_json_with_retry(client, OPEN_METEO_AIR_QUALITY_URL, aq_params),
            self._get_json_with_retry(client, OPEN_METEO_WEATHER_URL, wx_params),
        )

        dataset = parse_open_meteo_payloads(zone, aq_payload, wx_payload)
        self._cache[zone_id] = dataset
        self._last_errors.pop(zone_id, None)
        return dataset

    async def fetch_zone_live(self, zone_id: str) -> ZoneDataset:
        """Force a live request to Open-Meteo for `zone_id` under the zone lock."""
        async with self._get_lock(zone_id):
            return await self._fetch_zone_live_unlocked(zone_id)

    async def get_zone_dataset(
        self,
        zone_id: str,
        force_refresh: bool = False,
        allow_stale_fallback: bool = True,
    ) -> ZoneDataset:
        """Return fresh cached dataset if valid; otherwise fetch live, optionally falling back to stale cache."""
        if zone_id not in ZONE_MAP:
            raise KeyError(f"Unknown zone_id: {zone_id}")

        async with self._get_lock(zone_id):
            cached = self._cache.get(zone_id)
            now_utc = datetime.now(timezone.utc)
            if cached is not None and not force_refresh:
                age_sec = max(0, int((now_utc - cached.fetched_at_utc).total_seconds()))
                if age_sec <= CACHE_TTL_SECONDS:
                    return ZoneDataset(
                        zone=cached.zone,
                        source_timestamp=cached.source_timestamp,
                        current_hour_iso=cached.current_hour_iso,
                        fetched_at_utc=cached.fetched_at_utc,
                        current_aq=dict(cached.current_aq),
                        current_wx=dict(cached.current_wx),
                        aq_units=dict(cached.aq_units),
                        wx_units=dict(cached.wx_units),
                        historical_df=cached.historical_df.copy(),
                        future_weather_df=cached.future_weather_df.copy(),
                        is_stale=False,
                        data_status="cached",
                        cache_age_seconds=age_sec,
                        error_detail=None,
                    )

            try:
                return await self._fetch_zone_live_unlocked(zone_id)
            except Exception as exc:
                err_msg = "Live upstream atmospheric feed temporarily unreachable."
                self._last_errors[zone_id] = err_msg
                logger.error("Live fetch failed for %s: %s", zone_id, exc)
                if allow_stale_fallback and cached is not None:
                    age_sec = max(0, int((now_utc - cached.fetched_at_utc).total_seconds()))
                    return ZoneDataset(
                        zone=cached.zone,
                        source_timestamp=cached.source_timestamp,
                        current_hour_iso=cached.current_hour_iso,
                        fetched_at_utc=cached.fetched_at_utc,
                        current_aq=dict(cached.current_aq),
                        current_wx=dict(cached.current_wx),
                        aq_units=dict(cached.aq_units),
                        wx_units=dict(cached.wx_units),
                        historical_df=cached.historical_df.copy(),
                        future_weather_df=cached.future_weather_df.copy(),
                        is_stale=True,
                        data_status="stale_cache",
                        cache_age_seconds=age_sec,
                        error_detail=f"{err_msg} Displaying aged cached observations.",
                    )
                raise DataUnavailableError(err_msg) from exc

    async def get_all_zones_datasets(
        self, force_refresh: bool = False
    ) -> Tuple[Dict[str, ZoneDataset], Dict[str, str]]:
        """Fetch all 5 Bokaro zones concurrently, returning successes and per-zone errors."""
        results = await asyncio.gather(
            *(self.get_zone_dataset(z.id, force_refresh=force_refresh) for z in ZONES),
            return_exceptions=True,
        )
        datasets: Dict[str, ZoneDataset] = {}
        errors: Dict[str, str] = {}
        for z, res in zip(ZONES, results):
            if isinstance(res, Exception):
                errors[z.id] = str(res)
            else:
                datasets[z.id] = res
        return datasets, errors

    def get_cache_summary(self) -> Dict[str, str]:
        now_utc = datetime.now(timezone.utc)
        summary: Dict[str, str] = {}
        for z in ZONES:
            if z.id in self._cache:
                age = max(0, int((now_utc - self._cache[z.id].fetched_at_utc).total_seconds()))
                state = "fresh" if age <= CACHE_TTL_SECONDS else "stale"
                summary[z.id] = f"{state} (age={age}s, src={self._cache[z.id].source_timestamp})"
            elif z.id in self._last_errors:
                summary[z.id] = "unavailable"
            else:
                summary[z.id] = "not_fetched_yet"
        return summary


def build_freshness_metadata(dataset: ZoneDataset) -> Dict[str, Any]:
    """Create FreshnessMetadata dictionary from a ZoneDataset."""
    return {
        "data_status": dataset.data_status,
        "is_stale": dataset.is_stale,
        "source": "Open-Meteo Air Quality (CAMS) & Weather Forecast APIs",
        "source_timestamp": dataset.source_timestamp,
        "fetched_at": dataset.fetched_at_utc.isoformat(),
        "cache_age_seconds": dataset.cache_age_seconds,
        "disclaimer": DATA_SOURCE_DISCLAIMER,
        "disclaimer_hi": DATA_SOURCE_DISCLAIMER_HI,
        "error_detail": dataset.error_detail,
    }


open_meteo_client = OpenMeteoClient()
