import React from "react";
import { useTranslation } from "react-i18next";
import type { SupportedLanguage } from "../types/api";

interface HeaderProps {
  language: SupportedLanguage;
  onToggleLanguage: () => void;
  severeMode: boolean;
  onToggleSevereMode: () => void;
  simpleMode: boolean;
  onToggleSimpleMode: () => void;
  onDeleteData: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  language,
  onToggleLanguage,
  severeMode,
  onToggleSevereMode,
  simpleMode,
  onToggleSimpleMode,
  onDeleteData,
}) => {
  const { t } = useTranslation();

  return (
    <header
      className={`border-b ${
        severeMode
          ? "bg-slate-950 border-yellow-400 text-white"
          : "bg-white border-slate-200 text-slate-900"
      }`}
    >
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:px-4 focus:py-3 focus:bg-teal-800 focus:text-white focus:rounded-lg focus:font-semibold"
      >
        {t("app.skipToContent")}
      </a>

      <div className="max-w-6xl mx-auto px-4 py-4 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div className="flex items-center gap-3">
          <div
            className={`w-11 h-11 rounded-xl flex items-center justify-center font-bold text-xl ${
              severeMode ? "bg-yellow-400 text-slate-950" : "bg-teal-700 text-white"
            }`}
            aria-hidden="true"
          >
            स
          </div>
          <div>
            <h1 className="text-2xl font-extrabold tracking-tight flex items-center gap-2">
              <span>{t("app.name")}</span>
              <span
                className={`text-xs font-semibold px-2.5 py-0.5 rounded-full ${
                  severeMode ? "bg-yellow-400 text-slate-950" : "bg-teal-100 text-teal-900"
                }`}
              >
                {t("app.meaning")}
              </span>
            </h1>
            <p className={`text-sm ${severeMode ? "text-slate-200" : "text-slate-600"}`}>
              {t("app.tagline")}
            </p>
          </div>
        </div>

        <div
          className="flex flex-wrap items-center gap-2"
          role="toolbar"
          aria-label="Display and privacy controls"
        >
          <button
            type="button"
            onClick={onToggleLanguage}
            aria-label={`Switch language to ${language === "en" ? "Hindi" : "English"}`}
            className={`min-h-[44px] px-3.5 py-2 rounded-lg text-sm font-semibold border transition ${
              severeMode
                ? "border-yellow-400 bg-slate-900 text-yellow-300 hover:bg-slate-800"
                : "border-slate-300 bg-slate-100 text-slate-900 hover:bg-slate-200"
            }`}
          >
            🌐 {t("app.languageToggle")}
          </button>

          <button
            type="button"
            onClick={onToggleSimpleMode}
            aria-pressed={simpleMode}
            className={`min-h-[44px] px-3.5 py-2 rounded-lg text-sm font-semibold border transition ${
              simpleMode
                ? "border-teal-800 bg-teal-800 text-white"
                : severeMode
                  ? "border-slate-500 bg-slate-900 text-white"
                  : "border-slate-300 bg-white text-slate-800 hover:bg-slate-100"
            }`}
          >
            📖 {t("app.simpleModeToggle")}
          </button>

          <button
            type="button"
            onClick={onToggleSevereMode}
            aria-pressed={severeMode}
            className={`min-h-[44px] px-3.5 py-2 rounded-lg text-sm font-semibold border transition ${
              severeMode
                ? "border-yellow-400 bg-yellow-400 text-slate-950 font-bold"
                : "border-rose-700 bg-rose-50 text-rose-900 hover:bg-rose-100"
            }`}
          >
            ⚠️ {t("app.severeModeToggle")}
          </button>

          <button
            type="button"
            onClick={onDeleteData}
            className={`min-h-[44px] px-3.5 py-2 rounded-lg text-sm font-semibold border transition ${
              severeMode
                ? "border-rose-400 bg-slate-900 text-rose-300 hover:bg-slate-800"
                : "border-slate-300 bg-white text-rose-800 hover:bg-rose-50"
            }`}
          >
            🗑️ {t("app.deleteMyData")}
          </button>
        </div>
      </div>

      <nav
        aria-label="Primary sections"
        className={`border-t ${
          severeMode ? "border-slate-800 bg-slate-900" : "border-slate-100 bg-slate-50"
        }`}
      >
        <ul className="max-w-6xl mx-auto px-4 py-1.5 flex flex-wrap gap-2 text-sm font-medium">
          <li>
            <a
              href="#section-location"
              className="inline-flex items-center min-h-[44px] px-3 py-1.5 rounded-md hover:underline"
            >
              {t("nav.location")}
            </a>
          </li>
          <li>
            <a
              href="#section-snapshot"
              className="inline-flex items-center min-h-[44px] px-3 py-1.5 rounded-md hover:underline"
            >
              {t("nav.snapshot")}
            </a>
          </li>
          <li>
            <a
              href="#section-plan"
              className="inline-flex items-center min-h-[44px] px-3 py-1.5 rounded-md hover:underline"
            >
              {t("nav.plan")}
            </a>
          </li>
          <li>
            <a
              href="#section-chat"
              className="inline-flex items-center min-h-[44px] px-3 py-1.5 rounded-md hover:underline"
            >
              {t("nav.chat")}
            </a>
          </li>
          <li>
            <a
              href="#section-community"
              className="inline-flex items-center min-h-[44px] px-3 py-1.5 rounded-md hover:underline"
            >
              {t("nav.community")}
            </a>
          </li>
        </ul>
      </nav>
    </header>
  );
};
