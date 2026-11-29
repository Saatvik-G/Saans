import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import type { HourlyForecastPoint, TimeWindowRecommendation } from "../types/api";
import { themed, type ThemeFlags, type ThemeVariants } from "../utils/theme";
import { BreathingWindowStrip } from "./BreathingWindowStrip";
import { ForecastDataTable } from "./ForecastDataTable";

interface ForecastChartProps {
  hourlyForecast: HourlyForecastPoint[];
  bestWindow: TimeWindowRecommendation;
  worstWindow: TimeWindowRecommendation;
  darkMode: boolean;
  severeMode: boolean;
}

const TOGGLE_BUTTON: ThemeVariants = {
  severe: "border-yellow-400 bg-slate-800 text-yellow-300 hover:bg-slate-700",
  dark: "border-night-border bg-night text-night-text hover:bg-slate-800",
  light: "border-ink bg-paper text-ink hover:bg-paper-warm",
};

const CHART_FRAME: ThemeVariants = {
  severe: "bg-slate-950 border-yellow-400",
  dark: "bg-night border-night-border",
  light: "bg-paper border-ink",
};

export const ForecastChart: React.FC<ForecastChartProps> = ({
  hourlyForecast,
  bestWindow,
  worstWindow,
  darkMode,
  severeMode,
}) => {
  const { t } = useTranslation();
  const [showTable, setShowTable] = useState(false);
  const theme: ThemeFlags = { darkMode, severeMode };

  return (
    <div className="pt-3 border-t border-current/20">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mb-3">
        <div>
          <h3 className="font-serif text-base font-bold">{t("snapshot.forecastHeading")}</h3>
          <p className="text-xs opacity-85">
            Afternoon solar mixing window: {bestWindow.start_hour}–{bestWindow.end_hour} (
            {bestWindow.average_pm25_ugm3} µg/m³) • Morning thermal inversion trap:{" "}
            {worstWindow.start_hour}–{worstWindow.end_hour} ({worstWindow.average_pm25_ugm3} µg/m³).
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowTable((prev) => !prev)}
          aria-expanded={showTable}
          data-testid="toggle-forecast-table-btn"
          className={`min-h-[44px] px-3.5 py-2 text-xs font-mono font-bold uppercase tracking-wider border-2 ${themed(TOGGLE_BUTTON, theme)}`}
        >
          {showTable ? t("snapshot.hideDataTable") : t("snapshot.showDataTable")}
        </button>
      </div>

      {showTable ? (
        <ForecastDataTable
          hourlyForecast={hourlyForecast}
          darkMode={darkMode}
          severeMode={severeMode}
        />
      ) : (
        <div className={`p-3 border ${themed(CHART_FRAME, theme)}`}>
          <BreathingWindowStrip
            title={t("snapshot.forecastHeading")}
            hourlyForecast={hourlyForecast}
            bestWindow={bestWindow}
            worstWindow={worstWindow}
            darkMode={darkMode}
            severeMode={severeMode}
          />
          <div className="mt-2 pt-2 border-t border-current/15 flex flex-wrap gap-4 text-xs font-mono">
            <span>● Circle Marker = Safest Breathing Window (13:00–16:00)</span>
            <span>▲ Triangle + Hatch = Morning Inversion Peak (06:00–10:00)</span>
          </div>
        </div>
      )}
    </div>
  );
};
