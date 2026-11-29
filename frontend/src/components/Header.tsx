import React from "react";
import { useTranslation } from "react-i18next";
import type { SupportedLanguage } from "../types/api";
import { themed, type ThemeFlags, type ThemeVariants } from "../utils/theme";
import { HeaderToolbar } from "./HeaderToolbar";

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

const NAV_CHAPTERS = [
  { href: "#section-location", key: "nav.location" },
  { href: "#section-snapshot", key: "nav.snapshot" },
  { href: "#section-plan", key: "nav.plan" },
  { href: "#section-chat", key: "nav.chat" },
  { href: "#section-community", key: "nav.community" },
] as const;

const HEADER_SURFACE: ThemeVariants = {
  severe: "bg-slate-950 border-yellow-400 text-white",
  dark: "bg-night-surface border-night-border text-night-text",
  light: "bg-paper-warm border-ink text-ink",
};

const RIBBON_SURFACE: ThemeVariants = {
  severe: "border-slate-800 bg-slate-900 text-yellow-300",
  dark: "border-night-border bg-night text-night-muted",
  light: "border-paper-border bg-paper text-ink-muted",
};

const CREST_BOX: ThemeVariants = {
  severe: "border-yellow-400 bg-yellow-400 text-slate-950",
  dark: "border-teal-400 bg-night text-teal-300",
  light: "border-ink bg-paper text-ink",
};

const MEANING_BADGE: ThemeVariants = {
  severe: "border-yellow-400 bg-yellow-400 text-slate-950 font-bold",
  dark: "border-night-border bg-night text-teal-300",
  light: "border-ink bg-paper text-ink",
};

const TAGLINE_TEXT: ThemeVariants = {
  severe: "text-slate-200",
  dark: "text-night-muted",
  light: "text-ink-muted",
};

const NAV_BAR: ThemeVariants = {
  severe: "border-slate-800 bg-slate-900",
  dark: "border-night-border bg-night",
  light: "border-paper-border bg-paper",
};

export const Header: React.FC<HeaderProps> = (props) => {
  const { t } = useTranslation();
  const theme: ThemeFlags = { darkMode: props.darkMode, severeMode: props.severeMode };

  return (
    <header className={`border-b-2 ${themed(HEADER_SURFACE, theme)}`}>
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:px-4 focus:py-3 focus:bg-verdigris focus:text-white focus:font-semibold"
      >
        {t("app.skipToContent")}
      </a>

      <div
        className={`border-b px-4 py-1.5 text-[11px] font-mono uppercase tracking-widest ${themed(RIBBON_SURFACE, theme)}`}
      >
        <div className="max-w-6xl mx-auto flex flex-wrap items-center justify-between gap-2">
          <span>{t("app.bureauLabel")}</span>
          <span>VOL. 2026.1 • INDO-GANGETIC & URBAN AIRSHED EDITION</span>
        </div>
      </div>

      <div className="max-w-6xl mx-auto px-4 py-4 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="flex items-start gap-3.5">
          <div
            className={`w-12 h-12 border-2 flex items-center justify-center shrink-0 ${themed(CREST_BOX, theme)}`}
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
                className={`text-xs font-mono uppercase tracking-wider px-2 py-0.5 border ${themed(MEANING_BADGE, theme)}`}
              >
                {t("app.meaning")}
              </span>
            </h1>
            <p className={`text-sm font-serif italic mt-0.5 ${themed(TAGLINE_TEXT, theme)}`}>
              {t("app.tagline")}
            </p>
          </div>
        </div>

        <HeaderToolbar {...props} />
      </div>

      <nav aria-label="Almanac chapters" className={`border-t ${themed(NAV_BAR, theme)}`}>
        <ul className="max-w-6xl mx-auto px-4 py-1 flex flex-wrap gap-1 md:gap-4 text-xs font-mono uppercase tracking-wider font-bold">
          {NAV_CHAPTERS.map((ch) => (
            <li key={ch.href}>
              <a
                href={ch.href}
                className="inline-flex items-center min-h-[44px] px-2.5 py-1.5 hover:underline"
              >
                {t(ch.key)}
              </a>
            </li>
          ))}
        </ul>
      </nav>
    </header>
  );
};
