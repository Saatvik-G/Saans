import React from "react";
import { useTranslation } from "react-i18next";
import type { SupportedLanguage } from "../types/api";
import { BUTTON_BASE, themed, type ThemeFlags, type ThemeVariants } from "../utils/theme";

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

const LANG_BUTTON: ThemeVariants = {
  severe: "border-yellow-400 bg-slate-900 text-yellow-300 hover:bg-slate-800",
  dark: "border-night-border bg-night text-white hover:bg-slate-800",
  light: "border-ink bg-paper text-ink hover:bg-paper-warm",
};

const INACTIVE_TOGGLE: ThemeVariants = {
  severe: "border-slate-500 bg-slate-900 text-white",
  dark: "border-night-border bg-night text-white",
  light: "border-ink bg-paper text-ink hover:bg-paper-warm",
};

const SEVERE_BUTTON: ThemeVariants = {
  severe: "border-yellow-400 bg-yellow-400 text-slate-950",
  dark: "border-amber-300 bg-night text-amber-200",
  light: "border-rose-900 bg-rose-950 text-white hover:bg-rose-900",
};

const DELETE_BUTTON: ThemeVariants = {
  severe: "border-rose-400 bg-slate-900 text-rose-200",
  dark: "border-rose-400 bg-night text-rose-200",
  light: "border-rose-900 bg-paper text-rose-900 hover:bg-rose-50",
};

const BTN = `${BUTTON_BASE} px-3 py-2 border`;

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
  const theme: ThemeFlags = { darkMode, severeMode };
  const darkClass = darkMode
    ? "border-teal-400 bg-teal-950 text-teal-200"
    : themed(INACTIVE_TOGGLE, theme);
  const simpleClass = simpleMode
    ? "border-verdigris bg-verdigris text-white"
    : themed(INACTIVE_TOGGLE, theme);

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
        className={`${BTN} ${themed(LANG_BUTTON, theme)}`}
      >
        [A/अ] {t("app.languageToggle")}
      </button>

      <button
        type="button"
        onClick={onToggleDarkMode}
        aria-pressed={darkMode}
        data-testid="dark-mode-toggle-btn"
        className={`${BTN} ${darkClass}`}
      >
        {t("app.darkModeToggle")}
      </button>

      <button
        type="button"
        onClick={onToggleSimpleMode}
        aria-pressed={simpleMode}
        className={`${BTN} ${simpleClass}`}
      >
        {t("app.simpleModeToggle")}
      </button>

      <button
        type="button"
        onClick={onToggleSevereMode}
        aria-pressed={severeMode}
        className={`${BUTTON_BASE} px-3 py-2 border-2 ${themed(SEVERE_BUTTON, theme)}`}
      >
        {t("app.severeModeToggle")}
      </button>

      <button
        type="button"
        onClick={onDeleteData}
        className={`${BTN} ${themed(DELETE_BUTTON, theme)}`}
      >
        {t("app.deleteMyData")}
      </button>
    </div>
  );
};
