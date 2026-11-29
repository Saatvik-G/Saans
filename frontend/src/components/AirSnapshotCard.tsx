import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import type { AQICategory, AirQualitySnapshot } from "../types/api";
import { ForecastChart } from "./ForecastChart";

interface AirSnapshotCardProps {
  snapshot: AirQualitySnapshot;
  headlineVerdict: string;
  totalReductionPct: number;
  postPlanPm25: number;
  darkMode: boolean;
  severeMode: boolean;
}

interface BadgeStyle {
  bg: string;
  border: string;
  text: string;
  symbol: string;
  patternLabel: string;
}

export function getAccessibleCategoryStyle(category: AQICategory, severeMode: boolean): BadgeStyle {
  if (severeMode) {
    return {
      bg: "bg-yellow-400",
      border: "border-yellow-300",
      text: "text-slate-950",
      symbol: "▲",
      patternLabel: "HIGH-CONTRAST ALERT",
    };
  }
  switch (category) {
    case "Good":
      return {
        bg: "bg-emerald-900",
        border: "border-emerald-950",
        text: "text-white",
        symbol: "●",
        patternLabel: "BAND I • CLEAR",
      };
    case "Satisfactory":
      return {
        bg: "bg-verdigris",
        border: "border-verdigris-dark",
        text: "text-white",
        symbol: "◆",
        patternLabel: "BAND II • SATISFACTORY",
      };
    case "Moderate":
      return {
        bg: "bg-amber-800",
        border: "border-amber-950",
        text: "text-white",
        symbol: "■",
        patternLabel: "BAND III • MODERATE",
      };
    case "Poor":
      return {
        bg: "bg-orange-900",
        border: "border-orange-950",
        text: "text-white",
        symbol: "▲",
        patternLabel: "BAND IV • POOR",
      };
    case "Very Poor":
      return {
        bg: "bg-rose-900",
        border: "border-rose-950",
        text: "text-white",
        symbol: "⬢",
        patternLabel: "BAND V • VERY POOR",
      };
    case "Severe":
    default:
      return {
        bg: "bg-red-950",
        border: "border-red-900",
        text: "text-white",
        symbol: "✖",
        patternLabel: "BAND VI • SEVERE",
      };
  }
}

