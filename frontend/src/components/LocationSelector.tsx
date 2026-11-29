import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import { searchLocationsApi } from "../services/apiClient";
import { roundCoordinate } from "../services/storage";
import type { CoarseLocation, LocationSuggestion } from "../types/api";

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

export const LocationSelector: React.FC<LocationSelectorProps> = ({
  currentLocation,
  onSelectLocation,
  darkMode,
  severeMode,
}) => {
  const { t } = useTranslation();
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState<LocationSuggestion[]>([]);
  const [geoStatus, setGeoStatus] = useState<string | null>(null);

  const handleQueryChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setQuery(val);
    if (val.trim().length < 2) {
      setSuggestions([]);
      return;
    }
    try {
      const resp = await searchLocationsApi(val);
      setSuggestions(resp.results);
    } catch {
      setSuggestions([]);
    }
  };

  const handlePickSuggestion = (s: LocationSuggestion) => {
    setQuery(s.name);
    setSuggestions([]);
    onSelectLocation({
      city: s.name,
      lat: roundCoordinate(s.lat),
      lon: roundCoordinate(s.lon),
    });
  };

  const handleUseMyLocation = () => {
    if (!navigator.geolocation) {
      setGeoStatus("Browser geolocation is not supported on this device.");
      return;
    }
    setGeoStatus("Requesting coarse location (rounded to 2 decimal places)...");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const roundedLat = roundCoordinate(pos.coords.latitude);
        const roundedLon = roundCoordinate(pos.coords.longitude);
        setGeoStatus(
          `Coarse grid set to (${roundedLat.toFixed(2)}, ${roundedLon.toFixed(2)}). Raw GPS discarded.`
        );
        onSelectLocation({
          city: currentLocation.city,
          lat: roundedLat,
          lon: roundedLon,
        });
      },
      () => {
        setGeoStatus("Location permission declined. Using selected city preset.");
      },
      { enableHighAccuracy: false, timeout: 6000, maximumAge: 600000 }
    );
  };

  return (
    <section
      id="section-location"
      aria-labelledby="location-heading"
      className={`p-5 border-2 ${
        severeMode
          ? "bg-slate-900 border-yellow-400 text-white"
          : darkMode
            ? "bg-night-surface border-night-border text-night-text"
            : "bg-paper-card border-ink text-ink"
      }`}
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

        {/* Reference station pills */}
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
                className={`min-h-[44px] px-3 py-2 text-xs font-mono font-bold uppercase border transition ${
                  active
                    ? severeMode
                      ? "bg-yellow-400 text-slate-950 border-yellow-400"
                      : darkMode
                        ? "bg-teal-400 text-slate-950 border-teal-400"
                        : "bg-ink text-paper border-ink"
                    : severeMode
                      ? "bg-slate-800 text-white border-slate-600 hover:bg-slate-700"
                      : darkMode
                        ? "bg-night text-night-text border-night-border hover:bg-slate-800"
                        : "bg-paper text-ink border-ink/50 hover:bg-paper-warm"
                }`}
              >
                {preset.city}
              </button>
            );
          })}
        </div>
      </div>

      <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-3 items-start">
        <div className="md:col-span-2 relative">
          <label
            htmlFor="city-search-input"
            className="block text-xs font-mono uppercase font-bold mb-1"
          >
            {t("location.searchLabel")}
          </label>
          <input
            id="city-search-input"
            type="text"
            value={query}
            onChange={handleQueryChange}
            placeholder={t("location.searchPlaceholder")}
            autoComplete="off"
            className={`w-full min-h-[44px] px-3.5 py-2 border text-sm ${
              severeMode
                ? "bg-slate-950 border-slate-500 text-white"
                : darkMode
                  ? "bg-night border-night-border text-night-text"
                  : "bg-paper border-ink text-ink"
            }`}
          />
          {suggestions.length > 0 && (
            <ul
              role="listbox"
              aria-label="City suggestions"
              className={`mt-1 border-2 divide-y z-20 relative ${
                severeMode
                  ? "bg-slate-900 border-yellow-400 divide-slate-700"
                  : darkMode
                    ? "bg-night-surface border-night-border divide-night-border"
                    : "bg-paper border-ink divide-paper-border"
              }`}
            >
              {suggestions.map((s) => (
                <li key={`${s.name}-${s.lat}`}>
                  <button
                    type="button"
                    onClick={() => handlePickSuggestion(s)}
                    className="w-full text-left px-4 py-2.5 min-h-[44px] text-sm hover:underline flex justify-between items-center"
                  >
                    <span className="font-semibold">
                      {s.name}, <span className="font-normal">{s.state_or_country}</span>
                    </span>
                    <span className="text-xs font-mono">
                      ({s.lat.toFixed(2)}, {s.lon.toFixed(2)})
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="flex flex-col justify-end pt-0 md:pt-5">
          <button
            type="button"
            onClick={handleUseMyLocation}
            className={`min-h-[44px] px-4 py-2.5 text-xs font-mono font-bold uppercase tracking-wider border-2 transition flex items-center justify-center gap-2 ${
              severeMode
                ? "border-yellow-400 bg-slate-800 text-yellow-300 hover:bg-slate-700"
                : darkMode
                  ? "border-teal-400 bg-night text-teal-300 hover:bg-slate-800"
                  : "border-verdigris bg-verdigris-light text-verdigris-dark hover:bg-paper-warm"
            }`}
          >
            <svg
              className="w-4 h-4 shrink-0"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              aria-hidden="true"
            >
              <circle cx="12" cy="12" r="7" />
              <circle cx="12" cy="12" r="2" />
              <path d="M12 2v3M12 19v3M2 12h3M19 12h3" />
            </svg>
            <span>{t("location.useMyLocation")}</span>
          </button>
        </div>
      </div>

      <p className="mt-2.5 text-xs opacity-85">{t("location.geoPrivacyNote")}</p>
      {geoStatus && (
        <p role="status" className="mt-1 text-xs font-mono font-bold">
          {geoStatus}
        </p>
      )}
    </section>
  );
};
