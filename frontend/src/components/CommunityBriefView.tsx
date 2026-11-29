import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import type { CommunityBriefResponse } from "../types/api";
import { ImpactExplanationDrawer } from "./ImpactExplanationModal";

interface CommunityBriefViewProps {
  brief: CommunityBriefResponse;
  householdsCount: number;
  onChangeHouseholdsCount: (count: number) => void;
  severeMode: boolean;
}

export const CommunityBriefView: React.FC<CommunityBriefViewProps> = ({
  brief,
  householdsCount,
  onChangeHouseholdsCount,
  severeMode,
}) => {
  const { t } = useTranslation();
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(brief.shareable_text);
      setCopied(true);
      setTimeout(() => setCopied(false), 3000);
    } catch {
      setCopied(true);
    }
  };

  return (
    <section
      id="section-community"
      aria-labelledby="community-heading"
      className={`p-6 rounded-2xl border shadow-sm space-y-5 ${
        severeMode
          ? "bg-slate-900 border-yellow-400 text-white"
          : "bg-white border-slate-200 text-slate-900"
      }`}
    >
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 id="community-heading" className="text-xl font-extrabold">
            🏘️ {t("community.heading")} — {brief.location.city}
          </h2>
          <p className={`text-xs mt-1 ${severeMode ? "text-slate-300" : "text-slate-600"}`}>
            {t("community.subheading")}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => void handleCopy()}
            data-testid="copy-community-brief-btn"
            className={`min-h-[44px] px-4 py-2 rounded-xl text-xs font-bold border transition ${
              severeMode
                ? "border-yellow-400 bg-yellow-400 text-slate-950"
                : "border-teal-800 bg-teal-800 text-white hover:bg-teal-900"
            }`}
          >
            📋 {copied ? t("community.copied") : t("community.copyBriefBtn")}
          </button>

          <button
            type="button"
            onClick={() => window.print()}
            className={`min-h-[44px] px-4 py-2 rounded-xl text-xs font-bold border transition ${
              severeMode
                ? "border-slate-600 bg-slate-800 text-white"
                : "border-slate-300 bg-slate-100 text-slate-900 hover:bg-slate-200"
            }`}
          >
            🖨️ {t("community.printBriefBtn")}
          </button>
        </div>
      </div>

      {/* School Outdoor Activity Advisory Banner */}
      <div
        data-testid="school-advisory-banner"
        className={`p-4 rounded-xl border-2 text-sm font-semibold ${
          severeMode
            ? "bg-slate-950 border-yellow-400 text-yellow-200"
            : "bg-amber-50 border-amber-600 text-amber-950"
        }`}
      >
        🏫 {brief.school_outdoor_advisory}
      </div>

      {/* Interactive N-Household Slider + Collective Impact Metrics */}
      <div
        className={`p-5 rounded-xl border ${
          severeMode ? "bg-slate-950 border-slate-700" : "bg-slate-50 border-slate-200"
        }`}
      >
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div className="flex-1">
            <label htmlFor="community-households-slider" className="block text-sm font-bold mb-1">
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
              className="w-full h-3 accent-teal-700 cursor-pointer"
            />
            <div className="flex justify-between text-xs opacity-75 mt-1">
              <span>10 households</span>
              <span>250 (1 RWA block)</span>
              <span>1,000 (Full society/school)</span>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div
              className={`p-3.5 rounded-xl border ${
                severeMode ? "bg-slate-900 border-emerald-400" : "bg-white border-slate-300"
              }`}
            >
              <div className="text-xs font-bold uppercase opacity-80">
                {t("community.co2Saved")}
              </div>
              <div
                data-testid="community-co2-saved"
                className="text-2xl font-extrabold text-emerald-700 dark:text-emerald-400"
              >
                {brief.weekly_co2_avoided_kg} kg
              </div>
            </div>

            <div
              className={`p-3.5 rounded-xl border ${
                severeMode ? "bg-slate-900 border-emerald-400" : "bg-white border-slate-300"
              }`}
            >
              <div className="text-xs font-bold uppercase opacity-80">
                {t("community.pm25Saved")}
              </div>
              <div
                data-testid="community-pm25-saved"
                className="text-2xl font-extrabold text-emerald-700 dark:text-emerald-400"
              >
                {(brief.weekly_pm25_avoided_g + brief.waste_burning_pm25_avoided_g).toFixed(1)} g
              </div>
            </div>
          </div>
        </div>

        <ImpactExplanationDrawer
          id="community-collective"
          formula={brief.formula}
          assumptions={brief.assumptions}
          confidence={brief.confidence}
          severeMode={severeMode}
        />
      </div>

      {/* 5 Collective Actions List */}
      <ol className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
        {brief.collective_actions.map((act) => (
          <li
            key={act.order}
            className={`p-4 rounded-xl border ${
              severeMode ? "bg-slate-950 border-slate-700" : "bg-slate-50 border-slate-200"
            }`}
          >
            <div className="flex items-center justify-between text-xs font-bold">
              <span className="px-2 py-0.5 rounded bg-teal-800 text-white">
                Action #{act.order}
              </span>
              <span className="opacity-80">{act.target_group}</span>
            </div>
            <h3 className="mt-2 text-base font-bold">{act.title}</h3>
            <p className="mt-1 text-sm opacity-90">{act.description}</p>
            <p className="mt-2 text-xs font-semibold text-teal-800 dark:text-yellow-300">
              ✓ Verification: {act.verification_tip}
            </p>
          </li>
        ))}
      </ol>
    </section>
  );
};
