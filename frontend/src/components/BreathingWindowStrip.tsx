import React from "react";
import type { HourlyForecastPoint, TimeWindowRecommendation } from "../types/api";
import type { ThemeFlags } from "../utils/theme";

interface BreathingWindowStripProps extends ThemeFlags {
  title: string;
  hourlyForecast: HourlyForecastPoint[];
  bestWindow: TimeWindowRecommendation;
  worstWindow: TimeWindowRecommendation;
}

const SVG_WIDTH = 720;
const SVG_HEIGHT = 175;
const PLOT_TOP = 22;
const PLOT_BOTTOM = 135;
const PLOT_HEIGHT = PLOT_BOTTOM - PLOT_TOP;
const COL_WIDTH = SVG_WIDTH / 24;
const MIN_SCALE_PM25 = 100;
const BEST_HOURS = { from: 13, to: 15 };
const WORST_HOURS = { from: 6, to: 9 };

const BAR_PALETTE = {
  severe: { best: "#34D399", worst: "#FB7185", other: "#FACC15" },
  dark: { best: "#2DD4BF", worst: "#FB7185", other: "#94A3B8" },
  light: { best: "#1B5E4B", worst: "#881337", other: "#5E645F" },
} as const;

function barColor(isBest: boolean, isWorst: boolean, { darkMode, severeMode }: ThemeFlags) {
  const palette = severeMode ? BAR_PALETTE.severe : darkMode ? BAR_PALETTE.dark : BAR_PALETTE.light;
  if (isBest) return palette.best;
  return isWorst ? palette.worst : palette.other;
}

const inRange = (h: number, r: { from: number; to: number }) => h >= r.from && h <= r.to;

interface HourBarProps extends ThemeFlags {
  point: HourlyForecastPoint;
  maxPm25: number;
}

const HourBar: React.FC<HourBarProps> = ({ point, maxPm25, darkMode, severeMode }) => {
  const x = point.hour_index * COL_WIDTH + 3;
  const barW = COL_WIDTH - 6;
  const barH = Math.round(Math.min(1, Math.max(0.1, point.pm25_ugm3 / maxPm25)) * PLOT_HEIGHT);
  const y = PLOT_BOTTOM - barH;
  const cx = x + barW / 2;
  const isBest = inRange(point.hour_index, BEST_HOURS);
  const isWorst = inRange(point.hour_index, WORST_HOURS);
  const fill = barColor(isBest, isWorst, { darkMode, severeMode });

  return (
    <g>
      <title>{`${point.hour_label}: PM2.5 ${point.pm25_ugm3} µg/m³ (AQI ${point.aqi} - ${point.category})`}</title>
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
        <rect x={x} y={y} width={barW} height={barH} fill="url(#inversion-hatch)" opacity="0.35" />
      )}
      {isBest && <circle cx={cx} cy={y - 7} r="3.5" fill={fill} />}
      {isWorst && (
        <polygon points={`${cx},${y - 11} ${cx - 4},${y - 4} ${cx + 4},${y - 4}`} fill={fill} />
      )}
      {point.hour_index % 2 === 0 && (
        <text
          x={cx}
          y={PLOT_BOTTOM + 16}
          textAnchor="middle"
          fill="currentColor"
          fontSize="10"
          fontFamily="monospace"
        >
          {point.hour_label.slice(0, 2)}h
        </text>
      )}
    </g>
  );
};

const CaptionText: React.FC<{ column: number; children: React.ReactNode }> = ({
  column,
  children,
}) => (
  <text
    x={column * COL_WIDTH}
    y={SVG_HEIGHT - 4}
    textAnchor="middle"
    fill="currentColor"
    fontSize="10"
    fontFamily="monospace"
    fontWeight="bold"
  >
    {children}
  </text>
);

/** Accessible 24-hour PM2.5 bar strip marking the breathing window and inversion trap. */
export const BreathingWindowStrip: React.FC<BreathingWindowStripProps> = ({
  title,
  hourlyForecast,
  bestWindow,
  worstWindow,
  darkMode,
  severeMode,
}) => {
  const maxPm25 = Math.max(...hourlyForecast.map((h) => h.pm25_ugm3), MIN_SCALE_PM25);
  return (
    <svg
      viewBox={`0 0 ${SVG_WIDTH} ${SVG_HEIGHT}`}
      role="img"
      aria-labelledby="svg-strip-title svg-strip-desc"
      data-testid="svg-breathing-window-strip"
      className="w-full h-auto overflow-visible"
    >
      <title id="svg-strip-title">{title}</title>
      <desc id="svg-strip-desc">
        {`24-hour diurnal PM2.5 strip. Lowest PM2.5 breathing window is ${bestWindow.start_hour} to ${bestWindow.end_hour} averaging ${bestWindow.average_pm25_ugm3} micrograms per cubic meter. Highest smog inversion window is ${worstWindow.start_hour} to ${worstWindow.end_hour} averaging ${worstWindow.average_pm25_ugm3} micrograms per cubic meter.`}
      </desc>
      <defs>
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
      <line
        x1="0"
        y1={PLOT_TOP}
        x2={SVG_WIDTH}
        y2={PLOT_TOP}
        stroke="currentColor"
        strokeOpacity="0.2"
        strokeDasharray="3 3"
      />
      <line
        x1="0"
        y1={PLOT_BOTTOM}
        x2={SVG_WIDTH}
        y2={PLOT_BOTTOM}
        stroke="currentColor"
        strokeOpacity="0.5"
      />
      {hourlyForecast.map((pt) => (
        <HourBar
          key={pt.hour_index}
          point={pt}
          maxPm25={maxPm25}
          darkMode={darkMode}
          severeMode={severeMode}
        />
      ))}
      <CaptionText column={8}>[▲ 06:00–10:00 INVERSION TRAP]</CaptionText>
      <CaptionText column={14.5}>[● 13:00–16:00 BREATHING WINDOW]</CaptionText>
    </svg>
  );
};
