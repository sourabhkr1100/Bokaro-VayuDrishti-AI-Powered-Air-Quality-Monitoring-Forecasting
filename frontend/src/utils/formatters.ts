import type { Language } from "../types/api";

export function formatShortHour(isoTimestamp: string): string {
  if (!isoTimestamp) return "";
  const parts = isoTimestamp.split("T");
  if (parts.length !== 2) return isoTimestamp;
  const [, month, day] = parts[0].split("-");
  const timePart = parts[1].slice(0, 5);
  if (!month || !day) return isoTimestamp;
  return `${day}/${month} ${timePart}`;
}

export function formatReadableTimestamp(
  isoTimestamp: string | null | undefined,
  lang: Language = "en",
  tzLabel = "IST"
): string {
  if (!isoTimestamp) return "—";
  const parts = isoTimestamp.split("T");
  if (parts.length !== 2) return `${isoTimestamp} ${tzLabel}`.trim();
  const [year, monthStr, dayStr] = parts[0].split("-");
  const timePart = parts[1].slice(0, 5);
  const monthsEn = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const monthsHi = ["जन", "फ़र", "मार्च", "अप्रैल", "मई", "जून", "जुल", "अग", "सित", "अक्तू", "नव", "दिस"];
  const monthIdx = Number(monthStr) - 1;
  const monthLabel =
    monthIdx >= 0 && monthIdx < 12
      ? lang === "hi"
        ? monthsHi[monthIdx]
        : monthsEn[monthIdx]
      : monthStr;
  return `${dayStr} ${monthLabel} ${year}, ${timePart} ${tzLabel}`.trim();
}

export function formatCompassDirection(deg: number | null | undefined, lang: Language = "en"): string {
  if (deg === null || deg === undefined || Number.isNaN(deg)) {
    return lang === "hi" ? "अनुपलब्ध" : "Unavailable";
  }
  const dirsEn = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
  const dirsHi = ["उत्तर", "उ-पू", "पूर्व", "द-पू", "दक्षिण", "द-प", "पश्चिम", "उ-प"];
  const idx = Math.floor((deg + 22.5) / 45) % 8;
  const label = lang === "hi" ? dirsHi[idx] : dirsEn[idx];
  return `${label} (${Math.round(deg)}°)`;
}

export function formatAge(seconds: number | null | undefined, lang: Language = "en"): string {
  if (seconds === null || seconds === undefined) return "";
  if (seconds < 60) return lang === "hi" ? `${seconds} से पहले` : `${seconds}s ago`;
  const mins = Math.floor(seconds / 60);
  return lang === "hi" ? `${mins} मि पहले` : `${mins}m ago`;
}
