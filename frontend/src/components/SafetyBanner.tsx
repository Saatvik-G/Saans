import React from "react";
import { useTranslation } from "react-i18next";
import type { EmergencyGuidanceCard } from "../types/api";

interface SafetyBannerProps {
  demoMode: boolean;
  isOffline: boolean;
  dataDeletedMessage: string | null;
  emergencyCard: EmergencyGuidanceCard | null;
  severeMode: boolean;
}

export const SafetyBanner: React.FC<SafetyBannerProps> = ({
  demoMode,
  isOffline,
  dataDeletedMessage,
  emergencyCard,
  severeMode,
}) => {
  const { t } = useTranslation();

  return (
    <div className="max-w-6xl mx-auto px-4 pt-3 space-y-2" aria-live="polite">
      {/* Persistent non-intrusive medical disclaimer */}
      <div
        role="note"
        aria-label="Medical disclaimer"
        className={`px-4 py-2.5 rounded-lg border text-xs md:text-sm flex items-start gap-2.5 ${
          severeMode
            ? "bg-slate-900 border-slate-600 text-slate-100"
            : "bg-slate-100 border-slate-300 text-slate-800"
        }`}
      >
        <span aria-hidden="true" className="font-bold">
          ℹ️
        </span>
        <span>{t("app.safetyDisclaimer")}</span>
      </div>

      {/* Demo mode banner */}
      {demoMode && (
        <div
          role="status"
          data-testid="demo-mode-banner"
          className={`px-4 py-2.5 rounded-lg border text-xs md:text-sm font-medium flex items-center gap-2.5 ${
            severeMode
              ? "bg-slate-900 border-yellow-400 text-yellow-300"
              : "bg-amber-50 border-amber-300 text-amber-950"
          }`}
        >
          <span aria-hidden="true">🧪</span>
          <span>{t("app.demoBanner")}</span>
        </div>
      )}

      {/* Offline mode banner */}
      {isOffline && (
        <div
          role="alert"
          className="px-4 py-2.5 rounded-lg border border-blue-400 bg-blue-50 text-blue-950 text-sm font-semibold"
        >
          📡 {t("app.offlineBanner")}
        </div>
      )}

      {/* Data deleted confirmation */}
      {dataDeletedMessage && (
        <div
          role="status"
          data-testid="data-deleted-banner"
          className="px-4 py-2.5 rounded-lg border border-emerald-500 bg-emerald-50 text-emerald-950 text-sm font-semibold"
        >
          ✅ {dataDeletedMessage}
        </div>
      )}

      {/* Emergency symptoms card for Severe/Hazardous days or sensitive groups */}
      {emergencyCard && emergencyCard.visible && (
        <section
          aria-labelledby="emergency-card-heading"
          data-testid="emergency-guidance-card"
          className={`p-4 rounded-xl border-2 ${
            severeMode
              ? "bg-slate-900 border-yellow-400 text-white"
              : "bg-rose-50 border-rose-700 text-rose-950"
          }`}
        >
          <h2 id="emergency-card-heading" className="text-base font-bold flex items-center gap-2">
            <span aria-hidden="true">🚑</span>
            <span>{emergencyCard.headline}</span>
          </h2>
          <ul className="mt-2 list-disc list-inside text-sm space-y-1">
            {emergencyCard.when_to_seek_help.map((symptom, idx) => (
              <li key={idx}>{symptom}</li>
            ))}
          </ul>
          <p className="mt-2 text-sm font-semibold">{emergencyCard.helpline_note}</p>
        </section>
      )}
    </div>
  );
};
