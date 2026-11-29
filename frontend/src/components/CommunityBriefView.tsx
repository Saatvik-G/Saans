import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import type { CommunityBriefResponse } from "../types/api";
import {
  BUTTON_BASE,
  PANEL_SURFACE,
  PRIMARY_FILL,
  SECONDARY_FILL,
  themed,
  type ThemeFlags,
} from "../utils/theme";
import { CommunityResolutionsList } from "./CommunityResolutionsList";
import { ImpactExplanationDrawer } from "./ImpactExplanationModal";

interface CommunityBriefViewProps {
  brief: CommunityBriefResponse;
  householdsCount: number;
  onChangeHouseholdsCount: (count: number) => void;
  darkMode: boolean;
  severeMode: boolean;
}

const COPY_FEEDBACK_MS = 3000;

const ImpactCounter: React.FC<{ label: string; value: string; testId: string }> = ({
  label,
  value,
  testId,
}) => (
  <div className="p-3.5 border border-current/40">
    <div className="text-xs font-mono font-bold uppercase opacity-80">{label}</div>
    <div data-testid={testId} className="font-mono text-2xl font-extrabold">
      {value}
    </div>
  </div>
);

export const CommunityBriefView: React.FC<CommunityBriefViewProps> = ({
  brief,
  householdsCount,
  onChangeHouseholdsCount,
  darkMode,
  severeMode,
}) => {
  const { t } = useTranslation();
  const theme: ThemeFlags = { darkMode, severeMode };
  const [copied, setCopied] = useState(false);
  const totalPm25 = brief.weekly_pm25_avoided_g + brief.waste_burning_pm25_avoided_g;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(brief.shareable_text);
      setCopied(true);
      setTimeout(() => setCopied(false), COPY_FEEDBACK_MS);
    } catch {
      setCopied(true);
    }
  };

  return (
    <section
      id="section-community"
      aria-labelledby="community-heading"
      className={`p-6 border-2 space-y-5 ${themed(PANEL_SURFACE, theme)}`}
    >
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b pb-3 border-current/20">
        <div>
          <h2 id="community-heading" className="font-serif text-xl md:text-2xl font-bold">
            {t("community.heading")} — {brief.location.city}
          </h2>
          <p className="text-xs mt-1 opacity-85">{t("community.subheading")}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => void handleCopy()}
            data-testid="copy-community-brief-btn"
            className={`${BUTTON_BASE} px-4 py-2 border-2 ${themed(PRIMARY_FILL, theme)}`}
          >
            {copied ? t("community.copied") : t("community.copyBriefBtn")}
          </button>
          <button
            type="button"
            onClick={() => window.print()}
            className={`${BUTTON_BASE} px-4 py-2 border ${themed(SECONDARY_FILL, theme)}`}
          >
            {t("community.printBriefBtn")}
          </button>
        </div>
      </div>

      <div
        data-testid="school-advisory-banner"
        className="p-4 border-l-4 border-current text-sm font-semibold"
      >
        <span className="font-mono text-xs uppercase mr-2">[SCHOOL BULLETIN]</span>
        {brief.school_outdoor_advisory}
      </div>

      <div className="p-5 border border-current/40">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-6">
          <div className="flex-1">
            <label
              htmlFor="community-households-slider"
              className="block text-xs font-mono uppercase font-bold mb-1"
            >
              {t("community.sliderLabel")}:{" "}
              <span data-testid="community-households-count" className="text-lg font-extrabold">
                {householdsCount}
              </span>
            </label>
            <input
              id="community-households-slider"
              type="range"
              min={10}
              max={1000}
              step={10}
              value={householdsCount}
              onChange={(e) => onChangeHouseholdsCount(Number(e.target.value))}
              className="w-full h-3 accent-verdigris cursor-pointer"
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <ImpactCounter
              label={t("community.co2Saved")}
              value={`${brief.weekly_co2_avoided_kg} kg`}
              testId="community-co2-saved"
            />
            <ImpactCounter
              label={t("community.pm25Saved")}
              value={`${totalPm25.toFixed(1)} g`}
              testId="community-pm25-saved"
            />
          </div>
        </div>

        <ImpactExplanationDrawer
          id="community-collective"
          formula={brief.formula}
          assumptions={brief.assumptions}
          confidence={brief.confidence}
          darkMode={darkMode}
          severeMode={severeMode}
        />
      </div>

      <CommunityResolutionsList actions={brief.collective_actions} />
    </section>
  );
};
