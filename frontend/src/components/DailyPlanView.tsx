import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import type { PersonalizedPlanResponse, TimeOfDaySlot } from "../types/api";
import { ImpactExplanationDrawer } from "./ImpactExplanationModal";

interface DailyPlanViewProps {
  plan: PersonalizedPlanResponse;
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

export const DailyPlanView: React.FC<DailyPlanViewProps> = ({ plan, severeMode, simpleMode }) => {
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
      className={`p-6 rounded-2xl border shadow-sm space-y-6 ${
        severeMode
          ? "bg-slate-900 border-yellow-400 text-white"
          : "bg-white border-slate-200 text-slate-900"
      }`}
    >
      <div>
        <h2 id="plan-heading" className="text-xl font-extrabold">
          🛡️ {severeMode ? t("plan.severeHeading") : t("plan.heading")}
        </h2>
        <p className={`text-xs mt-1 ${severeMode ? "text-slate-300" : "text-slate-600"}`}>
          Deterministic Impact Engine v{impact.constants_version} • Planner:{" "}
          {plan.generation_source}
        </p>
      </div>

      {/* Deterministic Impact Engine Dashboard (3 Summary Cards) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* 1. 24-Hour Personal PM2.5 Exposure Score */}
        <div
          data-testid="exposure-score-card"
          className={`p-4 rounded-xl border-2 ${
            severeMode ? "bg-slate-950 border-yellow-400" : "bg-teal-50/70 border-teal-700"
          }`}
        >
          <h3 className="text-sm font-extrabold uppercase tracking-wide">
            {t("plan.exposureCardTitle")}
          </h3>
          <div className="mt-3 flex items-baseline justify-between gap-2">
            <div>
              <div className="text-xs opacity-75">{t("plan.beforePlan")}</div>
              <div className="text-xl font-bold line-through opacity-80">
                {impact.baseline_pm25_exposure_ugm3} µg/m³
              </div>
            </div>
            <div className="text-xl font-bold" aria-hidden="true">
              →
            </div>
            <div>
              <div className="text-xs font-bold">{t("plan.afterPlan")}</div>
              <div
                data-testid="post-plan-pm25"
                className="text-2xl font-extrabold text-emerald-700 dark:text-emerald-400"
              >
                {impact.post_plan_pm25_exposure_ugm3} µg/m³
              </div>
            </div>
          </div>
          <div className="mt-2 text-sm font-bold">
            {t("plan.totalReduction")}:{" "}
            <span data-testid="total-reduction-pct">{impact.total_exposure_reduction_pct}%</span>{" "}
            <span className="text-xs font-normal">
              (Range: {impact.exposure_reduction_range_pct[0]}%–
              {impact.exposure_reduction_range_pct[1]}%)
            </span>
          </div>

          <ImpactExplanationDrawer
            id="overall-exposure"
            formula={impact.exposure_formula}
            assumptions={impact.exposure_assumptions}
            confidence={impact.confidence}
            severeMode={severeMode}
          />
        </div>

        {/* 2. Room Filtration & CADR Sizing + Indoor Plants Myth Note */}
        <div
          className={`p-4 rounded-xl border ${
            severeMode ? "bg-slate-950 border-slate-700" : "bg-slate-50 border-slate-200"
          }`}
        >
          <h3 className="text-sm font-extrabold uppercase tracking-wide">{t("plan.cadrTitle")}</h3>
          <div className="mt-2 text-sm space-y-1">
            <div>
              Target CADR ({plan.profile.room_area_sqft} sq ft room):{" "}
              <strong data-testid="recommended-cadr">{impact.recommended_cadr_m3h} m³/h</strong>
            </div>
            <div>
              Filtration Air Changes/Hour: <strong>{impact.room_ach_with_filtration} ACH</strong>
            </div>
          </div>
          <p
            data-testid="indoor-plant-myth-note"
            className={`mt-2.5 p-2.5 rounded-lg text-xs font-semibold border ${
              severeMode
                ? "bg-slate-900 border-amber-400 text-amber-200"
                : "bg-amber-50 border-amber-300 text-amber-950"
            }`}
          >
            🌱 {plan.indoor_plant_myth_note}
          </p>
        </div>

        {/* 3. Weekly Low-Emission Transport & Communication Heuristic */}
        <div
          className={`p-4 rounded-xl border ${
            severeMode ? "bg-slate-950 border-slate-700" : "bg-slate-50 border-slate-200"
          }`}
        >
          <h3 className="text-sm font-extrabold uppercase tracking-wide">
            {t("plan.transportTitle")}
          </h3>
          <div className="mt-2 text-sm space-y-1">
            <div>
              Shift:{" "}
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
              • PM2.5 Avoided:{" "}
              <strong>{impact.transport_impact.pm25_avoided_g_per_week} g/week</strong>
            </div>
          </div>

          <div
            className={`mt-2.5 p-2.5 rounded-lg border text-xs ${
              severeMode
                ? "bg-slate-900 border-slate-600 text-slate-200"
                : "bg-white border-slate-200 text-slate-700"
            }`}
          >
            <div className="font-bold">{t("plan.heuristicTitle")}:</div>
            <div className="mt-0.5">
              {impact.cigarette_heuristic.baseline_cigarettes_per_day} →{" "}
              <strong>{impact.cigarette_heuristic.post_plan_cigarettes_per_day}</strong>{" "}
              cigarette-eq/day ({impact.cigarette_heuristic.cigarettes_avoided_per_day} avoided)
            </div>
            <p className="mt-1 text-[11px] opacity-85">
              {impact.cigarette_heuristic.heuristic_disclaimer}
            </p>
          </div>

          <ImpactExplanationDrawer
            id="transport-emission"
            formula={impact.transport_impact.formula}
            assumptions={impact.transport_impact.assumptions}
            confidence={impact.transport_impact.confidence}
            citation={impact.transport_impact.citation}
            severeMode={severeMode}
          />
        </div>
      </div>

      {/* Time-of-day filter tabs (hidden in Severe Mode where top 3 are shown) */}
      {!severeMode && (
        <div
          role="tablist"
          aria-label="Filter actions by time of day"
          className="flex flex-wrap gap-2"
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
                className={`min-h-[44px] px-3.5 py-2 rounded-lg text-xs font-bold border transition ${
                  active
                    ? "bg-teal-800 text-white border-teal-800"
                    : "bg-slate-100 text-slate-800 border-slate-300 hover:bg-slate-200"
                }`}
              >
                {label}
              </button>
            );
          })}
        </div>
      )}

      {/* Action Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4" data-testid="plan-actions-grid">
        {displayedActions.map((act) => (
          <article
            key={act.action_id}
            data-testid={`action-card-${act.action_id}`}
            className={`p-5 rounded-xl border flex flex-col justify-between ${
              severeMode
                ? "bg-slate-950 border-yellow-400 text-white"
                : "bg-slate-50 border-slate-200 text-slate-900"
            }`}
          >
            <div>
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-bold">
                <span
                  className={`px-2.5 py-1 rounded-md uppercase ${
                    severeMode ? "bg-yellow-400 text-slate-950" : "bg-teal-100 text-teal-950"
                  }`}
                >
                  {t(`plan.slots.${act.time_of_day}`)} •{" "}
                  {t(`plan.categories.${act.action_category}`)}
                </span>
                <span className="px-2.5 py-1 rounded-md border border-slate-400">
                  {act.cost_inr_band} • Effort: {act.effort.toUpperCase()}
                </span>
              </div>

              <h3 className="mt-3 text-base md:text-lg font-extrabold">{act.title}</h3>
              <p className={`mt-1.5 text-sm ${severeMode ? "text-slate-200" : "text-slate-700"}`}>
                {act.why}
              </p>

              <div className="mt-3">
                <h4 className="text-xs font-bold uppercase tracking-wider opacity-80">
                  {t("plan.stepsHeading")}:
                </h4>
                <ul className="mt-1 list-disc list-inside text-sm space-y-1">
                  {(simpleMode ? act.steps.slice(0, 2) : act.steps).map((step, idx) => (
                    <li key={idx}>{step}</li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="mt-4 pt-3 border-t border-slate-300/60">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <span className="text-xs font-bold uppercase">Direct Impact:</span>
                <span className="text-sm font-extrabold text-emerald-700 dark:text-emerald-400">
                  -{act.impact.reduction_pct}% ({act.impact.baseline_value} →{" "}
                  {act.impact.post_action_value} {act.impact.unit})
                </span>
              </div>
              {!simpleMode && <p className="mt-1 text-xs opacity-80">{act.evidence_note}</p>}

              <ImpactExplanationDrawer
                id={act.action_id}
                formula={act.impact.formula}
                assumptions={act.impact.assumptions}
                confidence={act.impact.confidence}
                citation={act.impact.citation}
                severeMode={severeMode}
              />
            </div>
          </article>
        ))}
      </div>
    </section>
  );
};
