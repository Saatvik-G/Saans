import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import type { PersonalizedPlanResponse, TimeOfDaySlot } from "../types/api";
import { ImpactExplanationDrawer } from "./ImpactExplanationModal";

interface DailyPlanViewProps {
  plan: PersonalizedPlanResponse;
  darkMode: boolean;
  severeMode: boolean;
  simpleMode: boolean;
}

const TIME_SLOTS: Array<TimeOfDaySlot | "all"> = [
  "all",
  "morning",
  "commute",
  "daytime",
  "evening",
  "night",
];

const SLOT_CLOCK_LABELS: Record<TimeOfDaySlot, string> = {
  morning: "06:00 – 09:00",
  commute: "09:00 – 11:00",
  daytime: "13:00 – 16:00",
  evening: "17:30 – 21:00",
  night: "21:30 – 06:00",
};

export const DailyPlanView: React.FC<DailyPlanViewProps> = ({
  plan,
  darkMode,
  severeMode,
  simpleMode,
}) => {
  const { t } = useTranslation();
  const [selectedSlot, setSelectedSlot] = useState<TimeOfDaySlot | "all">("all");

  const { impact_summary: impact } = plan;
  const displayedActions = severeMode
    ? plan.severe_day_top_actions
    : selectedSlot === "all"
      ? plan.actions
      : plan.actions.filter((a) => a.time_of_day === selectedSlot);

  return (
    <section
      id="section-plan"
      aria-labelledby="plan-heading"
      className={`p-6 border-2 space-y-6 ${
        severeMode
          ? "bg-slate-900 border-yellow-400 text-white"
          : darkMode
            ? "bg-night-surface border-night-border text-night-text"
            : "bg-paper-card border-ink text-ink"
      }`}
    >
      <div className="border-b pb-3 border-current/20 flex flex-col md:flex-row md:items-baseline md:justify-between gap-2">
        <h2 id="plan-heading" className="font-serif text-xl md:text-2xl font-bold">
          {severeMode ? t("plan.severeHeading") : t("plan.heading")}
        </h2>
        <p className="text-xs font-mono opacity-80">
          IMPACT ENGINE v{impact.constants_version} • DISPATCH: {plan.generation_source}
        </p>
      </div>

      {/* Deterministic Impact Almanac Ledger (3 Editorial Columns) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-0 border-2 border-current divide-y lg:divide-y-0 lg:divide-x divide-current/30">
        {/* 1. 24-Hour Personal PM2.5 Exposure Score */}
        <div data-testid="exposure-score-card" className="p-5">
          <h3 className="text-xs font-mono font-bold uppercase tracking-wider">
            {t("plan.exposureCardTitle")}
          </h3>
          <div className="mt-3 flex items-baseline justify-between gap-2">
            <div>
              <div className="text-xs font-mono opacity-75">{t("plan.beforePlan")}</div>
              <div className="font-mono text-xl font-bold line-through opacity-80">
                {impact.baseline_pm25_exposure_ugm3} µg/m³
              </div>
            </div>
            <div className="font-mono text-xl font-bold" aria-hidden="true">
              →
            </div>
            <div>
              <div className="text-xs font-mono font-bold">{t("plan.afterPlan")}</div>
              <div data-testid="post-plan-pm25" className="font-mono text-3xl font-extrabold">
                {impact.post_plan_pm25_exposure_ugm3} <span className="text-xs">µg/m³</span>
              </div>
            </div>
          </div>
          <div className="mt-2 font-mono text-sm font-bold">
            {t("plan.totalReduction")}:{" "}
            <span data-testid="total-reduction-pct">{impact.total_exposure_reduction_pct}%</span>{" "}
            <span className="text-xs font-normal">
              ({impact.exposure_reduction_range_pct[0]}%–
              {impact.exposure_reduction_range_pct[1]}%)
            </span>
          </div>

          <ImpactExplanationDrawer
            id="overall-exposure"
            formula={impact.exposure_formula}
            assumptions={impact.exposure_assumptions}
            confidence={impact.confidence}
            darkMode={darkMode}
            severeMode={severeMode}
          />
        </div>

        {/* 2. Room Filtration & CADR Sizing + Indoor Plants Myth Note */}
        <div className="p-5">
          <h3 className="text-xs font-mono font-bold uppercase tracking-wider">
            {t("plan.cadrTitle")}
          </h3>
          <div className="mt-2 font-mono text-sm space-y-1">
            <div>
              Required CADR ({plan.profile.room_area_sqft} sq ft):{" "}
              <strong data-testid="recommended-cadr">{impact.recommended_cadr_m3h} m³/h</strong>
            </div>
            <div>
              Filtration Turnover: <strong>{impact.room_ach_with_filtration} ACH</strong>
            </div>
          </div>
          <p
            data-testid="indoor-plant-myth-note"
            className={`mt-3 p-3 text-xs font-medium border ${
              severeMode
                ? "bg-slate-950 border-yellow-400 text-yellow-200"
                : darkMode
                  ? "bg-night border-amber-500/60 text-amber-200"
                  : "bg-paper-warm border-ink text-ink"
            }`}
          >
            {plan.indoor_plant_myth_note}
          </p>
        </div>

        {/* 3. Weekly Low-Emission Transport & Communication Heuristic */}
        <div className="p-5">
          <h3 className="text-xs font-mono font-bold uppercase tracking-wider">
            {t("plan.transportTitle")}
          </h3>
          <div className="mt-2 font-mono text-sm space-y-1">
            <div>
              Mode Shift:{" "}
              <strong className="uppercase">
                {impact.transport_impact.from_mode} → {impact.transport_impact.to_mode}
              </strong>{" "}
              ({impact.transport_impact.weekly_distance_km} km/wk)
            </div>
            <div>
              CO2 Avoided:{" "}
              <strong data-testid="co2-avoided-kg">
                {impact.transport_impact.co2_avoided_kg_per_week} kg/week
              </strong>{" "}
              • PM2.5: <strong>{impact.transport_impact.pm25_avoided_g_per_week} g/week</strong>
            </div>
          </div>

          <div
            className={`mt-3 p-2.5 border text-xs ${
              severeMode
                ? "bg-slate-950 border-slate-600 text-slate-200"
                : darkMode
                  ? "bg-night border-night-border text-night-muted"
                  : "bg-paper border-paper-border text-ink-muted"
            }`}
          >
            <div className="font-mono font-bold uppercase">{t("plan.heuristicTitle")}:</div>
            <div className="mt-0.5 font-mono">
              {impact.cigarette_heuristic.baseline_cigarettes_per_day} →{" "}
              <strong>{impact.cigarette_heuristic.post_plan_cigarettes_per_day}</strong> cig-eq/day
              ({impact.cigarette_heuristic.cigarettes_avoided_per_day} avoided)
            </div>
            <p className="mt-1 text-[11px]">{impact.cigarette_heuristic.heuristic_disclaimer}</p>
          </div>

          <ImpactExplanationDrawer
            id="transport-emission"
            formula={impact.transport_impact.formula}
            assumptions={impact.transport_impact.assumptions}
            confidence={impact.transport_impact.confidence}
            citation={impact.transport_impact.citation}
            darkMode={darkMode}
            severeMode={severeMode}
          />
        </div>
      </div>

      {/* Time-of-day filter tabs */}
      {!severeMode && (
        <div
          role="tablist"
          aria-label="Filter timetable by time of day"
          className="flex flex-wrap gap-1.5"
        >
          {TIME_SLOTS.map((slot) => {
            const active = selectedSlot === slot;
            const label = slot === "all" ? t("plan.allSections") : t(`plan.slots.${slot}`);
            return (
              <button
                key={slot}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setSelectedSlot(slot)}
                className={`min-h-[44px] px-3.5 py-2 text-xs font-mono font-bold uppercase border transition ${
                  active
                    ? darkMode
                      ? "bg-teal-400 text-slate-950 border-teal-400"
                      : "bg-ink text-paper border-ink"
                    : darkMode
                      ? "bg-night text-night-text border-night-border hover:bg-slate-800"
                      : "bg-paper text-ink border-ink/50 hover:bg-paper-warm"
                }`}
              >
                {label}
              </button>
            );
          })}
        </div>
      )}

      {/* Editorial Morning -> Night Timeline with Left/Right Margin Impact Annotations */}
      <div
        data-testid="plan-actions-grid"
        className="border-t-2 border-current divide-y-2 divide-current/25"
      >
        {displayedActions.map((act, index) => (
          <article
            key={act.action_id}
            data-testid={`action-card-${act.action_id}`}
            className="py-6 grid grid-cols-1 lg:grid-cols-12 gap-6 items-start"
          >
            {/* Left Margin: Chronological Timetable Spine */}
            <div className="lg:col-span-3 space-y-1">
              <div className="font-mono text-xs font-bold uppercase tracking-widest opacity-75">
                ENTRY 0{index + 1} • {SLOT_CLOCK_LABELS[act.time_of_day]}
              </div>
              <div className="font-serif text-lg font-bold uppercase">
                {t(`plan.slots.${act.time_of_day}`)}
              </div>
              <div
                className={`inline-block px-2 py-0.5 text-[11px] font-mono font-bold uppercase border ${
                  severeMode
                    ? "border-yellow-400 bg-yellow-400 text-slate-950"
                    : darkMode
                      ? "border-teal-400 text-teal-300"
                      : "border-ink bg-paper-warm text-ink"
                }`}
              >
                {t(`plan.categories.${act.action_category}`)}
              </div>
              <div className="text-xs font-mono pt-1">
                Cost: <strong>{act.cost_inr_band}</strong> • Effort:{" "}
                <strong className="uppercase">{act.effort}</strong>
              </div>
            </div>

            {/* Center Column: Field Guide Narrative & Steps */}
            <div className="lg:col-span-5 space-y-2.5">
              <h3 className="font-serif text-lg md:text-xl font-bold leading-snug">{act.title}</h3>
              <p className="text-sm leading-relaxed">{act.why}</p>

              <div className="pt-1">
                <h4 className="text-xs font-mono font-bold uppercase tracking-wider opacity-80">
                  {t("plan.stepsHeading")}:
                </h4>
                <ol className="mt-1.5 list-decimal list-inside text-sm space-y-1">
                  {(simpleMode ? act.steps.slice(0, 2) : act.steps).map((step, idx) => (
                    <li key={idx}>{step}</li>
                  ))}
                </ol>
              </div>
            </div>

            {/* Right Margin Annotation: Big Monospace Impact Figure & Disclosure */}
            <div
              className={`lg:col-span-4 p-4 border-l-4 ${
                severeMode
                  ? "bg-slate-950 border-yellow-400"
                  : darkMode
                    ? "bg-night border-teal-400"
                    : "bg-paper-warm border-verdigris"
              }`}
            >
              <div className="text-[11px] font-mono font-bold uppercase tracking-wider opacity-80">
                MEASURED MARGIN IMPACT
              </div>
              <div className="mt-1 font-mono text-3xl font-extrabold tracking-tight">
                -{act.impact.reduction_pct}%
              </div>
              <div className="font-mono text-xs font-bold mt-0.5">
                {act.impact.baseline_value} → {act.impact.post_action_value} {act.impact.unit}
              </div>
              {!simpleMode && <p className="mt-1.5 text-xs opacity-85">{act.evidence_note}</p>}

              <ImpactExplanationDrawer
                id={act.action_id}
                formula={act.impact.formula}
                assumptions={act.impact.assumptions}
                confidence={act.impact.confidence}
                citation={act.impact.citation}
                darkMode={darkMode}
                severeMode={severeMode}
              />
            </div>
          </article>
        ))}
      </div>
    </section>
  );
};
