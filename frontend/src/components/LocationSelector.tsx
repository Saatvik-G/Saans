import React from "react";
import { useTranslation } from "react-i18next";
import { useLocationSearch } from "../hooks/useLocationSearch";
import type { CoarseLocation } from "../types/api";
import {
  FIELD_LABEL,
  INPUT_SURFACE,
  PANEL_SURFACE,
  PRIMARY_FILL,
  themed,
  type ThemeFlags,
  type ThemeVariants,
} from "../utils/theme";
import { CitySuggestionList } from "./CitySuggestionList";

interface LocationSelectorProps {
  currentLocation: CoarseLocation;
  onSelectLocation: (loc: CoarseLocation) => void;
  darkMode: boolean;
  severeMode: boolean;
}

const PRESET_CITIES: CoarseLocation[] = [
  { city: "Delhi", lat: 28.61, lon: 77.21 },
  { city: "Lucknow", lat: 26.85, lon: 80.95 },
  { city: "Kolkata", lat: 22.57, lon: 88.36 },
  { city: "Mumbai", lat: 19.08, lon: 72.88 },
  { city: "Bengaluru", lat: 12.97, lon: 77.59 },
];

const INACTIVE_PILL: ThemeVariants = {
  severe: "bg-slate-800 text-white border-slate-600",
  dark: "bg-night text-night-text border-night-border",
  light: "bg-paper text-ink border-ink/50",
};

const GEO_BUTTON: ThemeVariants = {
  severe: "border-yellow-400 bg-slate-800 text-yellow-300",
  dark: "border-teal-400 bg-night text-teal-300",
  light: "border-verdigris bg-verdigris-light text-verdigris-dark",
};

export const LocationSelector: React.FC<LocationSelectorProps> = ({
  currentLocation,
  onSelectLocation,
  darkMode,
  severeMode,
}) => {
  const { t } = useTranslation();
  const theme: ThemeFlags = { darkMode, severeMode };
  const search = useLocationSearch(currentLocation.city, onSelectLocation);

  return (
    <section
      id="section-location"
      aria-labelledby="location-heading"
      className={`p-5 border-2 ${themed(PANEL_SURFACE, theme)}`}
    >
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b pb-3 border-current/20">
        <div>
          <h2 id="location-heading" className="font-serif text-lg md:text-xl font-bold">
            {t("location.heading")}
          </h2>
          <p className="text-xs font-mono mt-1">
            {t("location.roundedCoords")}:{" "}
            <strong data-testid="current-location-badge">
              {currentLocation.city} ({currentLocation.lat.toFixed(2)}°N,{" "}
              {currentLocation.lon.toFixed(2)}°E)
            </strong>
          </p>
        </div>

        <div
          className="flex flex-wrap items-center gap-1.5"
          role="group"
          aria-label={t("location.quickSelect")}
        >
          <span className="text-xs font-mono uppercase mr-1">{t("location.quickSelect")}</span>
          {PRESET_CITIES.map((preset) => {
            const active = preset.city.toLowerCase() === currentLocation.city.toLowerCase();
            return (
              <button
                key={preset.city}
                type="button"
                onClick={() => onSelectLocation(preset)}
                aria-pressed={active}
                data-testid={`city-pill-${preset.city.toLowerCase()}`}
                className={`min-h-[44px] px-3 py-2 text-xs font-mono font-bold uppercase border ${themed(
                  active ? PRIMARY_FILL : INACTIVE_PILL,
                  theme
                )}`}
              >
                {preset.city}
              </button>
            );
          })}
        </div>
      </div>

      <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-3 items-start">
        <div className="md:col-span-2 relative">
          <label htmlFor="city-search-input" className={FIELD_LABEL}>
            {t("location.searchLabel")}
          </label>
          <input
            id="city-search-input"
            type="text"
            value={search.query}
            onChange={(e) => void search.changeQuery(e.target.value)}
            placeholder={t("location.searchPlaceholder")}
            autoComplete="off"
            className={`w-full min-h-[44px] px-3.5 py-2 border text-sm ${themed(INPUT_SURFACE, theme)}`}
          />
          <CitySuggestionList suggestions={search.suggestions} onPick={search.pickSuggestion} />
        </div>

        <div className="flex flex-col justify-end pt-0 md:pt-5">
          <button
            type="button"
            onClick={search.requestGeolocation}
            className={`min-h-[44px] px-4 py-2.5 text-xs font-mono font-bold uppercase tracking-wider border-2 flex items-center justify-center gap-2 ${themed(GEO_BUTTON, theme)}`}
          >
            <span>{t("location.useMyLocation")}</span>
          </button>
        </div>
      </div>

      <p className="mt-2.5 text-xs opacity-85">{t("location.geoPrivacyNote")}</p>
      {search.geoStatus && (
        <p role="status" className="mt-1 text-xs font-mono font-bold">
          {search.geoStatus}
        </p>
      )}
    </section>
  );
};
