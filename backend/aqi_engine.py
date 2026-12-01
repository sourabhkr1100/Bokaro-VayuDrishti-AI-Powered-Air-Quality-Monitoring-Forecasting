"""Indian CPCB National Air Quality Index (NAQI) calculation engine.

Implements official CPCB breakpoint interpolation, averaging period checks
(24-hour for PM2.5, PM10, NO2, SO2; 8-hour or 1-hour >=209 ug/m3 for O3; 8-hour for CO),
unit conversions (CO from Open-Meteo ug/m3 to CPCB mg/m3), minimum data sufficiency
rules, and overall AQI determination as the maximum valid sub-index.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class Breakpoint:
    """Single linear interpolation segment for a pollutant sub-index."""

    bp_lo: float
    bp_hi: float
    i_lo: float
    i_hi: float


@dataclass(frozen=True)
class PollutantSpec:
    """CPCB specification for an AQI-eligible pollutant."""

    key: str
    display_name: str
    unit: str
    averaging_hours: int
    min_valid_hours: int
    standard_limit: float
    breakpoints: Tuple[Breakpoint, ...]


@dataclass(frozen=True)
class CategoryInfo:
    """CPCB AQI category metadata with strictly non-blue earthy palette colors."""

    name: str
    name_hi: str
    min_aqi: int
    max_aqi: int
    color: str
    health_impact: str
    health_impact_hi: str


CPCB_CATEGORIES: Tuple[CategoryInfo, ...] = (
    CategoryInfo(
        name="Good",
        name_hi="अच्छा",
        min_aqi=0,
        max_aqi=50,
        color="#2E7D32",
        health_impact="Minimal impact.",
        health_impact_hi="स्वास्थ्य पर न्यूनतम प्रभाव।",
    ),
    CategoryInfo(
        name="Satisfactory",
        name_hi="संतोषजनक",
        min_aqi=51,
        max_aqi=100,
        color="#689F38",
        health_impact="Minor breathing discomfort to sensitive people.",
        health_impact_hi="संवेदनशील लोगों को हल्की सांस की तकलीफ हो सकती है।",
    ),
    CategoryInfo(
        name="Moderate",
        name_hi="मध्यम",
        min_aqi=101,
        max_aqi=200,
        color="#D9A01C",
        health_impact="Breathing discomfort to people with lung disease, asthma, and heart disease.",
        health_impact_hi="फेफड़ों, अस्थमा और हृदय रोगियों को सांस लेने में असुविधा हो सकती है।",
    ),
    CategoryInfo(
        name="Poor",
        name_hi="खराब",
        min_aqi=201,
        max_aqi=300,
        color="#E66A1F",
        health_impact="Breathing discomfort to most people on prolonged exposure.",
        health_impact_hi="लंबे समय तक संपर्क में रहने पर अधिकांश लोगों को सांस की तकलीफ हो सकती है।",
    ),
    CategoryInfo(
        name="Very Poor",
        name_hi="बहुत खराब",
        min_aqi=301,
        max_aqi=400,
        color="#C62828",
        health_impact="Respiratory illness on prolonged exposure.",
        health_impact_hi="लंबे समय तक संपर्क से श्वसन संबंधी बीमारी हो सकती है।",
    ),
    CategoryInfo(
        name="Severe",
        name_hi="गंभीर",
        min_aqi=401,
        max_aqi=500,
        color="#7B1E26",
        health_impact="Affects healthy people and seriously impacts those with existing diseases.",
        health_impact_hi="स्वस्थ लोगों को भी प्रभावित करता है और पहले से बीमार लोगों पर गंभीर असर डालता है।",
    ),
)


# Official CPCB NAQI integer-tier index bounds (0-50, 51-100, 101-200, 201-300, 301-400, 401-500)
# prevent concentrations inside a higher tier from rounding down into the lower category.
POLLUTANT_SPECS: Dict[str, PollutantSpec] = {
    "pm2_5": PollutantSpec(
        key="pm2_5",
        display_name="PM2.5",
        unit="µg/m³",
        averaging_hours=24,
        min_valid_hours=16,
        standard_limit=60.0,
        breakpoints=(
            Breakpoint(0.0, 30.0, 0.0, 50.0),
            Breakpoint(30.0, 60.0, 51.0, 100.0),
            Breakpoint(60.0, 90.0, 101.0, 200.0),
            Breakpoint(90.0, 120.0, 201.0, 300.0),
            Breakpoint(120.0, 250.0, 301.0, 400.0),
            Breakpoint(250.0, 380.0, 401.0, 500.0),
        ),
    ),
    "pm10": PollutantSpec(
        key="pm10",
        display_name="PM10",
        unit="µg/m³",
        averaging_hours=24,
        min_valid_hours=16,
        standard_limit=100.0,
        breakpoints=(
            Breakpoint(0.0, 50.0, 0.0, 50.0),
            Breakpoint(50.0, 100.0, 51.0, 100.0),
            Breakpoint(100.0, 250.0, 101.0, 200.0),
            Breakpoint(250.0, 350.0, 201.0, 300.0),
            Breakpoint(350.0, 430.0, 301.0, 400.0),
            Breakpoint(430.0, 510.0, 401.0, 500.0),
        ),
    ),
    "no2": PollutantSpec(
        key="no2",
        display_name="NO₂",
        unit="µg/m³",
        averaging_hours=24,
        min_valid_hours=16,
        standard_limit=80.0,
        breakpoints=(
            Breakpoint(0.0, 40.0, 0.0, 50.0),
            Breakpoint(40.0, 80.0, 51.0, 100.0),
            Breakpoint(80.0, 180.0, 101.0, 200.0),
            Breakpoint(180.0, 280.0, 201.0, 300.0),
            Breakpoint(280.0, 400.0, 301.0, 400.0),
            Breakpoint(400.0, 520.0, 401.0, 500.0),
        ),
    ),
    "so2": PollutantSpec(
        key="so2",
        display_name="SO₂",
        unit="µg/m³",
        averaging_hours=24,
        min_valid_hours=16,
        standard_limit=80.0,
        breakpoints=(
            Breakpoint(0.0, 40.0, 0.0, 50.0),
            Breakpoint(40.0, 80.0, 51.0, 100.0),
            Breakpoint(80.0, 380.0, 101.0, 200.0),
            Breakpoint(380.0, 800.0, 201.0, 300.0),
            Breakpoint(800.0, 1600.0, 301.0, 400.0),
            Breakpoint(1600.0, 2400.0, 401.0, 500.0),
        ),
    ),
    "co": PollutantSpec(
        key="co",
        display_name="CO",
        unit="mg/m³",
        averaging_hours=8,
        min_valid_hours=6,
        standard_limit=2.0,
        breakpoints=(
            Breakpoint(0.0, 1.0, 0.0, 50.0),
            Breakpoint(1.0, 2.0, 51.0, 100.0),
            Breakpoint(2.0, 10.0, 101.0, 200.0),
            Breakpoint(10.0, 17.0, 201.0, 300.0),
            Breakpoint(17.0, 34.0, 301.0, 400.0),
            Breakpoint(34.0, 51.0, 401.0, 500.0),
        ),
    ),
    "o3": PollutantSpec(
        key="o3",
        display_name="O₃",
        unit="µg/m³",
        averaging_hours=8,
        min_valid_hours=6,
        standard_limit=100.0,
        breakpoints=(
            Breakpoint(0.0, 50.0, 0.0, 50.0),
            Breakpoint(50.0, 100.0, 51.0, 100.0),
            Breakpoint(100.0, 168.0, 101.0, 200.0),
            Breakpoint(168.0, 208.0, 201.0, 300.0),
            Breakpoint(208.0, 748.0, 301.0, 400.0),
            # Preserve the 540 ug/m3 slope of the 208-748 Very Poor segment (748 + 540 = 1288)
            Breakpoint(748.0, 1288.0, 401.0, 500.0),
        ),
    ),
}


@dataclass
class SubIndexResult:
    """Calculated CPCB sub-index for one pollutant."""

    pollutant: str
    display_name: str
    unit: str
    averaging_hours: int
    valid_hours: int
    required_hours: int
    current_value: Optional[float]
    averaged_concentration: Optional[float]
    sub_index: Optional[int]
    status: str  # "valid", "insufficient_data", "invalid_concentration"
    out_of_range: bool = False
    category: Optional[str] = None
    category_hi: Optional[str] = None
    color: Optional[str] = None
    standard_limit: float = 0.0
    note: Optional[str] = None


@dataclass
class AQIResult:
    """Overall CPCB AQI result across eligible pollutants."""

    aqi: Optional[int]
    status: str  # "valid" or "insufficient_data"
    category: str
    category_hi: str
    color: str
    health_impact: str
    health_impact_hi: str
    dominant_pollutant: Optional[str]
    valid_pollutants: List[str] = field(default_factory=list)
    sub_indices: Dict[str, SubIndexResult] = field(default_factory=dict)
    unavailable_reason: Optional[str] = None
    methodology: str = (
        "Indian CPCB NAQI: maximum sub-index across >=3 valid pollutants "
        "(including PM2.5 or PM10), using 24-hr means (>=16h valid) for PM2.5/PM10/NO2/SO2 "
        "and 8-hr means (>=6h valid) for CO/O3 (1-hr O3 when >= 209 µg/m³)."
    )


def get_category(aqi_value: int) -> CategoryInfo:
    """Map an integer CPCB AQI value to its category metadata."""
    clamped = max(0, min(500, int(round(aqi_value))))
    for cat in CPCB_CATEGORIES:
        if cat.min_aqi <= clamped <= cat.max_aqi:
            return cat
    return CPCB_CATEGORIES[-1]


def _is_valid_number(value: Optional[float]) -> bool:
    return (
        value is not None
        and not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(float(value))
        and float(value) >= 0.0
    )


def calculate_sub_index(pollutant_key: str, concentration: Optional[float]) -> Tuple[Optional[int], bool]:
    """Calculate the CPCB sub-index using piecewise linear interpolation.

    Returns (sub_index, out_of_range).
    Returns (None, False) if concentration is None, bool, NaN, Inf, or negative.
    """
    if pollutant_key not in POLLUTANT_SPECS:
        raise ValueError(f"Unsupported CPCB pollutant key: {pollutant_key}")
    if not _is_valid_number(concentration):
        return None, False

    c = float(concentration)
    spec = POLLUTANT_SPECS[pollutant_key]

    for bp in spec.breakpoints:
        if c <= bp.bp_hi:
            index_val = ((bp.i_hi - bp.i_lo) / (bp.bp_hi - bp.bp_lo)) * (c - bp.bp_lo) + bp.i_lo
            return int(round(index_val)), False

    # Above upper breakpoint of Severe (401-500): clamp to 500 and flag out_of_range
    return 500, True


def compute_rolling_average(
    hourly_values: Sequence[Optional[float]],
    window_hours: int,
    min_valid_hours: int,
) -> Tuple[Optional[float], int]:
    """Compute trailing rolling average over the most recent `window_hours` observations."""
    if not hourly_values:
        return None, 0
    recent_slice = hourly_values[-window_hours:]
    valid = [float(v) for v in recent_slice if _is_valid_number(v)]
    if len(valid) < min_valid_hours:
        return None, len(valid)
    return sum(valid) / len(valid), len(valid)


def calculate_cpcb_aqi(
    hourly_series: Dict[str, Sequence[Optional[float]]],
    current_values: Optional[Dict[str, Optional[float]]] = None,
    co_in_ug_m3: bool = True,
) -> AQIResult:
    """Calculate overall Indian CPCB AQI from contiguous hourly time series.

    Args:
        hourly_series: Dict mapping pollutant keys (`pm2_5`, `pm10`, `no2`, `so2`, `co`, `o3`)
            to chronological lists of hourly concentrations (NaN for missing hours) up to target hour.
        current_values: Optional current single-hour readings for display only (never used
            as 8-hr or 24-hr averages, except CPCB's 1-hr O3 rule when >= 209 ug/m3).
        co_in_ug_m3: Open-Meteo returns CO in µg/m³. Set True to convert CO to mg/m³ (/ 1000).
    """
    current_values = current_values or {}
    sub_indices: Dict[str, SubIndexResult] = {}
    valid_pollutants: List[str] = []

    for key, spec in POLLUTANT_SPECS.items():
        raw_series = list(hourly_series.get(key, []))
        if key == "co" and co_in_ug_m3:
            series = [float(v) / 1000.0 if _is_valid_number(v) else None for v in raw_series]
            raw_cur = current_values.get(key)
            cur_val = float(raw_cur) / 1000.0 if _is_valid_number(raw_cur) else None
        else:
            series = [float(v) if _is_valid_number(v) else None for v in raw_series]
            raw_cur = current_values.get(key)
            cur_val = float(raw_cur) if _is_valid_number(raw_cur) else None

        # Official CPCB O3 rule: 1-hour average applies when O3 >= 209 ug/m3; otherwise 8-hour average
        latest_series_o3 = series[-1] if (key == "o3" and series) else None
        o3_1hr_val = cur_val if _is_valid_number(cur_val) else latest_series_o3
        if key == "o3" and o3_1hr_val is not None and o3_1hr_val >= 209.0:
            avg_conc: Optional[float] = float(o3_1hr_val)
            valid_count = 1
            eff_window = 1
            eff_min_hours = 1
        else:
            eff_window = spec.averaging_hours
            eff_min_hours = spec.min_valid_hours
            avg_conc, valid_count = compute_rolling_average(
                series, window_hours=eff_window, min_valid_hours=eff_min_hours
            )

        if avg_conc is None:
            sub_indices[key] = SubIndexResult(
                pollutant=key,
                display_name=spec.display_name,
                unit=spec.unit,
                averaging_hours=eff_window,
                valid_hours=valid_count,
                required_hours=eff_min_hours,
                current_value=round(cur_val, 3) if cur_val is not None else None,
                averaged_concentration=None,
                sub_index=None,
                status="insufficient_data",
                standard_limit=spec.standard_limit,
                note=(
                    f"Requires >= {eff_min_hours} valid hours in last {eff_window}h "
                    f"(found {valid_count})."
                ),
            )
            continue

        idx_val, out_of_range = calculate_sub_index(key, avg_conc)
        if idx_val is None:
            sub_indices[key] = SubIndexResult(
                pollutant=key,
                display_name=spec.display_name,
                unit=spec.unit,
                averaging_hours=eff_window,
                valid_hours=valid_count,
                required_hours=eff_min_hours,
                current_value=round(cur_val, 3) if cur_val is not None else None,
                averaged_concentration=round(avg_conc, 3),
                sub_index=None,
                status="invalid_concentration",
                standard_limit=spec.standard_limit,
                note="Concentration value invalid for CPCB interpolation.",
            )
            continue

        cat = get_category(idx_val)
        valid_pollutants.append(key)
        note = (
            "Computed from 1h O₃ (>=209 µg/m³ CPCB rule)."
            if eff_window == 1
            else f"Computed from {valid_count}/{eff_window}h valid average."
        )
        if out_of_range:
            note += " Exceeds Severe upper breakpoint; clamped at 500."

        sub_indices[key] = SubIndexResult(
            pollutant=key,
            display_name=spec.display_name,
            unit=spec.unit,
            averaging_hours=eff_window,
            valid_hours=valid_count,
            required_hours=eff_min_hours,
            current_value=round(cur_val, 3) if cur_val is not None else None,
            averaged_concentration=round(avg_conc, 3),
            sub_index=idx_val,
            status="valid",
            out_of_range=out_of_range,
            category=cat.name,
            category_hi=cat.name_hi,
            color=cat.color,
            standard_limit=spec.standard_limit,
            note=note,
        )

    has_pm = ("pm2_5" in valid_pollutants) or ("pm10" in valid_pollutants)
    if len(valid_pollutants) < 3 or not has_pm:
        reason_parts = []
        if len(valid_pollutants) < 3:
            reason_parts.append(
                f"Only {len(valid_pollutants)} valid pollutant sub-indices available (CPCB requires >= 3)."
            )
        if not has_pm:
            reason_parts.append("Neither PM2.5 nor PM10 has sufficient 24-hour data.")
        return AQIResult(
            aqi=None,
            status="insufficient_data",
            category="Unavailable",
            category_hi="अनुपलब्ध",
            color="#555B54",
            health_impact="AQI unavailable due to insufficient averaging period data.",
            health_impact_hi="पर्याप्त औसत डेटा के अभाव में AQI उपलब्ध नहीं है।",
            dominant_pollutant=None,
            valid_pollutants=valid_pollutants,
            sub_indices=sub_indices,
            unavailable_reason=" ".join(reason_parts),
        )

    dominant_key = max(
        valid_pollutants,
        key=lambda k: sub_indices[k].sub_index if sub_indices[k].sub_index is not None else -1,
    )
    overall_aqi = sub_indices[dominant_key].sub_index
    assert overall_aqi is not None
    overall_cat = get_category(overall_aqi)

    return AQIResult(
        aqi=overall_aqi,
        status="valid",
        category=overall_cat.name,
        category_hi=overall_cat.name_hi,
        color=overall_cat.color,
        health_impact=overall_cat.health_impact,
        health_impact_hi=overall_cat.health_impact_hi,
        dominant_pollutant=POLLUTANT_SPECS[dominant_key].display_name,
        valid_pollutants=valid_pollutants,
        sub_indices=sub_indices,
        unavailable_reason=None,
    )


def calculate_projected_pm_aqi(pm25_avg: Optional[float], pm10_avg: Optional[float]) -> Optional[Tuple[int, str, str]]:
    """Compute a particulate-only projected CPCB index when 24h forecast means exist.

    Explicitly used only for forecast particulate screening (never disguised as full 6-pollutant AQI).
    """
    candidates: List[Tuple[int, str]] = []
    if _is_valid_number(pm25_avg):
        idx, _ = calculate_sub_index("pm2_5", pm25_avg)
        if idx is not None:
            candidates.append((idx, "PM2.5"))
    if _is_valid_number(pm10_avg):
        idx, _ = calculate_sub_index("pm10", pm10_avg)
        if idx is not None:
            candidates.append((idx, "PM10"))
    if not candidates:
        return None
    best_idx, dom = max(candidates, key=lambda x: x[0])
    cat = get_category(best_idx)
    return best_idx, cat.name, dom
