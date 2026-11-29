import { useState } from "react";
import { searchLocationsApi } from "../services/apiClient";
import { roundCoordinate } from "../services/storage";
import type { CoarseLocation, LocationSuggestion } from "../types/api";

const MIN_QUERY_LENGTH = 2;
const GEO_OPTIONS: PositionOptions = {
  enableHighAccuracy: false,
  timeout: 6000,
  maximumAge: 600000,
};

/**
 * City search + coarse browser geolocation for the location selector.
 * Coordinates are rounded to 2 decimals (~1.1 km) before they leave this hook.
 */
export function useLocationSearch(
  currentCity: string,
  onSelectLocation: (loc: CoarseLocation) => void
) {
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState<LocationSuggestion[]>([]);
  const [geoStatus, setGeoStatus] = useState<string | null>(null);

  const changeQuery = async (value: string) => {
    setQuery(value);
    if (value.trim().length < MIN_QUERY_LENGTH) {
      setSuggestions([]);
      return;
    }
    try {
      const resp = await searchLocationsApi(value);
      setSuggestions(resp.results);
    } catch {
      setSuggestions([]);
    }
  };

  const pickSuggestion = (s: LocationSuggestion) => {
    setQuery(s.name);
    setSuggestions([]);
    onSelectLocation({ city: s.name, lat: roundCoordinate(s.lat), lon: roundCoordinate(s.lon) });
  };

  const requestGeolocation = () => {
    if (!navigator.geolocation) {
      setGeoStatus("Browser geolocation is not supported on this device.");
      return;
    }
    setGeoStatus("Requesting coarse location (rounded to 2 decimal places)...");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const lat = roundCoordinate(pos.coords.latitude);
        const lon = roundCoordinate(pos.coords.longitude);
        setGeoStatus(
          `Coarse grid set to (${lat.toFixed(2)}, ${lon.toFixed(2)}). Raw GPS discarded.`
        );
        onSelectLocation({ city: currentCity, lat, lon });
      },
      () => setGeoStatus("Location permission declined. Using selected city preset."),
      GEO_OPTIONS
    );
  };

  return { query, suggestions, geoStatus, changeQuery, pickSuggestion, requestGeolocation };
}
