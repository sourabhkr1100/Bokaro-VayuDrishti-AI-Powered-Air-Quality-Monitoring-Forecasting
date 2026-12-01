"""Unit tests for the Indian CPCB National AQI calculation engine."""

from __future__ import annotations

import math
from backend.aqi_engine import (
    calculate_cpcb_aqi,
    calculate_sub_index,
    compute_rolling_average,
    get_category,
)


def test_cpcb_sub_index_exact_breakpoints_and_tier_boundaries():
    assert calculate_sub_index("pm2_5", 0.0) == (0, False)
    assert calculate_sub_index("pm2_5", 30.0) == (50, False)
    assert calculate_sub_index("pm2_5", 60.0) == (100, False)
    assert calculate_sub_index("pm2_5", 90.0) == (200, False)
    assert calculate_sub_index("pm2_5", 120.0) == (300, False)
    assert calculate_sub_index("pm2_5", 250.0) == (400, False)

    # Boundary rounding regression tests: values just above a lower category ceiling
    # must stay inside the higher CPCB integer tier (51+, 101+, 301+), never round down.
    idx_pm25, _ = calculate_sub_index("pm2_5", 30.2)
    assert idx_pm25 is not None and idx_pm25 >= 51 and get_category(idx_pm25).name == "Satisfactory"

    idx_so2, _ = calculate_sub_index("so2", 81.0)
    assert idx_so2 is not None and idx_so2 >= 101 and get_category(idx_so2).name == "Moderate"

    idx_o3, _ = calculate_sub_index("o3", 210.0)
    assert idx_o3 is not None and idx_o3 >= 301 and get_category(idx_o3).name == "Very Poor"

    # Midpoint interpolation checks with CPCB integer tier i_lo
    assert calculate_sub_index("pm2_5", 75.0) == (150, False)
    assert calculate_sub_index("pm10", 175.0) == (150, False)
    assert calculate_sub_index("co", 1.5) == (76, False)
    assert calculate_sub_index("so2", 20.0) == (25, False)
    assert calculate_sub_index("no2", 130.0) == (150, False)
    assert calculate_sub_index("o3", 134.0) == (150, False)


def test_cpcb_out_of_range_and_invalid_values():
    assert calculate_sub_index("pm2_5", 520.0) == (500, True)
    assert calculate_sub_index("pm2_5", -5.0) == (None, False)
    assert calculate_sub_index("pm2_5", None) == (None, False)
    assert calculate_sub_index("pm2_5", True) == (None, False)  # bool rejected
    assert calculate_sub_index("pm2_5", float("nan")) == (None, False)
    assert calculate_sub_index("pm2_5", float("inf")) == (None, False)


def test_rolling_average_minimum_hours_enforcement():
    vals_15 = [50.0] * 15 + [None] * 9
    avg, count = compute_rolling_average(vals_15, window_hours=24, min_valid_hours=16)
    assert avg is None
    assert count == 15

    vals_16 = [60.0] * 16 + [None] * 8
    avg_ok, count_ok = compute_rolling_average(vals_16, window_hours=24, min_valid_hours=16)
    assert math.isclose(avg_ok or 0.0, 60.0)
    assert count_ok == 16


def test_overall_cpcb_aqi_calculation_and_co_conversion():
    hourly = {
        "pm2_5": [75.0] * 24,  # sub-index 150
        "pm10": [100.0] * 24,  # sub-index 100
        "no2": [40.0] * 24,  # sub-index 50
        "so2": [20.0] * 24,  # sub-index 25
        "co": [1500.0] * 24,  # 1.5 mg/m3 -> sub-index 76
        "o3": [50.0] * 24,  # sub-index 50
    }
    res = calculate_cpcb_aqi(hourly, co_in_ug_m3=True)
    assert res.status == "valid"
    assert res.aqi == 150
    assert res.category == "Moderate"
    assert res.dominant_pollutant == "PM2.5"
    assert res.sub_indices["co"].averaged_concentration == 1.5
    assert res.sub_indices["co"].sub_index == 76


def test_o3_one_hour_rule_for_high_concentrations():
    hourly = {
        "pm2_5": [40.0] * 24,
        "pm10": [60.0] * 24,
        "o3": [100.0] * 7 + [250.0],  # 8h avg < 209, but current 1h is 250 >= 209 -> 1h rule applies
    }
    res = calculate_cpcb_aqi(hourly, current_values={"o3": 250.0}, co_in_ug_m3=True)
    assert res.status == "valid"
    assert res.sub_indices["o3"].averaging_hours == 1
    assert res.sub_indices["o3"].sub_index is not None and res.sub_indices["o3"].sub_index >= 301
    assert res.dominant_pollutant == "O₃"


def test_cpcb_aqi_insufficient_pollutants_or_missing_pm():
    hourly_no_pm = {
        "pm2_5": [50.0] * 5,
        "pm10": [],
        "no2": [40.0] * 24,
        "so2": [40.0] * 24,
        "co": [1000.0] * 24,
        "o3": [50.0] * 24,
    }
    res = calculate_cpcb_aqi(hourly_no_pm, co_in_ug_m3=True)
    assert res.status == "insufficient_data"
    assert res.aqi is None
    assert res.unavailable_reason is not None


def test_category_mapping():
    assert get_category(42).name == "Good"
    assert get_category(85).name == "Satisfactory"
    assert get_category(155).name == "Moderate"
    assert get_category(240).name == "Poor"
    assert get_category(355).name == "Very Poor"
    assert get_category(450).name == "Severe"
