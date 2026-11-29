import React from "react";
import { useTranslation } from "react-i18next";
import type { PersonalizedPlanResponse } from "../types/api";
import { ImpactExplanationDrawer } from "./ImpactExplanationModal";

interface PlanImpactLedgerProps {
  plan: PersonalizedPlanResponse;
  darkMode: boolean;
  severeMode: boolean;
}

export const PlanImpactLedger: React.FC<PlanImpactLedgerProps> = ({
  plan,
  darkMode,
  severeMode,
}) => {
  const { t } = useTranslation();
  const { impact_summary: impact } = plan;

  return (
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
            ({impact.exposure_reduction_range_pct[0]}%–{impact.exposure_reduction_range_pct[1]}%)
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
            <strong>{impact.cigarette_heuristic.post_plan_cigarettes_per_day}</strong> cig-eq/day (
            {impact.cigarette_heuristic.cigarettes_avoided_per_day} avoided)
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
  );
};
