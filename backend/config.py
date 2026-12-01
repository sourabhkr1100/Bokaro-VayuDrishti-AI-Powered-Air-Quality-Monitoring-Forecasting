"""Configuration and geographic zone definitions for Bokaro VayuDrishti."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class ZoneConfig:
    """Exact geographic monitoring zone configuration for Bokaro District."""

    id: str
    name: str
    name_hi: str
    subtitle: str
    subtitle_hi: str
    zone_type: str  # "urban_industrial", "industrial", "thermal_power", "municipal", "coal_mining"
    latitude: float
    longitude: float
    is_industrial_focus: bool


ZONES: List[ZoneConfig] = [
    ZoneConfig(
        id="bokaro_steel_city",
        name="Bokaro Steel City",
        name_hi="बोकारो स्टील सिटी",
        subtitle="Sector 4 / City Centre",
        subtitle_hi="सेक्टर 4 / सिटी सेंटर",
        zone_type="urban_industrial",
        latitude=23.6693,
        longitude=86.1511,
        is_industrial_focus=False,
    ),
    ZoneConfig(
        id="balidih",
        name="Balidih Industrial Area",
        name_hi="बालीडीह औद्योगिक क्षेत्र",
        subtitle="BIADA Industrial Estate",
        subtitle_hi="बियाडा औद्योगिक क्षेत्र",
        zone_type="industrial",
        latitude=23.6836,
        longitude=86.0581,
        is_industrial_focus=True,
    ),
    ZoneConfig(
        id="chandrapura",
        name="Chandrapura Thermal Power Belt",
        name_hi="चंद्रपुरा थर्मल पावर बेल्ट",
        subtitle="Damodar Valley Power Corridor",
        subtitle_hi="दामोदर घाटी ऊर्जा गलियारा",
        zone_type="thermal_power",
        latitude=23.7867,
        longitude=86.1224,
        is_industrial_focus=True,
    ),
    ZoneConfig(
        id="chas",
        name="Chas Municipal Area",
        name_hi="चास नगर निगम क्षेत्र",
        subtitle="Chas Urban Settlement",
        subtitle_hi="चास शहरी क्षेत्र",
        zone_type="municipal",
        latitude=23.6362,
        longitude=86.1828,
        is_industrial_focus=False,
    ),
    ZoneConfig(
        id="bermo_phusro",
        name="Bermo / Phusro Coal Belt",
        name_hi="बेरमो / फुसरो कोयला क्षेत्र",
        subtitle="Bermo-Phusro Mining Corridor",
        subtitle_hi="बेरमो-फुसरो खनन गलियारा",
        zone_type="coal_mining",
        latitude=23.7607,
        longitude=86.0530,
        is_industrial_focus=True,
    ),
]

ZONE_MAP: Dict[str, ZoneConfig] = {zone.id: zone for zone in ZONES}

OPEN_METEO_AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
OPEN_METEO_WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

TIMEZONE = "Asia/Kolkata"
PAST_DAYS = 14
WEATHER_FORECAST_DAYS = 3  # Guarantees >= 48 upcoming hours regardless of current hour
AQ_FORECAST_DAYS = 2

HTTP_TIMEOUT_SECONDS = 20.0
HTTP_MAX_RETRIES = 2
CACHE_TTL_SECONDS = 900  # 15 minutes fresh window; stale fallback explicitly flagged

CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]

DATA_SOURCE_DISCLAIMER = (
    "Model-derived atmospheric estimates for the selected geographic coordinates "
    "(Open-Meteo CAMS & Weather models), not physical CPCB ground sensor readings."
)
DATA_SOURCE_DISCLAIMER_HI = (
    "चयनित भौगोलिक निर्देशांकों के लिए मॉडल-आधारित वायुमंडलीय अनुमान "
    "(Open-Meteo CAMS और मौसम मॉडल), आधिकारिक CPCB ग्राउंड सेंसर रीडिंग नहीं।"
)