export const AirSnapshotCard: React.FC<AirSnapshotCardProps> = ({
  snapshot,
  headlineVerdict,
  totalReductionPct,
  postPlanPm25,
  darkMode,
  severeMode,
}) => {
  const { t } = useTranslation();
  const [hazeCleared, setHazeCleared] = useState(false);
  const badge = getAccessibleCategoryStyle(snapshot.category, severeMode);

  return (
    <section
      id="section-snapshot"
      aria-labelledby="snapshot-heading"
      className={`p-6 border-2 space-y-6 relative overflow-hidden ${
        severeMode
          ? "bg-slate-900 border-yellow-400 text-white"
          : darkMode
            ? "bg-night-surface border-night-border text-night-text"
            : "bg-paper-card border-ink text-ink"
      }`}
    >
      {/* Editorial Almanac Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-2 border-b pb-3 border-current/20">
        <div>
          <h2 id="snapshot-heading" className="font-serif text-xl md:text-2xl font-bold">
            {t("snapshot.heading")} — {snapshot.location.city}
          </h2>
          <p className="text-xs font-mono opacity-80 mt-0.5">
            INDEX: {snapshot.index_type} • SOURCE: {snapshot.source_note}
          </p>
        </div>

        {/* Meaningful Atmospheric Haze-Clearing Toggle */}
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
            onClick={() => setHazeCleared(false)}
            aria-pressed={!hazeCleared}
            data-testid="haze-baseline-btn"
            className={`min-h-[44px] px-3 py-1.5 text-xs font-mono font-bold uppercase border ${
              !hazeCleared
                ? severeMode
                  ? "bg-yellow-400 text-slate-950 border-yellow-400"
                  : darkMode
                    ? "bg-teal-300 text-slate-950 border-teal-300"
                    : "bg-ink text-paper border-ink"
                : "border-current/40 hover:underline"
            }`}
          >
            {t("snapshot.hazeBaselineBtn")}
          </button>
          <button
            type="button"
            onClick={() => setHazeCleared(true)}
            aria-pressed={hazeCleared}
            data-testid="haze-cleared-btn"
            className={`min-h-[44px] px-3 py-1.5 text-xs font-mono font-bold uppercase border ${
              hazeCleared
                ? severeMode
                  ? "bg-emerald-400 text-slate-950 border-emerald-400"
                  : darkMode
                    ? "bg-teal-300 text-slate-950 border-teal-300"
                    : "bg-verdigris text-white border-verdigris"
                : "border-current/40 hover:underline"
            }`}
          >
            {t("snapshot.hazeClearedBtn", { pct: totalReductionPct })}
          </button>
        </div>
      </div>

      {/* Almanac Hero: Giant Mono AQI + Plain-Language Verdict + Atmospheric Haze Strip */}
      <div
        data-testid="almanac-hero-panel"
        className={`p-5 border-2 smog-haze-layer ${
          hazeCleared ? "smog-haze-cleared" : "smog-haze-active"
        } ${
          severeMode
            ? "bg-slate-950 border-yellow-400 text-white"
            : darkMode
              ? "bg-night border-night-border text-night-text"
              : "bg-paper-warm border-ink text-ink"
        }`}
      >
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
          {/* Giant Monospace AQI Number + Shape + Text Badge */}
          <div className="lg:col-span-5 flex flex-col sm:flex-row lg:flex-col items-start sm:items-center lg:items-start justify-between gap-3 border-b lg:border-b-0 lg:border-r pb-4 lg:pb-0 lg:pr-6 border-current/20">
            <div
              data-testid="aqi-category-badge"
              className={`inline-flex items-center gap-2.5 px-3 py-1.5 border-2 font-mono text-xs font-bold uppercase tracking-wider ${badge.bg} ${badge.border} ${badge.text}`}
            >
              <span aria-hidden="true" className="text-base">
                {badge.symbol}
              </span>
              <span>
                {badge.patternLabel} • {snapshot.category}
              </span>
            </div>

            <div className="flex items-baseline gap-3">
              <span className="font-mono text-5xl md:text-6xl font-extrabold tracking-tight leading-none">
                {snapshot.aqi}
              </span>
              <div className="text-xs font-mono uppercase">
                <div className="font-bold">{snapshot.index_type}</div>
                <div>
                  {hazeCleared
                    ? `Filtered Exp: ${postPlanPm25} µg/m³`
                    : `Ambient PM2.5: ${snapshot.pm25_ugm3} µg/m³`}
                </div>
              </div>
            </div>
          </div>

          {/* 3-Second Neighbour Verdict */}
          <div className="lg:col-span-7 space-y-2">
            <div className="text-xs font-mono font-bold uppercase tracking-wider opacity-80">
              {t("snapshot.isItSafeHeading")}
            </div>
            <p
              data-testid="headline-verdict"
              className="font-serif text-lg md:text-xl font-bold leading-snug"
            >
              {headlineVerdict}
            </p>
          </div>
        </div>
      </div>

      {/* Almanac 4-Column Reading Ledger */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-0 border-2 border-current divide-y sm:divide-y-0 sm:divide-x divide-current/30">
        <div className="p-4">
          <div className="text-xs font-mono font-bold uppercase opacity-80">
            {t("snapshot.pm25Label")}
          </div>
          <div className="mt-1 font-mono text-2xl font-extrabold" data-testid="pm25-value">
            {snapshot.pm25_ugm3} <span className="text-xs font-normal">µg/m³</span>
          </div>
          <div className="mt-1 text-xs font-mono opacity-80">
            {t("snapshot.dominantPollutant")}:{" "}
            <strong className="uppercase">{snapshot.dominant_pollutant}</strong>
          </div>
        </div>

        <div className="p-4">
          <div className="text-xs font-mono font-bold uppercase opacity-80">
            {t("snapshot.pm10Label")}
          </div>
          <div className="mt-1 font-mono text-2xl font-extrabold" data-testid="pm10-value">
            {snapshot.pm10_ugm3} <span className="text-xs font-normal">µg/m³</span>
          </div>
          <div className="mt-1 text-xs font-mono opacity-80">WHO 24h PM2.5 target: 15 µg/m³</div>
        </div>

        <div data-testid="best-window-card" className="p-4">
          <div className="text-xs font-mono font-bold uppercase flex items-center gap-1.5">
            <span aria-hidden="true">●</span>
            <span>{t("snapshot.bestWindow")}</span>
          </div>
          <div className="mt-1 font-mono text-xl font-extrabold">
            {snapshot.best_window.start_hour} – {snapshot.best_window.end_hour}
          </div>
          <div className="mt-0.5 text-xs font-mono">
            Avg PM2.5: {snapshot.best_window.average_pm25_ugm3} µg/m³ (AQI{" "}
            {snapshot.best_window.average_aqi})
          </div>
        </div>

        <div data-testid="worst-window-card" className="p-4">
          <div className="text-xs font-mono font-bold uppercase flex items-center gap-1.5">
            <span aria-hidden="true">▲</span>
            <span>{t("snapshot.worstWindow")}</span>
          </div>
          <div className="mt-1 font-mono text-xl font-extrabold">
            {snapshot.worst_window.start_hour} – {snapshot.worst_window.end_hour}
          </div>
          <div className="mt-0.5 text-xs font-mono">
            Avg PM2.5: {snapshot.worst_window.average_pm25_ugm3} µg/m³ (AQI{" "}
            {snapshot.worst_window.average_aqi})
          </div>
        </div>
      </div>

      {/* Custom SVG 24-Hour Breathing Window Strip + Accessible Data Table Toggle */}
      <ForecastChart
        hourlyForecast={snapshot.hourly_forecast}
        bestWindow={snapshot.best_window}
        worstWindow={snapshot.worst_window}
        darkMode={darkMode}
        severeMode={severeMode}
      />
    </section>
  );
};
