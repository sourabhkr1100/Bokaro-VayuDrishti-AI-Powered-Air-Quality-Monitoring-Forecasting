import { AlertCircle, CheckCircle2, ClipboardCheck, Shield } from "lucide-react";
import { TRANSLATIONS } from "../../locales/translations";
import type { AdvisoryResponse, Language } from "../../types/api";

interface AdvisoryPanelProps {
  lang: Language;
  advisory: AdvisoryResponse | null;
  isLoading: boolean;
  error: string | null;
}

const SEVERITY_LABELS: Record<string, { en: string; hi: string }> = {
  normal: { en: "NORMAL", hi: "सामान्य" },
  elevated: { en: "ELEVATED", hi: "सचेत" },
  high: { en: "HIGH", hi: "उच्च" },
  unavailable: { en: "UNAVAILABLE", hi: "अनुपलब्ध" },
};

export function AdvisoryPanel({ lang, advisory, isLoading, error }: AdvisoryPanelProps) {
  const t = TRANSLATIONS[lang];
  const disclaimerText =
    lang === "hi"
      ? advisory?.disclaimer_hi || t.advisoryDefaultDisclaimer
      : advisory?.disclaimer || t.advisoryDefaultDisclaimer;

  return (
    <section className="rounded-2xl border border-sand-border bg-sand p-4 shadow-sm sm:p-5">
      <div className="mb-4 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-sm font-bold text-ink sm:text-base">
            <ClipboardCheck className="h-4 w-4 text-forest" />
            <h2>{t.advisoryTitle}</h2>
          </div>
          <p className="text-xs text-ink-muted">{t.advisorySubtitle}</p>
        </div>

        <span className="inline-flex items-center gap-1.5 rounded-lg border border-forest/30 bg-forest/10 px-3 py-1 text-xs font-semibold text-forest">
          <Shield className="h-3.5 w-3.5 shrink-0" />
          <span>{disclaimerText}</span>
        </span>
      </div>

      {isLoading ? (
        <div className="h-32 animate-pulse rounded-xl border border-sand-border bg-parchment" />
      ) : error ? (
        <div className="rounded-xl border border-aqi-very-poor/30 bg-parchment p-4 text-sm text-aqi-very-poor">
          {error}
        </div>
      ) : !advisory || advisory.advisories.length === 0 ? (
        <div className="rounded-xl border border-sand-border bg-parchment p-4 text-sm text-ink-muted">
          {t.noDataMessage}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {advisory.advisories.map((item) => {
            const borderClass =
              item.severity === "high"
                ? "border-terracotta/50 bg-parchment"
                : item.severity === "elevated"
                ? "border-ochre/60 bg-parchment"
                : "border-sand-border bg-parchment";

            const badgeClass =
              item.severity === "high"
                ? "bg-terracotta text-parchment"
                : item.severity === "elevated"
                ? "bg-ochre text-ink"
                : item.severity === "normal"
                ? "bg-aqi-good text-parchment"
                : "bg-ink-muted text-parchment";

            const severityLabel = SEVERITY_LABELS[item.severity]?.[lang] ?? item.severity.toUpperCase();

            return (
              <div key={item.id} className={`rounded-xl border p-4 ${borderClass}`}>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    {item.severity === "normal" ? (
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-aqi-good" />
                    ) : (
                      <AlertCircle className="h-4 w-4 shrink-0 text-terracotta" />
                    )}
                    <h3 className="text-sm font-bold text-ink">
                      {lang === "hi" ? item.title_hi : item.title}
                    </h3>
                  </div>
                  <span className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase ${badgeClass}`}>
                    {severityLabel}
                  </span>
                </div>

                <p className="mt-2 text-xs leading-relaxed text-ink">
                  <strong className="text-forest">{t.recommendedAction}:</strong>{" "}
                  {lang === "hi" ? item.action_hi : item.action}
                </p>

                <div className="mt-2.5 rounded-lg border border-sand-border bg-sand/70 px-2.5 py-1.5 text-[11px] text-ink-muted">
                  <strong className="text-ink">{t.triggerLabel}:</strong>{" "}
                  {lang === "hi" ? item.trigger_reason_hi : item.trigger_reason}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
