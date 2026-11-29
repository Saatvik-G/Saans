import React from "react";
import { useTranslation } from "react-i18next";
import type { HourlyForecastPoint } from "../types/api";

interface ForecastDataTableProps {
  hourlyForecast: HourlyForecastPoint[];
  darkMode: boolean;
  severeMode: boolean;
}

export const ForecastDataTable: React.FC<ForecastDataTableProps> = ({
  hourlyForecast,
  darkMode,
  severeMode,
}) => {
  const { t } = useTranslation();

  return (
    <div role="region" aria-label={t("snapshot.tableCaption")} className="border-2 border-current">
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
  );
};
