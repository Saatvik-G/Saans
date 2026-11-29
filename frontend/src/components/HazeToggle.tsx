import React from "react";
import { useTranslation } from "react-i18next";
import { themed, type ThemeFlags, type ThemeVariants } from "../utils/theme";

interface HazeToggleProps extends ThemeFlags {
  hazeCleared: boolean;
  totalReductionPct: number;
  onChange: (cleared: boolean) => void;
}

const BASELINE_ACTIVE: ThemeVariants = {
  severe: "bg-yellow-400 text-slate-950 border-yellow-400",
  dark: "bg-teal-300 text-slate-950 border-teal-300",
  light: "bg-ink text-paper border-ink",
};

const CLEARED_ACTIVE: ThemeVariants = {
  severe: "bg-emerald-400 text-slate-950 border-emerald-400",
  dark: "bg-teal-300 text-slate-950 border-teal-300",
  light: "bg-verdigris text-white border-verdigris",
};

const INACTIVE = "border-current/40 hover:underline";
const BASE = "min-h-[44px] px-3 py-1.5 text-xs font-mono font-bold uppercase border";

/** Two-state toggle comparing ambient haze against post-plan filtered exposure. */
export const HazeToggle: React.FC<HazeToggleProps> = ({
  hazeCleared,
  totalReductionPct,
  onChange,
  darkMode,
  severeMode,
}) => {
  const { t } = useTranslation();
  const theme: ThemeFlags = { darkMode, severeMode };
  return (
    <div
      className="flex flex-wrap items-center gap-1.5"
      role="group"
      aria-label={t("snapshot.hazeToggleLabel")}
    >
      <span className="text-xs font-mono font-bold uppercase mr-1">
        {t("snapshot.hazeToggleLabel")}
      </span>
      <button
        type="button"
        onClick={() => onChange(false)}
        aria-pressed={!hazeCleared}
        data-testid="haze-baseline-btn"
        className={`${BASE} ${hazeCleared ? INACTIVE : themed(BASELINE_ACTIVE, theme)}`}
      >
        {t("snapshot.hazeBaselineBtn")}
      </button>
      <button
        type="button"
        onClick={() => onChange(true)}
        aria-pressed={hazeCleared}
        data-testid="haze-cleared-btn"
        className={`${BASE} ${hazeCleared ? themed(CLEARED_ACTIVE, theme) : INACTIVE}`}
      >
        {t("snapshot.hazeClearedBtn", { pct: totalReductionPct })}
      </button>
    </div>
  );
};
