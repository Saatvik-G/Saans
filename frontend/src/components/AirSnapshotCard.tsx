import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import type { AirQualitySnapshot } from "../types/api";
import { getAccessibleCategoryStyle } from "../utils/aqiStyles";
import { PANEL_SURFACE, themed, type ThemeFlags, type ThemeVariants } from "../utils/theme";
import { ForecastChart } from "./ForecastChart";
import { HazeToggle } from "./HazeToggle";
import { SnapshotMetricsGrid } from "./SnapshotMetricsGrid";

interface AirSnapshotCardProps {
  snapshot: AirQualitySnapshot;
  headlineVerdict: string;
  totalReductionPct: number;
  postPlanPm25: number;
  darkMode: boolean;
  severeMode: boolean;
}

const HERO_SURFACE: ThemeVariants = {
  severe: "bg-slate-950 border-yellow-400 text-white",
  dark: "bg-night border-night-border text-night-text",
  light: "bg-paper-warm border-ink text-ink",
};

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
  const theme: ThemeFlags = { darkMode, severeMode };
  const badge = getAccessibleCategoryStyle(snapshot.category, severeMode);
  const hazeClass = hazeCleared ? "smog-haze-cleared" : "smog-haze-active";

  return (
    <section
      id="section-snapshot"
      aria-labelledby="snapshot-heading"
      className={`p-6 border-2 space-y-6 relative overflow-hidden ${themed(PANEL_SURFACE, theme)}`}
    >
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-2 border-b pb-3 border-current/20">
        <div>
          <h2 id="snapshot-heading" className="font-serif text-xl md:text-2xl font-bold">
            {t("snapshot.heading")} — {snapshot.location.city}
          </h2>
          <p className="text-xs font-mono opacity-80 mt-0.5">
            INDEX: {snapshot.index_type} • SOURCE: {snapshot.source_note}
          </p>
        </div>
        <HazeToggle
          hazeCleared={hazeCleared}
          totalReductionPct={totalReductionPct}
          onChange={setHazeCleared}
          darkMode={darkMode}
          severeMode={severeMode}
        />
      </div>

      <div
        data-testid="almanac-hero-panel"
        className={`p-5 border-2 smog-haze-layer ${hazeClass} ${themed(HERO_SURFACE, theme)}`}
      >
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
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

      <SnapshotMetricsGrid snapshot={snapshot} />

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
