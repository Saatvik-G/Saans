import React from "react";
import { useTranslation } from "react-i18next";
import type { SupportedLanguage } from "../types/api";

interface HeaderProps {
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

export const Header: React.FC<HeaderProps> = ({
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
    <header
      className={`border-b-2 ${
        severeMode
          ? "bg-slate-950 border-yellow-400 text-white"
          : darkMode
            ? "bg-night-surface border-night-border text-night-text"
            : "bg-paper-warm border-ink text-ink"
      }`}
    >
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:px-4 focus:py-3 focus:bg-verdigris focus:text-white focus:font-semibold"
      >
        {t("app.skipToContent")}
      </a>

      {/* Almanac Top Masthead Bar */}
      <div
        className={`border-b px-4 py-1.5 text-[11px] font-mono uppercase tracking-widest ${
          severeMode
            ? "border-slate-800 bg-slate-900 text-yellow-300"
            : darkMode
              ? "border-night-border bg-night text-night-muted"
              : "border-paper-border bg-paper text-ink-muted"
        }`}
      >
        <div className="max-w-6xl mx-auto flex flex-wrap items-center justify-between gap-2">
          <span>{t("app.bureauLabel")}</span>
          <span>VOL. 2026.1 • INDO-GANGETIC & URBAN AIRSHED EDITION</span>
        </div>
      </div>

      <div className="max-w-6xl mx-auto px-4 py-4 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="flex items-start gap-3.5">
          {/* Editorial Compass / Wind-Vane Seal (Custom SVG, no emojis) */}
          <div
            className={`w-12 h-12 border-2 flex items-center justify-center shrink-0 ${
              severeMode
                ? "border-yellow-400 bg-yellow-400 text-slate-950"
                : darkMode
                  ? "border-teal-400 bg-night text-teal-300"
                  : "border-ink bg-paper text-ink"
            }`}
            aria-hidden="true"
          >
            <svg
              className="w-7 h-7"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <circle cx="12" cy="12" r="9" />
              <path d="M12 3v18M3 12h18M7 7l10 10M17 7L7 17" strokeWidth="1.2" />
            </svg>
          </div>
          <div>
            <h1 className="font-serif text-2xl md:text-3xl font-bold tracking-tight flex flex-wrap items-baseline gap-2.5">
              <span>{t("app.name")}</span>
              <span
                className={`text-xs font-mono uppercase tracking-wider px-2 py-0.5 border ${
                  severeMode
                    ? "border-yellow-400 bg-yellow-400 text-slate-950 font-bold"
                    : darkMode
                      ? "border-night-border bg-night text-teal-300"
                      : "border-ink bg-paper text-ink"
                }`}
              >
                {t("app.meaning")}
              </span>
            </h1>
            <p
              className={`text-sm font-serif italic mt-0.5 ${
                severeMode ? "text-slate-200" : darkMode ? "text-night-muted" : "text-ink-muted"
              }`}
            >
              {t("app.tagline")}
            </p>
          </div>
        </div>

        <div
          className="flex flex-wrap items-center gap-2"
          role="toolbar"
          aria-label="Edition, contrast, and privacy controls"
        >
          <button
            type="button"
            onClick={onToggleLanguage}
            aria-label={`Switch language to ${language === "en" ? "Hindi" : "English"}`}
            className={`min-h-[44px] px-3 py-2 text-xs font-mono font-bold uppercase tracking-wider border transition ${
              severeMode
                ? "border-yellow-400 bg-slate-900 text-yellow-300 hover:bg-slate-800"
                : darkMode
                  ? "border-night-border bg-night text-night-text hover:bg-slate-800"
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
            className={`min-h-[44px] px-3 py-2 text-xs font-mono font-bold uppercase tracking-wider border transition ${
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
            className={`min-h-[44px] px-3 py-2 text-xs font-mono font-bold uppercase tracking-wider border transition ${
              simpleMode
                ? "border-verdigris bg-verdigris text-white"
                : severeMode
                  ? "border-slate-500 bg-slate-900 text-white"
                  : darkMode
                    ? "border-night-border bg-night text-night-text"
                    : "border-ink bg-paper text-ink hover:bg-paper-warm"
            }`}
          >
            {t("app.simpleModeToggle")}
          </button>

          <button
            type="button"
            onClick={onToggleSevereMode}
            aria-pressed={severeMode}
            className={`min-h-[44px] px-3 py-2 text-xs font-mono font-bold uppercase tracking-wider border-2 transition ${
              severeMode
                ? "border-yellow-400 bg-yellow-400 text-slate-950"
                : darkMode
                  ? "border-amber-400 bg-night text-amber-300"
                  : "border-rose-900 bg-rose-950 text-white hover:bg-rose-900"
            }`}
          >
            {t("app.severeModeToggle")}
          </button>

          <button
            type="button"
            onClick={onDeleteData}
            className={`min-h-[44px] px-3 py-2 text-xs font-mono font-bold uppercase tracking-wider border transition ${
              severeMode
                ? "border-rose-400 bg-slate-900 text-rose-300"
                : darkMode
                  ? "border-rose-500 bg-night text-rose-300"
                  : "border-rose-900 bg-paper text-rose-900 hover:bg-rose-50"
            }`}
          >
            {t("app.deleteMyData")}
          </button>
        </div>
      </div>

      {/* Almanac Chapter Index Bar */}
      <nav
        aria-label="Almanac chapters"
        className={`border-t ${
          severeMode
            ? "border-slate-800 bg-slate-900"
            : darkMode
              ? "border-night-border bg-night"
              : "border-paper-border bg-paper"
        }`}
      >
        <ul className="max-w-6xl mx-auto px-4 py-1 flex flex-wrap gap-1 md:gap-4 text-xs font-mono uppercase tracking-wider font-bold">
          <li>
            <a
              href="#section-location"
              className="inline-flex items-center min-h-[44px] px-2.5 py-1.5 hover:underline"
            >
              {t("nav.location")}
            </a>
          </li>
          <li>
            <a
              href="#section-snapshot"
              className="inline-flex items-center min-h-[44px] px-2.5 py-1.5 hover:underline"
            >
              {t("nav.snapshot")}
            </a>
          </li>
          <li>
            <a
              href="#section-plan"
              className="inline-flex items-center min-h-[44px] px-2.5 py-1.5 hover:underline"
            >
              {t("nav.plan")}
            </a>
          </li>
          <li>
            <a
              href="#section-chat"
              className="inline-flex items-center min-h-[44px] px-2.5 py-1.5 hover:underline"
            >
              {t("nav.chat")}
            </a>
          </li>
          <li>
            <a
              href="#section-community"
              className="inline-flex items-center min-h-[44px] px-2.5 py-1.5 hover:underline"
            >
              {t("nav.community")}
            </a>
          </li>
        </ul>
      </nav>
    </header>
  );
};
