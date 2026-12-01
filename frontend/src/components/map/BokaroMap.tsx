import { useEffect, useMemo, useRef } from "react";
import L from "leaflet";
import { MapContainer, Marker, Popup, TileLayer, useMap } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { Compass, Map as MapIcon } from "lucide-react";
import { TRANSLATIONS } from "../../locales/translations";
import type { Language, ZoneOverviewCard } from "../../types/api";
import { formatCompassDirection } from "../../utils/formatters";

interface BokaroMapProps {
  lang: Language;
  zones: ZoneOverviewCard[];
  selectedZoneId: string;
  onSelectZone: (zoneId: string) => void;
}

const LABEL_POSITION: Record<string, "top" | "bottom"> = {
  chandrapura: "top",
  bermo_phusro: "bottom",
  balidih: "bottom",
  bokaro_steel_city: "top",
  chas: "bottom",
};

function FitBokaroBoundsOnce({ zones }: { zones: ZoneOverviewCard[] }) {
  const map = useMap();
  const hasFittedRef = useRef(false);

  useEffect(() => {
    if (hasFittedRef.current || zones.length === 0) return;
    const bounds = L.latLngBounds(zones.map((z) => [z.zone.latitude, z.zone.longitude]));
    map.fitBounds(bounds, { padding: [52, 60], maxZoom: 12 });
    hasFittedRef.current = true;
  }, [map, zones]);

  return null;
}

function ClosePopupOnExternalChange({
  selectedZoneId,
  lastMarkerClickRef,
}: {
  selectedZoneId: string;
  lastMarkerClickRef: React.MutableRefObject<string | null>;
}) {
  const map = useMap();

  useEffect(() => {
    if (lastMarkerClickRef.current === selectedZoneId) {
      lastMarkerClickRef.current = null;
      return;
    }
    map.closePopup();
  }, [map, selectedZoneId, lastMarkerClickRef]);

  return null;
}

function ZoneMarker({
  card,
  isSelected,
  lang,
  onSelectZone,
  lastMarkerClickRef,
}: {
  card: ZoneOverviewCard;
  isSelected: boolean;
  lang: Language;
  onSelectZone: (zoneId: string) => void;
  lastMarkerClickRef: React.MutableRefObject<string | null>;
}) {
  const t = TRANSLATIONS[lang];
  const label = lang === "hi" ? card.zone.name_hi : card.zone.name;
  const aqiText = card.aqi !== null ? String(card.aqi) : t.unavailableShort;
  const color = card.color || "#555B54";
  const labelPos = LABEL_POSITION[card.zone.id] ?? "bottom";
  const hasWind =
    card.wind_direction_10m !== null &&
    card.wind_direction_10m !== undefined &&
    card.wind_speed_10m !== null &&
    card.wind_speed_10m !== undefined;
  const flowAngle = hasWind ? ((card.wind_direction_10m as number) + 180) % 360 : 0;

  // Memoize DivIcon so Leaflet does not rebuild marker DOM unnecessarily mid-interaction
  const icon = useMemo(() => {
    const circleSize = isSelected ? 42 : 36;
    const windInline = hasWind
      ? `<span style="display:inline-flex;align-items:center;gap:2px;margin-left:5px;padding-left:5px;border-left:1px solid ${
          isSelected ? "rgba(247,245,240,0.35)" : "#DCD6C8"
        };font-family:'IBM Plex Mono',monospace;font-size:10px;">
           <svg width="11" height="11" viewBox="0 0 24 24" style="transform:rotate(${flowAngle}deg);flex-shrink:0;">
             <path d="M12 2L17 14L12 11L7 14L12 2Z" fill="${isSelected ? "#F7F5F0" : "#1E4D3B"}"/>
           </svg>
           ${card.wind_speed_10m}
         </span>`
      : "";

    const labelAnchorStyle =
      labelPos === "top"
        ? "bottom:44px;left:50%;transform:translateX(-50%);"
        : "top:44px;left:50%;transform:translateX(-50%);";

    const html = `
      <div style="position:relative;width:40px;height:40px;display:flex;align-items:center;justify-content:center;cursor:pointer;">
        <span class="vayu-marker-pulse" style="position:absolute;inset:0;border-radius:9999px;border:2px solid ${color};background:${color}30;"></span>
        <div style="position:relative;width:${circleSize}px;height:${circleSize}px;border-radius:9999px;background:${color};color:#F7F5F0;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:11px;font-family:'IBM Plex Mono',monospace;border:${
          isSelected ? "3px solid #1E4D3B" : "2px solid #F7F5F0"
        };box-shadow:0 4px 12px rgba(28,31,29,0.28);">
          ${aqiText}
        </div>
        <div style="position:absolute;${labelAnchorStyle}display:inline-flex;align-items:center;white-space:nowrap;padding:3px 8px;border-radius:6px;background:${
          isSelected ? "#1E4D3B" : "#F7F5F0"
        };color:${isSelected ? "#F7F5F0" : "#1C1F1D"};border:1px solid ${
          isSelected ? "#1E4D3B" : "#DCD6C8"
        };font-size:11px;font-weight:700;box-shadow:0 2px 8px rgba(28,31,29,0.16);pointer-events:auto;">
          <span>${label}</span>${windInline}
        </div>
      </div>
    `;

    return L.divIcon({
      className: "custom-zone-icon",
      html,
      iconSize: [40, 40],
      iconAnchor: [20, 20],
      popupAnchor: [0, -24],
    });
  }, [aqiText, color, flowAngle, hasWind, isSelected, label, labelPos, card.wind_speed_10m]);

  const accessibleLabel = `${label} — CPCB AQI ${aqiText}`;

  return (
    <Marker
      position={[card.zone.latitude, card.zone.longitude]}
      zIndexOffset={isSelected ? 500 : 100}
      icon={icon}
      title={accessibleLabel}
      alt={accessibleLabel}
      eventHandlers={{
        click: () => {
          lastMarkerClickRef.current = card.zone.id;
          onSelectZone(card.zone.id);
        },
      }}
    >
      <Popup>
        <div className="min-w-[220px] space-y-1.5 text-xs">
          <div className="font-bold text-ink">{label}</div>
          <div className="font-mono text-[11px] text-ink-muted">
            {card.zone.latitude.toFixed(4)}° N, {card.zone.longitude.toFixed(4)}° E
          </div>
          <div className="flex items-center justify-between border-t border-sand-border pt-1.5">
            <span className="text-ink-muted">CPCB AQI:</span>
            <span className="font-mono text-sm font-bold" style={{ color }}>
              {card.aqi !== null
                ? `${card.aqi} (${lang === "hi" ? card.category_hi : card.category})`
                : t.unavailableStatus}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-ink-muted">PM2.5 / PM10:</span>
            <span className="font-mono font-semibold text-ink">
              {card.pm2_5_current ?? "—"} / {card.pm10_current ?? "—"} µg/m³
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-ink-muted">{t.windSpeed}:</span>
            <span className="font-mono text-ink">
              {card.wind_speed_10m !== null && card.wind_speed_10m !== undefined
                ? `${card.wind_speed_10m} km/h · ${formatCompassDirection(
                    card.wind_direction_10m,
                    lang
                  )}`
                : t.unavailableShort}
            </span>
          </div>
          <div className="border-t border-sand-border pt-1 text-[10px] text-ink-muted">
            {lang === "hi" ? card.freshness.disclaimer_hi : card.freshness.disclaimer}
          </div>
        </div>
      </Popup>
    </Marker>
  );
}

