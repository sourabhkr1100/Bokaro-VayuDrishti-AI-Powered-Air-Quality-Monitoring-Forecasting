"""Rule-based bilingual governance advisory & industrial emission intelligence engine."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from backend.aqi_engine import AQIResult
from backend.config import ZONES
from backend.ml_engine import ZoneMLState
from backend.services.open_meteo import ZoneDataset


def _wind_compass_label(deg: Optional[float]) -> str:
    if deg is None:
        return "Unavailable"
    dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    idx = int((deg + 22.5) // 45) % 8
    return f"{dirs[idx]} ({int(round(deg))}°)"


def generate_advisories(
    dataset: ZoneDataset,
    aqi_result: AQIResult,
    ml_state: Optional[ZoneMLState],
) -> Dict[str, Any]:
    """Generate transparent, rule-based bilingual advisories strictly from real AQI & ML forecast."""
    advisories: List[Dict[str, str]] = []
    zone = dataset.zone

    peak_pm25: Optional[float] = None
    peak_pm10: Optional[float] = None
    peak_time: Optional[str] = None
    peak_proj_aqi: Optional[int] = None
    peak_aqi_time: Optional[str] = None

    if ml_state and ml_state.model_status == "trained" and ml_state.forecast_points:
        best_pt = max(ml_state.forecast_points, key=lambda p: p.get("pm2_5_pred") or 0.0)
        peak_pm25 = best_pt.get("pm2_5_pred")
        peak_pm10 = max((p.get("pm10_pred") or 0.0) for p in ml_state.forecast_points)
        peak_time = best_pt.get("timestamp")
        proj_pts = [p for p in ml_state.forecast_points if p.get("projected_pm_aqi") is not None]
        if proj_pts:
            best_aqi_pt = max(proj_pts, key=lambda p: p.get("projected_pm_aqi") or 0)
            peak_proj_aqi = best_aqi_pt.get("projected_pm_aqi")
            peak_aqi_time = best_aqi_pt.get("timestamp")

    cur_pm25 = dataset.current_aq.get("pm2_5")
    cur_pm10 = dataset.current_aq.get("pm10")
    cur_so2 = dataset.current_aq.get("sulphur_dioxide")
    wind_speed = dataset.current_wx.get("wind_speed_10m")

    # Rule 1: Data unavailability guard
    if aqi_result.status != "valid" or aqi_result.aqi is None:
        advisories.append(
            {
                "id": "insufficient_aqi",
                "severity": "unavailable",
                "title": "AQI Data Sufficiency Notice",
                "title_hi": "AQI डेटा पर्याप्तता सूचना",
                "action": "Verify live atmospheric feed continuity before issuing public air-quality guidance.",
                "action_hi": "सार्वजनिक वायु गुणवत्ता सलाह जारी करने से पहले डेटा निरंतरता की पुष्टि करें।",
                "trigger_reason": aqi_result.unavailable_reason or "Insufficient averaging hours for valid CPCB AQI.",
                "trigger_reason_hi": "वैध CPCB AQI के लिए पर्याप्त औसत घंटे उपलब्ध नहीं हैं।",
            }
        )
    else:
        aqi_val = aqi_result.aqi
        dom = aqi_result.dominant_pollutant or "Particulate Matter"

        # Rule 2: Poor / Very Poor / Severe current AQI
        if aqi_val >= 201:
            advisories.append(
                {
                    "id": "high_aqi_response",
                    "severity": "high",
                    "title": f"High Particulate / Pollution Load ({aqi_result.category} AQI {aqi_val})",
                    "title_hi": f"उच्च प्रदूषण स्तर ({aqi_result.category_hi} AQI {aqi_val})",
                    "action": (
                        "Prioritize targeted field inspection of dust-suppression, construction sites, and "
                        "road-cleaning along high-traffic corridors; advise sensitive groups to limit prolonged outdoor exertion."
                    ),
                    "action_hi": (
                        "प्रमुख मार्गों और निर्माण स्थलों पर धूल नियंत्रण व पानी के छिड़काव की समीक्षा को प्राथमिकता दें; "
                        "संवेदनशील नागरिकों को लंबे समय तक बाहरी श्रम से बचने की सलाह दें।"
                    ),
                    "trigger_reason": f"Calculated CPCB AQI is {aqi_val} ({aqi_result.category}), driven by {dom}.",
                    "trigger_reason_hi": f"गणना किया गया CPCB AQI {aqi_val} ({aqi_result.category_hi}) है, मुख्य प्रदूषक {dom} है।",
                }
            )
        elif aqi_val >= 101:
            advisories.append(
                {
                    "id": "moderate_aqi_watch",
                    "severity": "elevated",
                    "title": f"Moderate Pollution Watch (AQI {aqi_val})",
                    "title_hi": f"मध्यम प्रदूषण निगरानी (AQI {aqi_val})",
                    "action": (
                        "Inspect construction dust controls, review visible dust-generating activities, "
                        "and maintain targeted water sprinkling on unpaved stretches."
                    ),
                    "action_hi": (
                        "निर्माण धूल नियंत्रण उपायों की जांच करें, खुले में धूल उत्पन्न करने वाली गतिविधियों की समीक्षा करें "
                        "और कच्चे मार्गों पर नियमित जल छिड़काव बनाए रखें।"
                    ),
                    "trigger_reason": f"Calculated CPCB AQI is {aqi_val} ({aqi_result.category}), dominant pollutant {dom}.",
                    "trigger_reason_hi": f"गणना किया गया CPCB AQI {aqi_val} ({aqi_result.category_hi}) है, मुख्य कारक {dom}।",
                }
            )
        else:
            advisories.append(
                {
                    "id": "routine_monitoring",
                    "severity": "normal",
                    "title": f"Routine Preventive Monitoring ({aqi_result.category} AQI {aqi_val})",
                    "title_hi": f"नियमित निवारक निगरानी ({aqi_result.category_hi} AQI {aqi_val})",
                    "action": (
                        "Continue routine environmental monitoring, maintain preventive dust-control practices, "
                        "and track diurnal wind shifts."
                    ),
                    "action_hi": (
                        "नियमित पर्यावरण निगरानी जारी रखें, निवारक धूल-नियंत्रण अभ्यास बनाए रखें "
                        "और हवा की दिशा में होने वाले बदलावों पर नज़र रखें।"
                    ),
                    "trigger_reason": f"Current CPCB AQI {aqi_val} falls within {aqi_result.category} threshold (<= 100).",
                    "trigger_reason_hi": f"वर्तमान CPCB AQI {aqi_val} {aqi_result.category_hi} श्रेणी (<= 100) के भीतर है।",
                }
            )

    # Rule 3: Elevated particulate concentrations above 24h CPCB NAAQS thresholds
    if (cur_pm25 is not None and cur_pm25 > 60.0) or (cur_pm10 is not None and cur_pm10 > 100.0):
        advisories.append(
            {
                "id": "elevated_particulates",
                "severity": "elevated",
                "title": "Elevated Particulate Concentration Alert",
                "title_hi": "उच्च सूक्ष्म कण (PM) सांद्रता चेतावनी",
                "action": (
                    "Review dust suppression around transport corridors and prioritize industrial-zone atmospheric checks."
                    if zone.is_industrial_focus
                    else "Consider targeted road-cleaning, construction material covering, and dust suppression."
                ),
                "action_hi": (
                    "परिवहन गलियारों में धूल नियंत्रण की समीक्षा करें और औद्योगिक क्षेत्र की वायुमंडलीय निगरानी को प्राथमिकता दें।"
                    if zone.is_industrial_focus
                    else "प्रमुख सड़कों की सफाई, निर्माण सामग्री को ढकने और धूल शमन उपायों पर विचार करें।"
                ),
                "trigger_reason": (
                    f"Current hourly PM2.5={cur_pm25 if cur_pm25 is not None else 'N/A'} µg/m³ (24h std 60) "
                    f"and PM10={cur_pm10 if cur_pm10 is not None else 'N/A'} µg/m³ (24h std 100)."
                ),
                "trigger_reason_hi": (
                    f"वर्तमान प्रति घंटा PM2.5={cur_pm25 if cur_pm25 is not None else 'N/A'} µg/m³ (मानक 60) "
                    f"तथा PM10={cur_pm10 if cur_pm10 is not None else 'N/A'} µg/m³ (मानक 100)।"
                ),
            }
        )

    # Rule 4: Low wind stagnation / accumulation risk
    if wind_speed is not None and wind_speed < 5.0 and ((cur_pm25 or 0) > 45.0 or (cur_so2 or 0) > 60.0):
        advisories.append(
            {
                "id": "low_wind_accumulation",
                "severity": "elevated",
                "title": "Low-Wind Atmospheric Accumulation Conditions",
                "title_hi": "धीमी हवा के कारण प्रदूषण संचयन की स्थिति",
                "action": (
                    "Weak horizontal dispersion detected; avoid open waste/biomass burning and monitor local "
                    "particulate buildup during evening/early-morning boundary-layer compression."
                ),
                "action_hi": (
                    "कम हवा की गति से फैलाव धीमा है; खुले में कचरा या बायोमास जलाने से बचें और शाम/सुबह के समय "
                    "कण संचयन की निगरानी बढ़ाएं।"
                ),
                "trigger_reason": f"Surface wind speed is {wind_speed:.1f} km/h (< 5.0 km/h) alongside elevated pollutant load.",
                "trigger_reason_hi": f"हवा की गति {wind_speed:.1f} km/h (< 5.0 km/h) है, जिससे प्रदूषकों का फैलाव कम हो रहा है।",
            }
        )

    # Rule 5: AI Forecast Peak Trigger
    if peak_proj_aqi is not None and peak_proj_aqi >= 201:
        aqi_window = peak_aqi_time or peak_time
        pm25_text = f"{peak_pm25:.1f}" if peak_pm25 is not None else "N/A"
        pm10_text = f"{peak_pm10:.1f}" if peak_pm10 is not None else "N/A"
        advisories.append(
            {
                "id": "forecast_peak_advisory",
                "severity": "high",
                "title": f"Model-Forecasted Poor Air Window (Projected PM-AQI {peak_proj_aqi})",
                "title_hi": f"मॉडल द्वारा अनुमानित उच्च प्रदूषण अवधि (अनुमानित PM-AQI {peak_proj_aqi})",
                "action": (
                    "Prepare proactive environmental inspection readiness, consider citizen health notifications, "
                    "and review outdoor school/community physical activity schedules if readings persist."
                ),
                "action_hi": (
                    "निवारक पर्यावरण निरीक्षण की तैयारी रखें, नागरिकों के लिए स्वास्थ्य सलाह पर विचार करें "
                    "तथा स्थिति बने रहने पर विद्यालयों की बाहरी गतिविधियों की समीक्षा करें।"
                ),
                "trigger_reason": (
                    f"Trained ML forecast reaches peak 24h rolling projected particulate AQI of {peak_proj_aqi} "
                    f"around {aqi_window} (forecast peak PM2.5={pm25_text} µg/m³, PM10={pm10_text} µg/m³)."
                ),
                "trigger_reason_hi": (
                    f"प्रशिक्षित ML मॉडल के अनुसार {aqi_window} के आसपास 24-घंटे का अनुमानित कण-आधारित AQI {peak_proj_aqi} "
                    f"तक पहुंच सकता है (अधिकतम PM2.5={pm25_text} µg/m³, PM10={pm10_text} µg/m³)।"
                ),
            }
        )

    return {
        "zone_id": zone.id,
        "zone_name": zone.name,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "current_aqi": aqi_result.aqi,
        "current_category": aqi_result.category,
        "forecast_peak_pm25": peak_pm25,
        "forecast_peak_pm10": peak_pm10,
        "forecast_peak_time": peak_time,
        "forecast_peak_projected_aqi": peak_proj_aqi,
        "advisories": advisories,
    }


def build_industrial_intelligence(
    zone_datasets: Dict[str, ZoneDataset],
    zone_aqi: Dict[str, AQIResult],
    zone_ml: Dict[str, ZoneMLState],
) -> List[Dict[str, Any]]:
    """Build scientifically guarded Industrial Emission Intelligence for the 3 industrial/mining belts."""
    results: List[Dict[str, Any]] = []
    for zone in ZONES:
        if not zone.is_industrial_focus:
            continue
        ds = zone_datasets.get(zone.id)
        if ds is None:
            continue
        aqi_res = zone_aqi.get(zone.id)
        ml_state = zone_ml.get(zone.id)

        pm25 = ds.current_aq.get("pm2_5")
        pm10 = ds.current_aq.get("pm10")
        so2 = ds.current_aq.get("sulphur_dioxide")
        no2 = ds.current_aq.get("nitrogen_dioxide")
        co_ug = ds.current_aq.get("carbon_monoxide")
        co_mg = round(co_ug / 1000.0, 3) if co_ug is not None else None
        wind_spd = ds.current_wx.get("wind_speed_10m")
        wind_dir = ds.current_wx.get("wind_direction_10m")
        temp = ds.current_wx.get("temperature_2m")
        hum = ds.current_wx.get("relative_humidity_2m")

        observed_data = {
            "source_timestamp": ds.source_timestamp,
            "aqi": aqi_res.aqi if aqi_res else None,
            "aqi_category": aqi_res.category if aqi_res else "Unavailable",
            "pm2_5_ug_m3": pm25,
            "pm10_ug_m3": pm10,
            "so2_ug_m3": so2,
            "no2_ug_m3": no2,
            "co_mg_m3": co_mg,
            "wind_speed_kmh": wind_spd,
            "wind_direction_deg": wind_dir,
            "wind_compass": _wind_compass_label(wind_dir),
            "temperature_c": temp,
            "humidity_pct": hum,
        }

        forecast_summary: Dict[str, Any] = {
            "model_status": ml_state.model_status if ml_state else "unavailable",
            "horizon_hours": ml_state.forecast_horizon_hours if ml_state else 0,
            "peak_pm2_5_pred": None,
            "peak_pm10_pred": None,
            "peak_timestamp": None,
        }
        if ml_state and ml_state.forecast_points:
            best_pt = max(ml_state.forecast_points, key=lambda p: p.get("pm2_5_pred") or 0.0)
            forecast_summary["peak_pm2_5_pred"] = best_pt.get("pm2_5_pred")
            forecast_summary["peak_pm10_pred"] = max(
                (p.get("pm10_pred") or 0.0) for p in ml_state.forecast_points
            )
            forecast_summary["peak_timestamp"] = best_pt.get("timestamp")

        # Scientific dispersion & accumulation interpretation (never accusing specific factories)
        notes_en: List[str] = []
        notes_hi: List[str] = []
        priority = "Routine"
        priority_hi = "सामान्य"

        if (pm25 is not None and pm25 > 90.0) or (pm10 is not None and pm10 > 150.0) or (so2 is not None and so2 > 100.0):
            priority = "High Monitoring Priority"
            priority_hi = "उच्च निगरानी प्राथमिकता"
            notes_en.append("Elevated atmospheric concentration observed in gridded model data for this industrial corridor.")
            notes_hi.append("इस औद्योगिक गलियारे के मॉडल डेटा में उच्च वायुमंडलीय प्रदूषण सांद्रता दर्ज की गई है।")
        elif (pm25 is not None and pm25 > 60.0) or (pm10 is not None and pm10 > 100.0):
            priority = "Elevated Monitoring Priority"
            priority_hi = "बढ़ी हुई निगरानी प्राथमिकता"
            notes_en.append("Moderate-to-elevated particulate concentration detected relative to 24-hour CPCB reference limits.")
            notes_hi.append("24-घंटे के CPCB संदर्भ मानकों की तुलना में मध्यम से उच्च सूक्ष्म कण सांद्रता पाई गई है।")
        else:
            notes_en.append("Atmospheric pollutant concentrations remain within lower reference thresholds.")
            notes_hi.append("वायुमंडलीय प्रदूषक सांद्रता निचले संदर्भ स्तरों के भीतर है।")

        if wind_spd is not None:
            if wind_spd < 5.0:
                notes_en.append(
                    f"Low wind speed ({wind_spd:.1f} km/h from {_wind_compass_label(wind_dir)}) indicates potential pollution accumulation conditions with limited horizontal dispersion."
                )
                notes_hi.append(
                    f"धीमी हवा ({wind_spd:.1f} km/h, दिशा {_wind_compass_label(wind_dir)}) सीमित क्षैतिज फैलाव और संभावित प्रदूषण संचयन की स्थिति दर्शाती है।"
                )
            else:
                notes_en.append(
                    f"Moderate wind dispersion ({wind_spd:.1f} km/h from {_wind_compass_label(wind_dir)}) supports downwind atmospheric transport."
                )
                notes_hi.append(
                    f"मध्यम हवा की गति ({wind_spd:.1f} km/h, दिशा {_wind_compass_label(wind_dir)}) प्रदूषकों के नीचे की दिशा में परिवहन को दर्शाती है।"
                )

        if so2 is not None and so2 > 80.0:
            notes_en.append(
                f"Elevated SO₂ signal ({so2:.1f} µg/m³) warrants ambient monitoring priority across combustion and transport corridors."
            )
            notes_hi.append(
                f"उच्च SO₂ स्तर ({so2:.1f} µg/m³) दहन और परिवहन गलियारों में परिवेशी निगरानी की प्राथमिकता को इंगित करता है।"
            )

        results.append(
            {
                "zone": {
                    "id": zone.id,
                    "name": zone.name,
                    "name_hi": zone.name_hi,
                    "subtitle": zone.subtitle,
                    "subtitle_hi": zone.subtitle_hi,
                    "zone_type": zone.zone_type,
                    "latitude": zone.latitude,
                    "longitude": zone.longitude,
                    "is_industrial_focus": zone.is_industrial_focus,
                },
                "observed_data": observed_data,
                "model_forecast_summary": forecast_summary,
                "interpretation": " ".join(notes_en),
                "interpretation_hi": " ".join(notes_hi),
                "unverified_attribution_notice": (
                    "Unverified Source Attribution: Geographic proximity and gridded atmospheric estimates cannot identify "
                    "or attribute emissions to any specific industrial facility without verified stack or facility-level CEMS data."
                ),
                "unverified_attribution_notice_hi": (
                    "असत्यापित स्रोत आरोपण सूचना: केवल भौगोलिक निकटता या ग्रिड आधारित मॉडल अनुमानों से किसी विशेष औद्योगिक इकाई "
                    "को बिना सत्यापित स्टैक/CEMS डेटा के प्रदूषण के लिए जिम्मेदार नहीं ठहराया जा सकता।"
                ),
                "monitoring_priority": priority,
                "monitoring_priority_hi": priority_hi,
            }
        )
    return results
