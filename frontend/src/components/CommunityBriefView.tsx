import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import type { CommunityBriefResponse } from "../types/api";
import { ImpactExplanationDrawer } from "./ImpactExplanationModal";

interface CommunityBriefViewProps {
  brief: CommunityBriefResponse;
  householdsCount: number;
  onChangeHouseholdsCount: (count: number) => void;
  darkMode: boolean;
  severeMode: boolean;
}

export const CommunityBriefView: React.FC<CommunityBriefViewProps> = ({
  brief,
  householdsCount,
  onChangeHouseholdsCount,
  darkMode,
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
      className={`p-6 border-2 space-y-5 ${
        severeMode
          ? "bg-slate-900 border-yellow-400 text-white"
          : darkMode
            ? "bg-night-surface border-night-border text-night-text"
            : "bg-paper-card border-ink text-ink"
      }`}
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
            className={`min-h-[44px] px-4 py-2 text-xs font-mono font-bold uppercase tracking-wider border-2 transition ${
              severeMode
                ? "border-yellow-400 bg-yellow-400 text-slate-950"
                : darkMode
                  ? "border-teal-400 bg-teal-400 text-slate-950"
                  : "border-ink bg-ink text-paper hover:bg-ink-muted"
            }`}
          >
            {copied ? t("community.copied") : t("community.copyBriefBtn")}
          </button>

          <button
            type="button"
            onClick={() => window.print()}
            className={`min-h-[44px] px-4 py-2 text-xs font-mono font-bold uppercase tracking-wider border transition ${
              severeMode
                ? "border-slate-500 bg-slate-800 text-white"
                : darkMode
                  ? "border-night-border bg-night text-night-text"
                  : "border-ink bg-paper text-ink hover:bg-paper-warm"
            }`}
          >
            {t("community.printBriefBtn")}
          </button>
        </div>
      </div>

      {/* School Outdoor Activity Advisory Banner */}
      <div
        data-testid="school-advisory-banner"
        className={`p-4 border-l-4 text-sm font-semibold ${
          severeMode
            ? "bg-slate-950 border-yellow-400 text-yellow-200"
            : darkMode
              ? "bg-night border-amber-400 text-amber-200"
              : "bg-paper-warm border-ink text-ink"
        }`}
      >
        <span className="font-mono text-xs uppercase mr-2">[SCHOOL BULLETIN]</span>
        {brief.school_outdoor_advisory}
      </div>

      {/* Interactive N-Household Slider + Collective Impact Metrics */}
      <div
        className={`p-5 border ${
          severeMode
            ? "bg-slate-950 border-slate-700"
            : darkMode
              ? "bg-night border-night-border"
              : "bg-paper border-ink"
        }`}
      >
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
            <div className="flex justify-between text-xs font-mono opacity-75 mt-1">
              <span>10 homes</span>
              <span>250 (1 RWA block)</span>
              <span>1,000 (Full society/school)</span>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="p-3.5 border border-current/40">
              <div className="text-xs font-mono font-bold uppercase opacity-80">
                {t("community.co2Saved")}
              </div>
              <div data-testid="community-co2-saved" className="font-mono text-2xl font-extrabold">
                {brief.weekly_co2_avoided_kg} kg
              </div>
            </div>

            <div className="p-3.5 border border-current/40">
              <div className="text-xs font-mono font-bold uppercase opacity-80">
                {t("community.pm25Saved")}
              </div>
              <div data-testid="community-pm25-saved" className="font-mono text-2xl font-extrabold">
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
          darkMode={darkMode}
          severeMode={severeMode}
        />
      </div>

      {/* 5 Collective Actions Almanac Dispatch */}
      <ol className="divide-y divide-current/25 border-t border-current/30">
        {brief.collective_actions.map((act) => (
          <li key={act.order} className="py-4 grid grid-cols-1 md:grid-cols-12 gap-3 items-start">
            <div className="md:col-span-3 font-mono text-xs font-bold uppercase">
              <div>RESOLUTION 0{act.order}</div>
              <div className="opacity-75 mt-0.5">{act.target_group}</div>
            </div>
            <div className="md:col-span-6">
              <h3 className="font-serif text-base font-bold">{act.title}</h3>
              <p className="mt-1 text-sm leading-relaxed">{act.description}</p>
            </div>
            <div className="md:col-span-3 text-xs font-mono border-l-2 border-current/40 pl-3">
              <div className="font-bold uppercase">Field Check:</div>
              <div className="mt-0.5">{act.verification_tip}</div>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
};
