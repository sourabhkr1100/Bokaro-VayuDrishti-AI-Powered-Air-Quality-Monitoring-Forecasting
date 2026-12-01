import { useEffect, useRef, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertTriangle, BrainCircuit, CheckCircle2, Cpu, Database, ShieldAlert, X } from "lucide-react";
import { TRANSLATIONS } from "../../locales/translations";
import type { RetrainFeedback } from "../../hooks/useDashboardData";
import type { Language, ModelMetadataResponse } from "../../types/api";
import { formatReadableTimestamp } from "../../utils/formatters";

interface AiTransparencyDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  lang: Language;
  model: ModelMetadataResponse | null;
  isRetraining: boolean;
  retrainFeedback: RetrainFeedback;
  onRetrain: () => void;
}

export function AiTransparencyDrawer({
  isOpen,
  onClose,
  lang,
  model,
  isRetraining,
  retrainFeedback,
  onRetrain,
}: AiTransparencyDrawerProps) {
  const [targetTab, setTargetTab] = useState<"pm25" | "pm10">("pm25");
  const closeBtnRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (!isOpen) return;
    closeBtnRef.current?.focus();
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;
  const t = TRANSLATIONS[lang];

  const activeTarget = targetTab === "pm25" ? model?.metrics_pm25 : model?.metrics_pm10;
  const importanceData = (activeTarget?.feature_importance ?? []).slice(0, 10).map((item) => ({
    name: item.label,
    importancePct: Number((item.importance * 100).toFixed(2)),
  }));

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-ink/40 backdrop-blur-[2px]"
      role="dialog"
      aria-modal="true"
      aria-labelledby="ai-drawer-title"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="flex h-full w-full max-w-2xl flex-col overflow-y-auto border-l border-sand-border bg-parchment shadow-2xl">
        {/* Drawer Header */}
        <div className="sticky top-0 z-10 flex items-center justify-between border-b border-sand-border bg-parchment px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-forest text-parchment">
              <BrainCircuit className="h-5 w-5" />
            </div>
            <div>
              <h2 id="ai-drawer-title" className="text-base font-extrabold text-ink">
                {t.howAiWorks}
              </h2>
              <p className="text-xs text-ink-muted">
                {lang === "hi" ? "ऑडिट योग्य ML पाइपलाइन" : "Auditable ML Pipeline"} •{" "}
                {model?.zone_id ?? "—"}
              </p>
            </div>
          </div>
          <button
            ref={closeBtnRef}
            type="button"
            onClick={onClose}
            className="inline-flex items-center gap-1 rounded-lg border border-sand-border bg-sand px-3 py-1.5 text-xs font-semibold text-ink hover:border-forest"
          >
            <X className="h-4 w-4" />
            <span>{t.closeDrawer}</span>
          </button>
        </div>

        <div className="space-y-5 p-6">
          {/* Data Sources */}
          <div className="rounded-xl border border-sand-border bg-sand p-4">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-forest">
              <Database className="h-4 w-4" />
              <span>
                {lang === "hi"
                  ? "डेटा स्रोत एवं लीकेज सुरक्षा"
                  : "Data Sources & Leakage Guard"}
              </span>
            </div>
            <ul className="mt-2 space-y-1 text-xs text-ink">
              <li>• Open-Meteo Air Quality API (CAMS Atmospheric Estimates, 14-day window)</li>
              <li>• Open-Meteo Weather Forecast API (past 14 days + upcoming 48h NWP meteorology)</li>
              <li>• Contiguous 1-hour grid alignment, strictly causal lags, chronological 80/20 split</li>
            </ul>
          </div>

          {/* Training Details + Live Retrain */}
          <div className="rounded-xl border border-sand-border bg-sand p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-xs font-bold uppercase tracking-wider text-forest">
                {lang === "hi" ? "प्रशिक्षण विवरण एवं स्थिति" : "Training Provenance & Status"}
              </div>
              <button
                type="button"
                onClick={onRetrain}
                disabled={isRetraining}
                className="inline-flex items-center gap-1.5 rounded-lg bg-forest px-3 py-1.5 text-xs font-bold text-parchment hover:bg-forest-hover disabled:opacity-60"
              >
                <Cpu className={`h-3.5 w-3.5 ${isRetraining ? "animate-spin" : ""}`} />
                <span>{isRetraining ? t.retraining : t.retrainModel}</span>
              </button>
            </div>

            {retrainFeedback.status !== "idle" && (
              <div
                className={`mt-3 flex items-center gap-2 rounded-lg border px-3 py-2 text-xs ${
                  retrainFeedback.status === "success"
                    ? "border-aqi-good/40 bg-aqi-good/10 text-ink"
                    : retrainFeedback.status === "error"
                    ? "border-aqi-very-poor/40 bg-aqi-very-poor/10 text-aqi-very-poor"
                    : "border-ochre/40 bg-ochre/15 text-ink"
                }`}
              >
                {retrainFeedback.status === "success" ? (
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-aqi-good" />
                ) : (
                  <AlertTriangle className="h-4 w-4 shrink-0 text-terracotta" />
                )}
                <span>{retrainFeedback.message}</span>
              </div>
            )}

            {model ? (
              <dl className="mt-3 grid grid-cols-2 gap-3 text-xs sm:grid-cols-3">
                <div className="rounded-lg border border-sand-border bg-parchment p-2.5">
                  <dt className="text-ink-muted">Model Type</dt>
                  <dd className="mt-0.5 font-semibold text-ink">
                    {model.model_type}
                    <span
                      className={`mt-1 inline-block rounded px-1.5 py-0.5 text-[10px] font-bold ${
                        model.is_fallback_model
                          ? "bg-ochre/20 text-ink"
                          : "bg-forest/15 text-forest"
                      }`}
                    >
                      {model.is_fallback_model ? "Fallback Active" : "Primary Model"}
                    </span>
                  </dd>
                </div>
                <div className="rounded-lg border border-sand-border bg-parchment p-2.5">
                  <dt className="text-ink-muted">Train / Val Rows</dt>
                  <dd className="mt-0.5 font-mono font-bold text-ink">
                    {model.training_sample_count} / {model.validation_sample_count}
                  </dd>
                </div>
                <div className="rounded-lg border border-sand-border bg-parchment p-2.5">
                  <dt className="text-ink-muted">Runtime</dt>
                  <dd className="mt-0.5 font-mono font-bold text-ink">
                    {model.training_duration_ms ?? "—"} ms
                  </dd>
                </div>
                <div className="col-span-2 rounded-lg border border-sand-border bg-parchment p-2.5 sm:col-span-3">
                  <dt className="text-ink-muted">
                    Training Window (80%) &amp; Validation Window (20%)
                  </dt>
                  <dd className="mt-0.5 font-mono text-[11px] text-ink">
                    Train: {model.training_time_range ?? t.unavailableShort}
                    <br />
                    Val: {model.validation_time_range ?? t.unavailableShort}
                    <br />
                    Trained At: {formatReadableTimestamp(model.training_timestamp, lang, "UTC")}
                  </dd>
                </div>
              </dl>
            ) : (
              <p className="mt-2 text-xs text-ink-muted">{t.unavailableStatus}</p>
            )}
          </div>

          {/* Performance Metrics (1-step + Rolling Multi-step Backtest) */}
          {model?.model_status === "trained" && (
            <div className="rounded-xl border border-sand-border bg-sand p-4">
              <div className="mb-3 text-xs font-bold uppercase tracking-wider text-forest">
                {t.modelMetrics}
              </div>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                {[model.metrics_pm25, model.metrics_pm10].map((m) =>
                  m ? (
                    <div key={m.target} className="rounded-lg border border-sand-border bg-parchment p-3">
                      <div className="text-xs font-bold text-ink">{m.target} Holdout &amp; Recursive Backtest</div>
                      <div className="mt-2 grid grid-cols-3 gap-2 font-mono text-xs">
                        <div>
                          <span className="block text-[10px] text-ink-muted">1h MAE</span>
                          <span className="font-bold text-ink">{m.mae ?? t.unavailableShort}</span>
                        </div>
                        <div>
                          <span className="block text-[10px] text-ink-muted">1h RMSE</span>
                          <span className="font-bold text-ink">{m.rmse ?? t.unavailableShort}</span>
                        </div>
                        <div>
                          <span className="block text-[10px] text-ink-muted">1h R²</span>
                          <span className="font-bold text-forest">{m.r2 ?? t.unavailableShort}</span>
                        </div>
                      </div>
                      <div className="mt-2 grid grid-cols-2 gap-2 border-t border-sand-border pt-2 font-mono text-[11px]">
                        <div>
                          <span className="block text-[10px] text-ink-muted">
                            Recursive ({m.recursive_horizon_hours ?? 0}h) MAE
                          </span>
                          <span className="font-bold text-terracotta">
                            {m.recursive_val_mae ?? t.unavailableShort} µg/m³
                          </span>
                        </div>
                        <div>
                          <span className="block text-[10px] text-ink-muted">
                            Recursive RMSE
                          </span>
                          <span className="font-bold text-terracotta">
                            {m.recursive_val_rmse ?? t.unavailableShort} µg/m³
                          </span>
                        </div>
                      </div>
                      <div className="mt-1.5 border-t border-sand-border pt-1.5 font-mono text-[11px] text-ink-muted">
                        1h Persistence Baseline MAE: {m.baseline_mae ?? t.unavailableShort} µg/m³
                      </div>
                    </div>
                  ) : null
                )}
              </div>
            </div>
          )}

          {/* Real Feature Importance Chart (PM2.5 & PM10 switcher) */}
          <div className="rounded-xl border border-sand-border bg-sand p-4">
            <div className="mb-2 flex items-center justify-between gap-2">
              <div>
                <div className="text-xs font-bold uppercase tracking-wider text-forest">
                  {t.featureImportance} ({targetTab === "pm25" ? "PM2.5" : "PM10"}, %)
                </div>
                <div className="text-[11px] text-ink-muted">
                  Method:{" "}
                  {activeTarget?.feature_importance_method === "validation_permutation"
                    ? "Validation Permutation Importance"
                    : "XGBoost Gain Importance"}
                </div>
              </div>
              <div className="inline-flex rounded-md border border-sand-border bg-parchment p-0.5 text-[11px]">
                <button
                  type="button"
                  aria-pressed={targetTab === "pm25"}
                  onClick={() => setTargetTab("pm25")}
                  className={`rounded px-2 py-0.5 font-bold ${
                    targetTab === "pm25" ? "bg-forest text-parchment" : "text-ink-muted"
                  }`}
                >
                  PM2.5
                </button>
                <button
                  type="button"
                  aria-pressed={targetTab === "pm10"}
                  onClick={() => setTargetTab("pm10")}
                  className={`rounded px-2 py-0.5 font-bold ${
                    targetTab === "pm10" ? "bg-forest text-parchment" : "text-ink-muted"
                  }`}
                >
                  PM10
                </button>
              </div>
            </div>

            {importanceData.length === 0 ? (
              <p className="text-xs text-ink-muted">{t.featureImportanceUnavailable}</p>
            ) : (
              <div className="h-[290px] w-full rounded-lg border border-sand-border bg-parchment p-2">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={importanceData}
                    layout="vertical"
                    margin={{ top: 6, right: 20, left: 10, bottom: 6 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#DCD6C8" />
                    <XAxis
                      type="number"
                      tick={{ fill: "#555B54", fontSize: 11 }}
                      stroke="#DCD6C8"
                      unit="%"
                    />
                    <YAxis
                      type="category"
                      dataKey="name"
                      width={205}
                      tick={{ fill: "#1C1F1D", fontSize: 11 }}
                      stroke="#DCD6C8"
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#F7F5F0",
                        borderColor: "#DCD6C8",
                        borderRadius: "8px",
                        fontSize: "12px",
                        color: "#1C1F1D",
                      }}
                    />
                    <Bar
                      dataKey="importancePct"
                      name={lang === "hi" ? "महत्व (%)" : "Relative Importance (%)"}
                      fill="#1E4D3B"
                      radius={[0, 4, 4, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          {/* Model Limitations */}
          <div className="rounded-xl border border-terracotta/30 bg-sand p-4">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-terracotta">
              <ShieldAlert className="h-4 w-4" />
              <span>{t.modelLimitations}</span>
            </div>
            <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-ink">
              {(model?.limitations ?? []).map((lim, idx) => (
                <li key={idx}>• {lim}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
