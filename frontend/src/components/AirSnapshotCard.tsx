import React from "react";
import { useTranslation } from "react-i18next";
import type { AQICategory, AirQualitySnapshot } from "../types/api";
import { ForecastChart } from "./ForecastChart";

interface AirSnapshotCardProps {
  snapshot: AirQualitySnapshot;
  headlineVerdict: string;
  severeMode: boolean;
}

interface BadgeStyle {
  bg: string;
  border: string;
  text: string;
  symbol: string;
  shapeLabel: string;
}

export function getAccessibleCategoryStyle(category: AQICategory, severeMode: boolean): BadgeStyle {
  if (severeMode) {
    return {
      bg: "bg-yellow-400",
      border: "border-yellow-300",
      text: "text-slate-950",
      symbol: "▲",
      shapeLabel: "High-Alert Triangle",
    };
  }
  switch (category) {
    case "Good":
      return {
        bg: "bg-emerald-800",
        border: "border-emerald-900",
        text: "text-white",
        symbol: "●",
        shapeLabel: "Safe Circle",
      };
    case "Satisfactory":
      return {
        bg: "bg-teal-800",
        border: "border-teal-900",
        text: "text-white",
        symbol: "◆",
        shapeLabel: "Shield Diamond",
      };
    case "Moderate":
      return {
        bg: "bg-amber-800",
        border: "border-amber-900",
        text: "text-white",
        symbol: "■",
        shapeLabel: "Caution Square",
      };
    case "Poor":
      return {
        bg: "bg-orange-800",
        border: "border-orange-950",
        text: "text-white",
        symbol: "▲",
        shapeLabel: "Warning Triangle",
      };
    case "Very Poor":
      return {
        bg: "bg-rose-800",
        border: "border-rose-950",
        text: "text-white",
        symbol: "⬢",
        shapeLabel: "Hazard Hexagon",
      };
    case "Severe":
    default:
      return {
        bg: "bg-red-950",
        border: "border-red-900",
        text: "text-white",
        symbol: "✖",
        shapeLabel: "Severe Cross",
      };
  }
}

export const AirSnapshotCard: React.FC<AirSnapshotCardProps> = ({
  snapshot,
  headlineVerdict,
  severeMode,
}) => {
  const { t } = useTranslation();
  const badge = getAccessibleCategoryStyle(snapshot.category, severeMode);

  return (
    <section
      id="section-snapshot"
      aria-labelledby="snapshot-heading"
      className={`p-6 rounded-2xl border shadow-sm space-y-6 ${
        severeMode
          ? "bg-slate-900 border-yellow-400 text-white"
          : "bg-white border-slate-200 text-slate-900"
      }`}
    >
      {/* 3-Second Answer Hero Box */}
      <div
        className={`p-5 rounded-xl border-2 ${
          severeMode
            ? "bg-slate-950 border-yellow-400 text-white"
            : "bg-teal-950 border-teal-800 text-white"
        }`}
      >
        <p className="text-xs uppercase tracking-wider font-bold text-teal-200">
          {t("snapshot.isItSafeHeading")}
        </p>
        <p
          data-testid="headline-verdict"
          className="mt-1.5 text-lg md:text-xl font-bold leading-snug"
        >
          {headlineVerdict}
        </p>
      </div>

      {/* Live AQI & Pollutant Grid */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 id="snapshot-heading" className="text-xl font-extrabold">
            {t("snapshot.heading")} — {snapshot.location.city}
          </h2>
          <p className={`text-xs mt-0.5 ${severeMode ? "text-slate-300" : "text-slate-600"}`}>
            Index: {snapshot.index_type} • Source: {snapshot.source_note}
          </p>
        </div>

        {/* Color + Icon + Text AQI Badge (Never Color Alone) */}
        <div
          data-testid="aqi-category-badge"
          className={`inline-flex items-center gap-3 px-4 py-2.5 rounded-xl border-2 font-bold ${badge.bg} ${badge.border} ${badge.text}`}
        >
          <span aria-hidden="true" className="text-xl">
            {badge.symbol}
          </span>
          <div>
            <div className="text-xs uppercase opacity-90">AQI ({snapshot.index_type})</div>
            <div className="text-2xl leading-none">
              {snapshot.aqi} — <span>{snapshot.category}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Pollutant & Best/Worst Windows 4-card grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div
          className={`p-4 rounded-xl border ${
            severeMode ? "bg-slate-950 border-slate-700" : "bg-slate-50 border-slate-200"
          }`}
        >
          <div className="text-xs font-semibold uppercase opacity-80">
            {t("snapshot.pm25Label")}
          </div>
          <div className="mt-1 text-2xl font-extrabold" data-testid="pm25-value">
            {snapshot.pm25_ugm3} <span className="text-sm font-semibold">µg/m³</span>
          </div>
          <div className="mt-1 text-xs opacity-80">
            {t("snapshot.dominantPollutant")}:{" "}
            <strong className="uppercase">{snapshot.dominant_pollutant}</strong>
          </div>
        </div>

        <div
          className={`p-4 rounded-xl border ${
            severeMode ? "bg-slate-950 border-slate-700" : "bg-slate-50 border-slate-200"
          }`}
        >
          <div className="text-xs font-semibold uppercase opacity-80">
            {t("snapshot.pm10Label")}
          </div>
          <div className="mt-1 text-2xl font-extrabold" data-testid="pm10-value">
            {snapshot.pm10_ugm3} <span className="text-sm font-semibold">µg/m³</span>
          </div>
          <div className="mt-1 text-xs opacity-80">WHO 24h PM2.5 target: 15 µg/m³</div>
        </div>

        <div
          data-testid="best-window-card"
          className={`p-4 rounded-xl border-2 ${
            severeMode
              ? "bg-slate-950 border-emerald-400 text-white"
              : "bg-emerald-50 border-emerald-700 text-emerald-950"
          }`}
        >
          <div className="text-xs font-bold uppercase flex items-center gap-1.5">
            <span aria-hidden="true">☀️</span>
            <span>{t("snapshot.bestWindow")}</span>
          </div>
          <div className="mt-1 text-xl font-extrabold">
            {snapshot.best_window.start_hour} – {snapshot.best_window.end_hour}
          </div>
          <div className="mt-0.5 text-xs font-semibold">
            Avg PM2.5: {snapshot.best_window.average_pm25_ugm3} µg/m³ (AQI{" "}
            {snapshot.best_window.average_aqi})
          </div>
        </div>

        <div
          data-testid="worst-window-card"
          className={`p-4 rounded-xl border-2 ${
            severeMode
              ? "bg-slate-950 border-rose-400 text-white"
              : "bg-rose-50 border-rose-700 text-rose-950"
          }`}
        >
          <div className="text-xs font-bold uppercase flex items-center gap-1.5">
            <span aria-hidden="true">🛑</span>
            <span>{t("snapshot.worstWindow")}</span>
          </div>
          <div className="mt-1 text-xl font-extrabold">
            {snapshot.worst_window.start_hour} – {snapshot.worst_window.end_hour}
          </div>
          <div className="mt-0.5 text-xs font-semibold">
            Avg PM2.5: {snapshot.worst_window.average_pm25_ugm3} µg/m³ (AQI{" "}
            {snapshot.worst_window.average_aqi})
          </div>
        </div>
      </div>

      {/* 24-Hour Hourly Forecast Chart + Accessible Data Table Toggle */}
      <ForecastChart
        hourlyForecast={snapshot.hourly_forecast}
        bestWindow={snapshot.best_window}
        worstWindow={snapshot.worst_window}
        severeMode={severeMode}
      />
    </section>
  );
};
