import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import type { ConfidenceLevel } from "../types/api";

interface ImpactExplanationDrawerProps {
  id: string;
  formula: string;
  assumptions: string[];
  confidence: ConfidenceLevel;
  citation?: string;
  severeMode: boolean;
}

export const ImpactExplanationDrawer: React.FC<ImpactExplanationDrawerProps> = ({
  id,
  formula,
  assumptions,
  confidence,
  citation,
  severeMode,
}) => {
  const { t } = useTranslation();
  const [expanded, setExpanded] = useState(false);

  const confBadge =
    confidence === "high"
      ? "bg-emerald-800 text-white"
      : confidence === "medium"
        ? "bg-amber-800 text-white"
        : "bg-slate-700 text-white";

  return (
    <div className="mt-2">
      <div className="flex flex-wrap items-center gap-2">
        <span
          className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-bold uppercase ${confBadge}`}
        >
          {t("plan.confidence")}: {confidence}
        </span>

        <button
          type="button"
          onClick={() => setExpanded((prev) => !prev)}
          aria-expanded={expanded}
          aria-controls={`calc-details-${id}`}
          data-testid={`how-calculated-btn-${id}`}
          className={`min-h-[44px] px-3 py-1.5 rounded-lg text-xs font-bold underline transition ${
            severeMode
              ? "text-yellow-300 hover:text-yellow-200"
              : "text-teal-800 hover:text-teal-950"
          }`}
        >
          {expanded ? t("plan.hideCalculation") : `🧮 ${t("plan.howCalculated")}`}
        </button>
      </div>

      {expanded && (
        <div
          id={`calc-details-${id}`}
          data-testid={`calc-details-${id}`}
          className={`mt-2 p-3.5 rounded-xl border text-xs space-y-2 ${
            severeMode
              ? "bg-slate-950 border-slate-700 text-slate-100"
              : "bg-slate-100 border-slate-300 text-slate-900"
          }`}
        >
          <div>
            <span className="font-bold">{t("plan.formula")}:</span>{" "}
            <code className="font-mono break-words">{formula}</code>
          </div>
          <div>
            <span className="font-bold">{t("plan.assumptions")}:</span>
            <ul className="list-disc list-inside mt-1 space-y-0.5">
              {assumptions.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          </div>
          {citation && (
            <div>
              <span className="font-bold">{t("plan.citation")}:</span> <span>{citation}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
