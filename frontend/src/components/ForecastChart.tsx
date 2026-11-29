import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import type { HourlyForecastPoint, TimeWindowRecommendation } from "../types/api";

interface ForecastChartProps {
  hourlyForecast: HourlyForecastPoint[];
  bestWindow: TimeWindowRecommendation;
  worstWindow: TimeWindowRecommendation;
  severeMode: boolean;
}

export const ForecastChart: React.FC<ForecastChartProps> = ({
  hourlyForecast,
  bestWindow,
  worstWindow,
  severeMode,
}) => {
  const { t } = useTranslation();
  const [showTable, setShowTable] = useState(false);

  const maxPm25 = Math.max(...hourlyForecast.map((h) => h.pm25_ugm3), 100);

  return (
    <div className="pt-2">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mb-3">
        <div>
          <h3 className="text-base font-bold">{t("snapshot.forecastHeading")}</h3>
          <p className={`text-xs ${severeMode ? "text-slate-300" : "text-slate-600"}`}>
            Lowest outdoor PM2.5 between {bestWindow.start_hour} and {bestWindow.end_hour} (
            {bestWindow.average_pm25_ugm3} µg/m³); peak inversion trap between{" "}
            {worstWindow.start_hour} and {worstWindow.end_hour} ({worstWindow.average_pm25_ugm3}{" "}
            µg/m³).
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowTable((prev) => !prev)}
          aria-expanded={showTable}
          data-testid="toggle-forecast-table-btn"
          className={`min-h-[44px] px-3.5 py-2 rounded-lg text-xs font-bold border transition ${
            severeMode
              ? "border-yellow-400 bg-slate-800 text-yellow-300 hover:bg-slate-700"
              : "border-slate-300 bg-slate-100 text-slate-900 hover:bg-slate-200"
          }`}
        >
          📊 {showTable ? t("snapshot.hideDataTable") : t("snapshot.showDataTable")}
        </button>
      </div>

      {!showTable ? (
        <div
          role="img"
          aria-label={`24-hour PM2.5 bar chart. Best outdoor window is ${bestWindow.start_hour} to ${bestWindow.end_hour} at ${bestWindow.average_pm25_ugm3} micrograms per cubic meter. Worst smog window is ${worstWindow.start_hour} to ${worstWindow.end_hour} at ${worstWindow.average_pm25_ugm3} micrograms per cubic meter.`}
          className={`p-4 rounded-xl border ${
            severeMode ? "bg-slate-950 border-slate-700" : "bg-slate-50 border-slate-200"
          }`}
        >
          <div className="grid grid-cols-12 sm:grid-cols-24 gap-1.5 items-end h-36">
            {hourlyForecast.map((pt) => {
              const heightPct = Math.max(12, Math.round((pt.pm25_ugm3 / maxPm25) * 100));
              const isBest = pt.hour_index >= 13 && pt.hour_index <= 15;
              const isWorst = pt.hour_index >= 6 && pt.hour_index <= 9;
              const barColor = severeMode
                ? isBest
                  ? "bg-emerald-400"
                  : isWorst
                    ? "bg-rose-400"
                    : "bg-yellow-300"
                : isBest
                  ? "bg-emerald-700"
                  : isWorst
                    ? "bg-rose-700"
                    : "bg-slate-600";

              return (
                <div
                  key={pt.hour_index}
                  className="flex flex-col items-center justify-end h-full"
                  title={`${pt.hour_label}: PM2.5 ${pt.pm25_ugm3} µg/m³ (AQI ${pt.aqi} - ${pt.category})`}
                >
                  <div
                    style={{ height: `${heightPct}%` }}
                    className={`w-full rounded-t ${barColor} transition-all`}
                  />
                  <span className="mt-1 text-[10px] font-mono leading-none">
                    {pt.hour_index % 3 === 0 ? pt.hour_label.slice(0, 2) : ""}
                  </span>
                </div>
              );
            })}
          </div>
          <div className="mt-3 flex flex-wrap gap-4 text-xs font-semibold">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-sm bg-emerald-700 inline-block" aria-hidden="true" />
              ☀️ Best Outdoor Window (13:00–16:00)
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-sm bg-rose-700 inline-block" aria-hidden="true" />
              🛑 Smog Inversion Peak (06:00–10:00)
            </span>
          </div>
        </div>
      ) : (
        <div
          role="region"
          aria-label={t("snapshot.tableCaption")}
          className="rounded-xl border border-slate-300"
        >
          <table data-testid="forecast-data-table" className="w-full text-left text-xs md:text-sm">
            <caption className="sr-only">{t("snapshot.tableCaption")}</caption>
            <thead
              className={
                severeMode ? "bg-slate-800 text-yellow-300" : "bg-slate-100 text-slate-900"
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
            <tbody className="divide-y divide-slate-200">
              {hourlyForecast.map((pt) => (
                <tr key={pt.hour_index}>
                  <th scope="row" className="px-3 py-1.5 font-mono font-semibold">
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