export function BokaroMap({ lang, zones, selectedZoneId, onSelectZone }: BokaroMapProps) {
  const t = TRANSLATIONS[lang];
  const center: [number, number] = [23.715, 86.115];
  const lastMarkerClickRef = useRef<string | null>(null);

  const selectedCard = useMemo(
    () => zones.find((z) => z.zone.id === selectedZoneId) ?? zones[0],
    [zones, selectedZoneId]
  );

  return (
    <section
      aria-label={t.mapTitle}
      className="flex h-full flex-col rounded-2xl border border-sand-border bg-sand p-4 shadow-sm sm:p-5"
    >
      <div className="mb-3 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-sm font-bold text-ink sm:text-base">
            <MapIcon className="h-4 w-4 text-forest" />
            <h2>{t.mapTitle}</h2>
          </div>
          <p className="text-xs text-ink-muted">{t.mapSubtitle}</p>
        </div>

        {selectedCard && (
          <div className="flex flex-wrap items-center gap-3 rounded-lg border border-sand-border bg-parchment px-3 py-1.5 text-xs">
            <span className="inline-flex items-center gap-1 font-semibold text-ink">
              <Compass className="h-3.5 w-3.5 text-forest" />
              {t.windDirection}:{" "}
              <span className="font-mono">
                {formatCompassDirection(selectedCard.wind_direction_10m, lang)}
              </span>
            </span>
            <span className="font-mono text-ink-muted">
              {t.windSpeed}:{" "}
              {selectedCard.wind_speed_10m !== null && selectedCard.wind_speed_10m !== undefined
                ? `${selectedCard.wind_speed_10m} km/h`
                : t.unavailableShort}
            </span>
          </div>
        )}
      </div>

      <div className="relative h-[400px] w-full flex-1 overflow-hidden rounded-xl border border-sand-border sm:h-[440px]">
        <MapContainer
          center={center}
          zoom={11}
          scrollWheelZoom={false}
          attributionControl={false}
          className="h-full w-full"
        >
          <TileLayer url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" />
          <FitBokaroBoundsOnce zones={zones} />
          <ClosePopupOnExternalChange
            selectedZoneId={selectedZoneId}
            lastMarkerClickRef={lastMarkerClickRef}
          />
          {zones.map((card) => (
            <ZoneMarker
              key={card.zone.id}
              card={card}
              isSelected={card.zone.id === selectedZoneId}
              lang={lang}
              onSelectZone={onSelectZone}
              lastMarkerClickRef={lastMarkerClickRef}
            />
          ))}
        </MapContainer>

        {/* Custom Zero-Blue Map Attribution Pill */}
        <div className="pointer-events-auto absolute bottom-2 right-2 z-[400] rounded-md border border-sand-border bg-parchment/90 px-2 py-0.5 text-[10px] text-ink-muted shadow-sm">
          Map data &copy;{" "}
          <a
            href="https://www.openstreetmap.org/copyright"
            target="_blank"
            rel="noreferrer"
            className="font-semibold text-forest hover:underline"
          >
            OpenStreetMap
          </a>
        </div>
      </div>
    </section>
  );
}
