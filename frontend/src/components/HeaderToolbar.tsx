import React from "react";
import { useTranslation } from "react-i18next";
import type { SupportedLanguage } from "../types/api";

interface HeaderToolbarProps {
  language: SupportedLanguage;
  onToggleLanguage: () => void;
  darkMode: boolean;
  onToggleDarkMode: () => void;
  severeMode: boolean;
  onToggleSevereMode: () => void;
  simpleMode: boolean;
  onToggleSimpleMode: () => void;
  onDeleteData: () => void;
}

export const HeaderToolbar: React.FC<HeaderToolbarProps> = ({
  language,
  onToggleLanguage,
  darkMode,
  onToggleDarkMode,
  severeMode,
  onToggleSevereMode,
  simpleMode,
  onToggleSimpleMode,
  onDeleteData,
}) => {
  const { t } = useTranslation();

  return (
    <div
      className="flex flex-wrap items-center gap-2"
      role="toolbar"
      aria-label="Edition, contrast, and privacy controls"
    >
      <button
        type="button"
        onClick={onToggleLanguage}
        aria-label={`Switch language to ${language === "en" ? "Hindi" : "English"}`}
        className={`min-h-[44px] px-3 py-2 text-xs font-mono font-bold uppercase tracking-wider border ${
          severeMode
            ? "border-yellow-400 bg-slate-900 text-yellow-300 hover:bg-slate-800"
            : darkMode
              ? "border-night-border bg-night text-white hover:bg-slate-800"
              : "border-ink bg-paper text-ink hover:bg-paper-warm"
        }`}
      >
        [A/अ] {t("app.languageToggle")}
      </button>

      <button
        type="button"
        onClick={onToggleDarkMode}
        aria-pressed={darkMode}
        data-testid="dark-mode-toggle-btn"
        className={`min-h-[44px] px-3 py-2 text-xs font-mono font-bold uppercase tracking-wider border ${
          darkMode
            ? "border-teal-400 bg-teal-950 text-teal-200"
            : severeMode
              ? "border-slate-500 bg-slate-900 text-white"
              : "border-ink bg-paper text-ink hover:bg-paper-warm"
        }`}
      >
        {t("app.darkModeToggle")}
      </button>

      <button
        type="button"
        onClick={onToggleSimpleMode}
        aria-pressed={simpleMode}
        className={`min-h-[44px] px-3 py-2 text-xs font-mono font-bold uppercase tracking-wider border ${
          simpleMode
            ? "border-verdigris bg-verdigris text-white"
            : severeMode
              ? "border-slate-500 bg-slate-900 text-white"
              : darkMode
                ? "border-night-border bg-night text-white"
                : "border-ink bg-paper text-ink hover:bg-paper-warm"
        }`}
      >
        {t("app.simpleModeToggle")}
      </button>

      <button
        type="button"
        onClick={onToggleSevereMode}
        aria-pressed={severeMode}
        className={`min-h-[44px] px-3 py-2 text-xs font-mono font-bold uppercase tracking-wider border-2 ${
          severeMode
            ? "border-yellow-400 bg-yellow-400 text-slate-950"
            : darkMode
              ? "border-amber-300 bg-night text-amber-200"
              : "border-rose-900 bg-rose-950 text-white hover:bg-rose-900"
        }`}
      >
        {t("app.severeModeToggle")}
      </button>

      <button
        type="button"
        onClick={onDeleteData}
        className={`min-h-[44px] px-3 py-2 text-xs font-mono font-bold uppercase tracking-wider border ${
          severeMode
            ? "border-rose-400 bg-slate-900 text-rose-200"
            : darkMode
              ? "border-rose-400 bg-night text-rose-200"
              : "border-rose-900 bg-paper text-rose-900 hover:bg-rose-50"
        }`}
      >
        {t("app.deleteMyData")}
      </button>
    </div>
  );
};
