import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import type { ConfidenceLevel } from "../types/api";
import { themed, type ThemeFlags, type ThemeVariants } from "../utils/theme";

interface ImpactExplanationDrawerProps {
  id: string;
  formula: string;
  assumptions: string[];
  confidence: ConfidenceLevel;
  citation?: string;
  darkMode?: boolean;
  severeMode: boolean;
}

const CONFIDENCE_BADGE: Record<ConfidenceLevel, string> = {
  high: "bg-emerald-900 text-white border-emerald-950",
  medium: "bg-amber-900 text-white border-amber-950",
  low: "bg-slate-800 text-white border-slate-900",
};

const TOGGLE_LINK: ThemeVariants = {
  severe: "text-yellow-300 hover:text-yellow-200",
  dark: "text-teal-200 hover:text-white",
  light: "text-verdigris-dark hover:text-ink",
};

const DRAWER_SURFACE: ThemeVariants = {
  severe: "bg-slate-950 border-yellow-400 text-slate-100",
  dark: "bg-night border-night-border text-night-text",
  light: "bg-paper-warm border-ink text-ink",
};

export const ImpactExplanationDrawer: React.FC<ImpactExplanationDrawerProps> = ({
  id,
  formula,
  assumptions,
  confidence,
  citation,
  darkMode = false,
  severeMode,
}) => {
  const { t } = useTranslation();
  const [expanded, setExpanded] = useState(false);
  const theme: ThemeFlags = { darkMode, severeMode };

  return (
    <div className="mt-2">
      <div className="flex flex-wrap items-center gap-2">
        <span
          className={`inline-flex items-center px-2 py-0.5 border text-[11px] font-mono font-bold uppercase ${CONFIDENCE_BADGE[confidence]}`}
        >
          {t("plan.confidence")}: {confidence}
        </span>

        <button
          type="button"
          onClick={() => setExpanded((prev) => !prev)}
          aria-expanded={expanded}
          aria-controls={`calc-details-${id}`}
          data-testid={`how-calculated-btn-${id}`}
          className={`min-h-[44px] px-2.5 py-1.5 text-xs font-mono font-bold underline ${themed(TOGGLE_LINK, theme)}`}
        >
          {expanded ? `[-] ${t("plan.hideCalculation")}` : `[+] ${t("plan.howCalculated")}`}
        </button>
      </div>

      {expanded && (
        <div
          id={`calc-details-${id}`}
          data-testid={`calc-details-${id}`}
          className={`mt-2 p-3.5 border text-xs space-y-2 ${themed(DRAWER_SURFACE, theme)}`}
        >
          <div>
            <span className="font-mono font-bold uppercase">{t("plan.formula")}:</span>{" "}
            <code className="font-mono break-words">{formula}</code>
          </div>
          <div>
            <span className="font-mono font-bold uppercase">{t("plan.assumptions")}:</span>
            <ul className="list-disc list-inside mt-1 space-y-0.5">
              {assumptions.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
          {citation && (
            <div>
              <span className="font-mono font-bold uppercase">{t("plan.citation")}:</span>{" "}
              <span>{citation}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
