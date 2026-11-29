import React from "react";
import { useTranslation } from "react-i18next";
import type { EmergencyGuidanceCard } from "../types/api";

interface SafetyBannerProps {
  demoMode: boolean;
  isOffline: boolean;
  dataDeletedMessage: string | null;
  emergencyCard: EmergencyGuidanceCard | null;
  darkMode: boolean;
  severeMode: boolean;
}

export const SafetyBanner: React.FC<SafetyBannerProps> = ({
  demoMode,
  isOffline,
  dataDeletedMessage,
  emergencyCard,
  darkMode,
  severeMode,
}) => {
  const { t } = useTranslation();

  return (
    <div className="max-w-6xl mx-auto px-4 pt-4 space-y-2.5" aria-live="polite">
      {/* Persistent non-intrusive medical disclaimer */}
      <div
        role="note"
        aria-label="Medical disclaimer"
        className={`px-4 py-2.5 border text-xs md:text-sm flex items-start gap-3 ${
          severeMode
            ? "bg-slate-900 border-slate-500 text-slate-100"
            : darkMode
              ? "bg-night-surface border-night-border text-night-text"
              : "bg-paper-warm border-paper-border text-ink"
        }`}
      >
        <span className="font-mono font-bold uppercase text-xs px-1.5 py-0.5 border border-current shrink-0">
          NOTE
        </span>
        <span>{t("app.safetyDisclaimer")}</span>
      </div>

      {/* Demo mode banner */}
      {demoMode && (
        <div
          role="status"
          data-testid="demo-mode-banner"
          className={`px-4 py-2.5 border text-xs md:text-sm font-medium flex items-start gap-3 ${
            severeMode
              ? "bg-slate-900 border-yellow-400 text-yellow-300"
              : darkMode
                ? "bg-night-surface border-amber-500/70 text-amber-200"
                : "bg-amber-50/90 border-amber-800/40 text-amber-950"
          }`}
        >
          <span className="font-mono font-bold uppercase text-xs px-1.5 py-0.5 border border-current shrink-0">
            REF
          </span>
          <span>{t("app.demoBanner")}</span>
        </div>
      )}

      {/* Offline mode banner */}
      {isOffline && (
        <div
          role="alert"
          className="px-4 py-2.5 border-2 border-teal-900 bg-teal-50 text-teal-950 text-sm font-semibold"
        >
          [OFFLINE DISPATCH] {t("app.offlineBanner")}
        </div>
      )}

      {/* Data deleted confirmation */}
      {dataDeletedMessage && (
        <div
          role="status"
          data-testid="data-deleted-banner"
          className="px-4 py-2.5 border-2 border-verdigris bg-verdigris-light text-ink text-sm font-semibold"
        >
          [ERASED] {dataDeletedMessage}
        </div>
      )}

      {/* Emergency symptoms card for Severe/Hazardous days or sensitive groups */}
      {emergencyCard && emergencyCard.visible && (
        <section
          aria-labelledby="emergency-card-heading"
          data-testid="emergency-guidance-card"
          className={`p-4 border-2 ${
            severeMode
              ? "bg-slate-900 border-yellow-400 text-white"
              : darkMode
                ? "bg-rose-950/50 border-rose-400 text-rose-100"
                : "bg-rose-50 border-rose-900 text-rose-950"
          }`}
        >
          <h2
            id="emergency-card-heading"
            className="font-serif text-base font-bold flex items-center gap-2"
          >
            <span className="font-mono text-xs uppercase px-1.5 py-0.5 border border-current">
              CLINICAL ALERT
            </span>
            <span>{emergencyCard.headline}</span>
          </h2>
          <ul className="mt-2 list-disc list-inside text-sm space-y-1">
            {emergencyCard.when_to_seek_help.map((symptom, idx) => (
              <li key={idx}>{symptom}</li>
            ))}
          </ul>
          <p className="mt-2 text-sm font-mono font-bold">{emergencyCard.helpline_note}</p>
        </section>
      )}
    </div>
  );
};
