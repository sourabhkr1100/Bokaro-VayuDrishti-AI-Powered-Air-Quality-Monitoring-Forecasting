import type { Language } from "../types/api";

interface TranslationStrings {
  brandTitle: string;
  brandSubtitle: string;
  districtLabel: string;
  commandCenterTag: string;
  districtOverviewTitle: string;
  districtAqiLabel: string;
  dominantPollutant: string;
  validZones: string;
  selectedZone: string;
  selectedBadge: string;
  sourceTimestamp: string;
  liveStatus: string;
  cachedStatus: string;
  staleStatus: string;
  unavailableStatus: string;
  unavailableShort: string;
  refreshData: string;
  retrainModel: string;
  retraining: string;
  downloadReport: string;
  howAiWorks: string;
  mapTitle: string;
  mapSubtitle: string;
  windSpeed: string;
  windDirection: string;
  temperature: string;
  humidity: string;
  pressure: string;
  historicalTitle: string;
  historicalSubtitle: string;
  loadingHistory: string;
  loadingForecast: string;
  forecastTitle: string;
  forecastSubtitle: string;
  pollutantTitle: string;
  pollutantSubtitle: string;
  industrialTitle: string;
  industrialSubtitle: string;
  advisoryTitle: string;
  advisorySubtitle: string;
  advisoryDefaultDisclaimer: string;
  observedData: string;
  modelForecast: string;
  interpretation: string;
  triggerLabel: string;
  recommendedAction: string;
  cpcbNotice: string;
  aqiScale: string;
  dataAvailabilityNotice: string;
  noDataMessage: string;
  modelNotOfficial: string;
  modelMetrics: string;
  featureImportance: string;
  featureImportanceUnavailable: string;
  modelLimitations: string;
  closeDrawer: string;
  currentTimeMarker: string;
  forecastHorizonLabel: string;
  averagingPeriod: string;
  validHours: string;
  cpcbLimit: string;
  subIndex: string;
  currentHourReading: string;
  aggregationPrefix: string;
  aggregationMiddle: string;
  aggregationSuffix: string;
  seriesObservedPm25: string;
  seriesObservedPm10: string;
  seriesPredPm25: string;
  seriesPredPm10: string;
  seriesUncertaintyBand: string;
  peakPm25Label: string;
  peakPm10Label: string;
  peakWindowLabel: string;
  windShortLabel: string;
  cpcbGood: string;
  cpcbSat: string;
  cpcbMod: string;
  cpcbPoor: string;
  cpcbVeryPoor: string;
  cpcbSevere: string;
}

