import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import type { HourlyForecastPoint, TimeWindowRecommendation } from "../types/api";

interface ForecastChartProps {
  hourlyForecast: HourlyForecastPoint[];
  bestWindow: TimeWindowRecommendation;
  worstWindow: TimeWindowRecommendation;
  darkMode: boolean;
  severeMode: boolean;
}

export const ForecastChart: React.FC<ForecastChartProps> = ({
  hourlyForecast,
  bestWindow,
  worstWindow,
  darkMode,
  severeMode,
}) => {
  const { t } = useTranslation();
  const [showTable, setShowTable] = useState(false);

  const maxPm25 = Math.max(...hourlyForecast.map((h) => h.pm25_ugm3), 100);
  const svgWidth = 720;
  const svgHeight = 175;
  const plotBottom = 135;
  const plotTop = 22;
  const plotHeight = plotBottom - plotTop;
  const colWidth = svgWidth / 24;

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
          className={`min-h-[44px] px-3.5 py-2 text-xs font-mono font-bold uppercase tracking-wider border-2 transition ${
            severeMode
              ? "border-yellow-400 bg-slate-800 text-yellow-300 hover:bg-slate-700"
              : darkMode
                ? "border-night-border bg-night text-night-text hover:bg-slate-800"
                : "border-ink bg-paper text-ink hover:bg-paper-warm"
          }`}
        >
          {showTable ? t("snapshot.hideDataTable") : t("snapshot.showDataTable")}
        </button>
      </div>

      {!showTable ? (
        <div
          className={`p-3 border ${
            severeMode
              ? "bg-slate-950 border-yellow-400"
              : darkMode
                ? "bg-night border-night-border"
                : "bg-paper border-ink"
          }`}
        >
          <svg
            viewBox={`0 0 ${svgWidth} ${svgHeight}`}
            role="img"
            aria-labelledby="svg-strip-title svg-strip-desc"
            data-testid="svg-breathing-window-strip"
            className="w-full h-auto overflow-visible"
          >
            <title id="svg-strip-title">{t("snapshot.forecastHeading")}</title>
            <desc id="svg-strip-desc">
              {`24-hour diurnal PM2.5 strip. Lowest PM2.5 breathing window is ${bestWindow.start_hour} to ${bestWindow.end_hour} averaging ${bestWindow.average_pm25_ugm3} micrograms per cubic meter. Highest smog inversion window is ${worstWindow.start_hour} to ${worstWindow.end_hour} averaging ${worstWindow.average_pm25_ugm3} micrograms per cubic meter.`}
            </desc>

            <defs>
              {/* Diagonal hatch pattern for morning inversion peak (shape/pattern + color + text) */}
              <pattern
                id="inversion-hatch"
                width="6"
                height="6"
                patternTransform="rotate(45 0 0)"
                patternUnits="userSpaceOnUse"
              >
                <line
                  x1="0"
                  y1="0"
                  x2="0"
                  y2="6"
                  stroke={severeMode ? "#F87171" : "#881337"}
                  strokeWidth="2.5"
                />
              </pattern>
            </defs>

            {/* Horizontal reference guidelines */}
            <line
              x1="0"
              y1={plotTop}
              x2={svgWidth}
              y2={plotTop}
              stroke="currentColor"
              strokeOpacity="0.2"
              strokeDasharray="3 3"
            />
            <line
              x1="0"
              y1={plotBottom}
              x2={svgWidth}
              y2={plotBottom}
              stroke="currentColor"
              strokeOpacity="0.5"
            />

            {hourlyForecast.map((pt) => {
              const x = pt.hour_index * colWidth + 3;
              const barW = colWidth - 6;
              const ratio = Math.min(1, Math.max(0.1, pt.pm25_ugm3 / maxPm25));
              const barH = Math.round(ratio * plotHeight);
              const y = plotBottom - barH;

              const isBest = pt.hour_index >= 13 && pt.hour_index <= 15;
              const isWorst = pt.hour_index >= 6 && pt.hour_index <= 9;

              const fill = severeMode
                ? isBest
                  ? "#34D399"
                  : isWorst
                    ? "#FB7185"
                    : "#FACC15"
                : darkMode
                  ? isBest
                    ? "#2DD4BF"
                    : isWorst
                      ? "#FB7185"
                      : "#94A3B8"
                  : isBest
                    ? "#1B5E4B"
                    : isWorst
                      ? "#881337"
                      : "#5E645F";

              return (
                <g key={pt.hour_index}>
                  <title>{`${pt.hour_label}: PM2.5 ${pt.pm25_ugm3} µg/m³ (AQI ${pt.aqi} - ${pt.category})`}</title>
                  <rect
                    x={x}
                    y={y}
                    width={barW}
                    height={barH}
                    fill={fill}
                    stroke="currentColor"
                    strokeWidth={isBest || isWorst ? "1.5" : "0.5"}
                  />
                  {isWorst && !severeMode && (
                    <rect
                      x={x}
                      y={y}
                      width={barW}
                      height={barH}
                      fill="url(#inversion-hatch)"
                      opacity="0.35"
                    />
                  )}
                  {/* Top geometric marker for non-color differentiation */}
                  {isBest && (
                    <circle
                      cx={x + barW / 2}
                      cy={y - 7}
                      r="3.5"
                      fill={severeMode ? "#34D399" : darkMode ? "#2DD4BF" : "#1B5E4B"}
                    />
                  )}
                  {isWorst && (
                    <polygon
                      points={`${x + barW / 2},${y - 11} ${x + barW / 2 - 4},${y - 4} ${
                        x + barW / 2 + 4
                      },${y - 4}`}
                      fill={severeMode ? "#FB7185" : "#881337"}
                    />
                  )}
                  {pt.hour_index % 2 === 0 && (
                    <text
                      x={x + barW / 2}
                      y={plotBottom + 16}
                      textAnchor="middle"
                      fill="currentColor"
                      fontSize="10"
                      fontFamily="monospace"
                    >
                      {pt.hour_label.slice(0, 2)}h
                    </text>
                  )}
                </g>
              );
            })}

            {/* Window bracket captions inside SVG */}
            <text
              x={8 * colWidth}
              y={svgHeight - 4}
              textAnchor="middle"
              fill="currentColor"
              fontSize="10"
              fontFamily="monospace"
              fontWeight="bold"
            >
              [▲ 06:00–10:00 INVERSION TRAP]
            </text>
            <text
              x={14.5 * colWidth}
              y={svgHeight - 4}
              textAnchor="middle"
              fill="currentColor"
              fontSize="10"
              fontFamily="monospace"
              fontWeight="bold"
            >
              [● 13:00–16:00 BREATHING WINDOW]
            </text>
          </svg>

          <div className="mt-2 pt-2 border-t border-current/15 flex flex-wrap gap-4 text-xs font-mono">
            <span>● Circle Marker = Safest Breathing Window (13:00–16:00)</span>
            <span>▲ Triangle + Hatch = Morning Inversion Peak (06:00–10:00)</span>
          </div>
        </div>
      ) : (
        <div
          role="region"
          aria-label={t("snapshot.tableCaption")}
          className="border-2 border-current"
        >
          <table
            data-testid="forecast-data-table"
            className="w-full text-left text-xs md:text-sm font-mono"
          >
            <caption className="sr-only">{t("snapshot.tableCaption")}</caption>
            <thead
              className={
                severeMode
                  ? "bg-slate-800 text-yellow-300"
                  : darkMode
                    ? "bg-night-surface text-night-text"
                    : "bg-paper-warm text-ink"
              }
            >
              <tr>
                <th scope="col" className="px-3 py-2 font-bold">
                  Hour
                </th>
                <th scope="col" className="px-3 py-2 font-bold">
                  AQI
                </th>
                <th scope="col" className="px-3 py-2 font-bold">
                  Category
                </th>
                <th scope="col" className="px-3 py-2 font-bold">
                  PM2.5 (µg/m³)
                </th>
                <th scope="col" className="px-3 py-2 font-bold">
                  PM10 (µg/m³)
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-current/20">
              {hourlyForecast.map((pt) => (
                <tr key={pt.hour_index}>
                  <th scope="row" className="px-3 py-1.5 font-semibold">
                    {pt.hour_label}
                  </th>
                  <td className="px-3 py-1.5 font-bold">{pt.aqi}</td>
                  <td className="px-3 py-1.5">{pt.category}</td>
                  <td className="px-3 py-1.5">{pt.pm25_ugm3}</td>
                  <td className="px-3 py-1.5">{pt.pm10_ugm3}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
