import React from "react";
import { useTranslation } from "react-i18next";
import type { PlanActionItem, TimeOfDaySlot } from "../types/api";
import { themed, type ThemeFlags, type ThemeVariants } from "../utils/theme";
import { ImpactExplanationDrawer } from "./ImpactExplanationModal";

interface TimelineActionRowProps {
  act: PlanActionItem;
  index: number;
  darkMode: boolean;
  severeMode: boolean;
  simpleMode: boolean;
}

const SLOT_CLOCK_LABELS: Record<TimeOfDaySlot, string> = {
  morning: "06:00 – 09:00",
  commute: "09:00 – 11:00",
  daytime: "13:00 – 16:00",
  evening: "17:30 – 21:00",
  night: "21:30 – 06:00",
};

const CATEGORY_BADGE: ThemeVariants = {
  severe: "border-yellow-400 bg-yellow-400 text-slate-950",
  dark: "border-teal-400 text-teal-300",
  light: "border-ink bg-paper-warm text-ink",
};

const MARGIN_CALLOUT: ThemeVariants = {
  severe: "bg-slate-950 border-yellow-400",
  dark: "bg-night border-teal-400",
  light: "bg-paper-warm border-verdigris",
};

export const TimelineActionRow: React.FC<TimelineActionRowProps> = ({
  act,
  index,
  darkMode,
  severeMode,
  simpleMode,
}) => {
  const { t } = useTranslation();
  const theme: ThemeFlags = { darkMode, severeMode };
  const visibleSteps = simpleMode ? act.steps.slice(0, 2) : act.steps;

  return (
    <article
      data-testid={`action-card-${act.action_id}`}
      className="py-6 grid grid-cols-1 lg:grid-cols-12 gap-6 items-start"
    >
      <div className="lg:col-span-3 space-y-1">
        <div className="font-mono text-xs font-bold uppercase tracking-widest opacity-75">
          ENTRY 0{index + 1} • {SLOT_CLOCK_LABELS[act.time_of_day]}
        </div>
        <div className="font-serif text-lg font-bold uppercase">
          {t(`plan.slots.${act.time_of_day}`)}
        </div>
        <div
          className={`inline-block px-2 py-0.5 text-[11px] font-mono font-bold uppercase border ${themed(CATEGORY_BADGE, theme)}`}
        >
          {t(`plan.categories.${act.action_category}`)}
        </div>
        <div className="text-xs font-mono pt-1">
          Cost: <strong>{act.cost_inr_band}</strong> • Effort:{" "}
          <strong className="uppercase">{act.effort}</strong>
        </div>
      </div>

      <div className="lg:col-span-5 space-y-2.5">
        <h3 className="font-serif text-lg md:text-xl font-bold leading-snug">{act.title}</h3>
        <p className="text-sm leading-relaxed">{act.why}</p>

        <div className="pt-1">
          <h4 className="text-xs font-mono font-bold uppercase tracking-wider opacity-80">
            {t("plan.stepsHeading")}:
          </h4>
          <ol className="mt-1.5 list-decimal list-inside text-sm space-y-1">
            {visibleSteps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </div>
      </div>

      <div className={`lg:col-span-4 p-4 border-l-4 ${themed(MARGIN_CALLOUT, theme)}`}>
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
  );
};
