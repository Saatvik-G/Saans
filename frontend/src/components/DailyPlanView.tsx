import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import type { PersonalizedPlanResponse, TimeOfDaySlot } from "../types/api";
import { PlanImpactLedger } from "./PlanImpactLedger";
import { TimelineActionRow } from "./TimelineActionRow";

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

      <PlanImpactLedger plan={plan} darkMode={darkMode} severeMode={severeMode} />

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
                className={`min-h-[44px] px-3.5 py-2 text-xs font-mono font-bold uppercase border ${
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

      <div
        data-testid="plan-actions-grid"
        className="border-t-2 border-current divide-y-2 divide-current/25"
      >
        {displayedActions.map((act, index) => (
          <TimelineActionRow
            key={act.action_id}
            act={act}
            index={index}
            darkMode={darkMode}
            severeMode={severeMode}
            simpleMode={simpleMode}
          />
        ))}
      </div>
    </section>
  );
};
