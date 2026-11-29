import React from "react";
import type { LocationSuggestion } from "../types/api";

interface CitySuggestionListProps {
  suggestions: LocationSuggestion[];
  onPick: (s: LocationSuggestion) => void;
}

/** Dropdown of geocoded city matches rendered below the search input. */
export const CitySuggestionList: React.FC<CitySuggestionListProps> = ({ suggestions, onPick }) => {
  if (suggestions.length === 0) return null;
  return (
    <ul
      role="listbox"
      aria-label="City suggestions"
      className="mt-1 border-2 divide-y z-20 relative bg-paper text-ink"
    >
      {suggestions.map((s) => (
        <li key={`${s.name}-${s.lat}`}>
          <button
            type="button"
            onClick={() => onPick(s)}
            className="w-full text-left px-4 py-2.5 min-h-[44px] text-sm hover:underline flex justify-between items-center"
          >
            <span className="font-semibold">
              {s.name}, {s.state_or_country}
            </span>
            <span className="text-xs font-mono">
              ({s.lat.toFixed(2)}, {s.lon.toFixed(2)})
            </span>
          </button>
        </li>
      ))}
    </ul>
  );
};