export const TRANSLATIONS: Record<Language, TranslationStrings> = {
  en: {
    brandTitle: "Bokaro VayuDrishti",
    brandSubtitle: "AI Air Quality & Industrial Emission Intelligence",
    districtLabel: "Bokaro District, Jharkhand",
    commandCenterTag: "District Environmental Command",
    districtOverviewTitle: "Bokaro District Air Quality Overview",
    districtAqiLabel: "AQI",
    dominantPollutant: "Dominant Pollutant",
    validZones: "Active Zones",
    selectedZone: "Selected Monitoring Zone",
    selectedBadge: "ACTIVE",
    sourceTimestamp: "Source Observation",
    liveStatus: "LIVE DATA",
    cachedStatus: "CACHED",
    staleStatus: "STALE CACHE",
    unavailableStatus: "DATA UNAVAILABLE",
    unavailableShort: "N/A",
    refreshData: "Refresh",
    retrainModel: "RETRAIN MODEL LIVE",
    retraining: "Training ML Pipeline...",
    downloadReport: "DOWNLOAD SITUATION REPORT",
    howAiWorks: "HOW THE AI WORKS",
    mapTitle: "Bokaro Geospatial Monitoring & Wind Dispersion Map",
    mapSubtitle: "Five configured coordinate zones • Click any marker or card to inspect telemetry & forecast",
    windSpeed: "Wind Speed",
    windDirection: "Wind Direction",
    temperature: "Temperature",
    humidity: "Humidity",
    pressure: "Pressure",
    historicalTitle: "24-Hour Observed Particulate Trend",
    historicalSubtitle: "Actual historical hourly concentrations from Open-Meteo CAMS",
    loadingHistory: "Loading 24-hour historical series...",
    loadingForecast: "Training ML pipeline & generating 48-hour forecast...",
    forecastTitle: "AI 48-Hour Recursive Particulate Forecast",
    forecastSubtitle: "Observed history (left) separated from ML-predicted trajectory (right)",
    pollutantTitle: "Indian CPCB Pollutant Sub-Index Breakdown",
    pollutantSubtitle: "Averaging windows strictly enforced (24h PM2.5/PM10/NO₂/SO₂; 8h CO/O₃)",
    industrialTitle: "Industrial Corridor Atmospheric Intelligence",
    industrialSubtitle: "Focused observation across Balidih, Chandrapura Thermal Belt, and Bermo / Phusro Coal Belt",
    advisoryTitle: "AI-Assisted Governance & Citizen Advisory",
    advisorySubtitle: "Transparent rule-based recommendations driven by real CPCB AQI & ML predictions",
    advisoryDefaultDisclaimer: "AI-Assisted Environmental Decision Support — Not an Official Government Order",
    observedData: "Observed Data",
    modelForecast: "Model Forecast",
    interpretation: "Atmospheric Interpretation",
    triggerLabel: "Trigger",
    recommendedAction: "Recommended Action",
    cpcbNotice: "Model-derived coordinate estimates (Open-Meteo CAMS), not physical CPCB ground sensors.",
    aqiScale: "Indian CPCB National AQI Scale",
    dataAvailabilityNotice: "Data Availability Notice",
    noDataMessage: "Live atmospheric data unavailable for this zone. No synthetic values substituted.",
    modelNotOfficial: "AI Model Prediction — Not an Official Measurement",
    modelMetrics: "Chronological Validation Metrics (20% Holdout)",
    featureImportance: "Top Model Feature Importances",
    featureImportanceUnavailable: "Feature importances unavailable until model finishes training.",
    modelLimitations: "Scientific Limitations & Governance Disclosures",
    closeDrawer: "Close",
    currentTimeMarker: "Now",
    forecastHorizonLabel: "48h ML Forecast",
    averagingPeriod: "Averaging",
    validHours: "Valid",
    cpcbLimit: "24h/8h CPCB Std",
    subIndex: "Sub-Index",
    currentHourReading: "Current (1h)",
    aggregationPrefix: "Arithmetic mean of",
    aggregationMiddle: "valid zone CPCB AQI readings out of",
    aggregationSuffix: "configured Bokaro zones.",
    seriesObservedPm25: "Observed PM2.5 (µg/m³)",
    seriesObservedPm10: "Observed PM10 (µg/m³)",
    seriesPredPm25: "AI Predicted PM2.5 (µg/m³)",
    seriesPredPm10: "AI Predicted PM10 (µg/m³)",
    seriesUncertaintyBand: "PM2.5 Multi-Step Error Band",
    peakPm25Label: "Peak PM2.5",
    peakPm10Label: "Peak PM10",
    peakWindowLabel: "Peak Window",
    windShortLabel: "Wind",
    cpcbGood: "Good",
    cpcbSat: "Satisfactory",
    cpcbMod: "Moderate",
    cpcbPoor: "Poor",
    cpcbVeryPoor: "Very Poor",
    cpcbSevere: "Severe",
  },
  hi: {
    brandTitle: "बोकारो वायुदृष्टि",
    brandSubtitle: "AI वायु गुणवत्ता एवं औद्योगिक उत्सर्जन विश्लेषण प्रणाली",
    districtLabel: "बोकारो जिला, झारखंड",
    commandCenterTag: "जिला पर्यावरण कमान केंद्र",
    districtOverviewTitle: "बोकारो जिला वायु गुणवत्ता सारांश",
    districtAqiLabel: "AQI",
    dominantPollutant: "प्रमुख प्रदूषक",
    validZones: "सक्रिय क्षेत्र",
    selectedZone: "चयनित निगरानी क्षेत्र",
    selectedBadge: "चयनित",
    sourceTimestamp: "स्रोत समय-चिह्न",
    liveStatus: "लाइव डेटा",
    cachedStatus: "कैश्ड डेटा",
    staleStatus: "पुराना कैश",
    unavailableStatus: "डेटा अनुपलब्ध",
    unavailableShort: "अनुपलब्ध",
    refreshData: "ताज़ा करें",
    retrainModel: "मॉडल लाइव पुनः प्रशिक्षित करें",
    retraining: "ML मॉडल प्रशिक्षण जारी...",
    downloadReport: "स्थिति रिपोर्ट (CSV) डाउनलोड करें",
    howAiWorks: "AI मॉडल कैसे काम करता है",
    mapTitle: "बोकारो भौगोलिक मानचित्र एवं हवा की दिशा",
    mapSubtitle: "पाँच निर्धारित निगरानी क्षेत्र • विस्तृत डेटा व पूर्वानुमान के लिए किसी भी मार्कर पर क्लिक करें",
    windSpeed: "हवा की गति",
    windDirection: "हवा की दिशा",
    temperature: "तापमान",
    humidity: "नमी",
    pressure: "वायुदाब",
    historicalTitle: "पिछले 24 घंटों का प्रदूषण स्तर",
    historicalSubtitle: "Open-Meteo CAMS से प्राप्त वास्तविक ऐतिहासिक प्रति-घंटा सांद्रता",
    loadingHistory: "पिछले 24 घंटों का डेटा लोड हो रहा है...",
    loadingForecast: "ML मॉडल प्रशिक्षण और 48-घंटे का पूर्वानुमान तैयार हो रहा है...",
    forecastTitle: "AI 48-घंटे का वायु गुणवत्ता पूर्वानुमान",
    forecastSubtitle: "वास्तविक ऐतिहासिक डेटा (बाएं) और ML मॉडल पूर्वानुमान (दाएं)",
    pollutantTitle: "भारतीय CPCB प्रदूषक उप-सूचकांक विवरण",
    pollutantSubtitle: "आधिकारिक औसत अवधि लागू (24h: PM2.5/PM10/NO₂/SO₂; 8h: CO/O₃)",
    industrialTitle: "औद्योगिक गलियारा वायुमंडलीय विश्लेषण",
    industrialSubtitle: "बालीडीह, चंद्रपुरा थर्मल बेल्ट और बेरमो/फुसरो कोयला क्षेत्र का केंद्रित विश्लेषण",
    advisoryTitle: "AI-सहायता प्राप्त प्रशासनिक एवं नागरिक स्वास्थ्य सलाह",
    advisorySubtitle: "वास्तविक CPCB AQI और ML पूर्वानुमान पर आधारित पारदर्शी सुझाव",
    advisoryDefaultDisclaimer: "AI-सहायता प्राप्त पर्यावरण निर्णय सहायता — यह कोई आधिकारिक सरकारी आदेश नहीं है",
    observedData: "वास्तविक अवलोकित डेटा",
    modelForecast: "मॉडल पूर्वानुमान",
    interpretation: "वायुमंडलीय विश्लेषण",
    triggerLabel: "सक्रियण कारण",
    recommendedAction: "अनुशंसित सावधानी / कार्रवाई",
    cpcbNotice: "यह निर्देशांक-आधारित मॉडल अनुमान (Open-Meteo CAMS) है, आधिकारिक CPCB ग्राउंड सेंसर रीडिंग नहीं।",
    aqiScale: "भारतीय CPCB राष्ट्रीय AQI श्रेणी",
    dataAvailabilityNotice: "डेटा उपलब्धता सूचना",
    noDataMessage: "इस क्षेत्र के लिए लाइव डेटा अनुपलब्ध है। कोई काल्पनिक मान नहीं दिखाया गया है।",
    modelNotOfficial: "AI मॉडल पूर्वानुमान — आधिकारिक माप नहीं",
    modelMetrics: "कालानुक्रमिक सत्यापन प्रदर्शन (20% होल्डआउट)",
    featureImportance: "प्रमुख मॉडल विशेषता महत्व",
    featureImportanceUnavailable: "मॉडल प्रशिक्षण पूरा होने के बाद विशेषता महत्व उपलब्ध होगा।",
    modelLimitations: "वैज्ञानिक सीमाएं एवं पारदर्शिता प्रकटीकरण",
    closeDrawer: "बंद करें",
    currentTimeMarker: "वर्तमान",
    forecastHorizonLabel: "48h AI पूर्वानुमान",
    averagingPeriod: "औसत अवधि",
    validHours: "वैध",
    cpcbLimit: "24h/8h CPCB मानक",
    subIndex: "उप-सूचकांक",
    currentHourReading: "वर्तमान (1h)",
    aggregationPrefix: "बोकारो के",
    aggregationMiddle: "निर्धारित क्षेत्रों में से",
    aggregationSuffix: "वैध क्षेत्रों के CPCB AQI का गणितीय औसत।",
    seriesObservedPm25: "अवलोकित PM2.5 (µg/m³)",
    seriesObservedPm10: "अवलोकित PM10 (µg/m³)",
    seriesPredPm25: "AI अनुमानित PM2.5 (µg/m³)",
    seriesPredPm10: "AI अनुमानित PM10 (µg/m³)",
    seriesUncertaintyBand: "PM2.5 बहु-चरणीय त्रुटि सीमा",
    peakPm25Label: "अधिकतम PM2.5",
    peakPm10Label: "अधिकतम PM10",
    peakWindowLabel: "अधिकतम अवधि",
    windShortLabel: "हवा",
    cpcbGood: "अच्छा",
    cpcbSat: "संतोषजनक",
    cpcbMod: "मध्यम",
    cpcbPoor: "खराब",
    cpcbVeryPoor: "बहुत खराब",
    cpcbSevere: "गंभीर",
  },
};
