import React from "react";
import { useTranslation } from "react-i18next";
import type { AirQualitySnapshot, TimeWindowRecommendation } from "../types/api";

const LABEL = "text-xs font-mono font-bold uppercase";

const ConcentrationCell: React.FC<{
  label: string;
  value: number;
  testId: string;
  footnote: React.ReactNode;
}> = ({ label, value, testId, footnote }) => (
  <div className="p-4">
    <div className={`${LABEL} opacity-80`}>{label}</div>
    <div className="mt-1 font-mono text-2xl font-extrabold" data-testid={testId}>
      {value} <span className="text-xs font-normal">µg/m³</span>
    </div>
    <div className="mt-1 text-xs font-mono opacity-80">{footnote}</div>
  </div>
);

const WindowCell: React.FC<{
  label: string;
  marker: string;
  window: TimeWindowRecommendation;
  testId: string;
}> = ({ label, marker, window, testId }) => (
  <div data-testid={testId} className="p-4">
    <div className={LABEL}>
      {marker} {label}
    </div>
    <div className="mt-1 font-mono text-xl font-extrabold">
      {window.start_hour} – {window.end_hour}
    </div>
    <div className="mt-0.5 text-xs font-mono">
      Avg PM2.5: {window.average_pm25_ugm3} µg/m³ (AQI {window.average_aqi})
    </div>
  </div>
);

/** Four-cell ledger: PM2.5, PM10, best breathing window, worst inversion window. */
export const SnapshotMetricsGrid: React.FC<{ snapshot: AirQualitySnapshot }> = ({ snapshot }) => {
  const { t } = useTranslation();
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-0 border-2 border-current divide-y sm:divide-y-0 sm:divide-x divide-current/30">
      <ConcentrationCell
        label={t("snapshot.pm25Label")}
        value={snapshot.pm25_ugm3}
        testId="pm25-value"
        footnote={
          <>
            {t("snapshot.dominantPollutant")}:{" "}
            <strong className="uppercase">{snapshot.dominant_pollutant}</strong>
          </>
        }
      />
      <ConcentrationCell
        label={t("snapshot.pm10Label")}
        value={snapshot.pm10_ugm3}
        testId="pm10-value"
        footnote="WHO 24h PM2.5 target: 15 µg/m³"
      />
      <WindowCell
        label={t("snapshot.bestWindow")}
        marker="●"
        window={snapshot.best_window}
        testId="best-window-card"
      />
      <WindowCell
        label={t("snapshot.worstWindow")}
        marker="▲"
        window={snapshot.worst_window}
        testId="worst-window-card"
      />
    </div>
  );
};
