/**
 * Theme helpers for the three display modes (light almanac, dark night-desk, severe high-contrast).
 *
 * Severe Day Mode always wins over dark mode, matching the toggle semantics in useSaansAlmanac.
 */

export interface ThemeVariants {
  severe: string;
  dark: string;
  light: string;
}

export interface ThemeFlags {
  darkMode: boolean;
  severeMode: boolean;
}

/** Return the Tailwind class string that matches the active display mode. */
export function themed(variants: ThemeVariants, { darkMode, severeMode }: ThemeFlags): string {
  if (severeMode) return variants.severe;
  if (darkMode) return variants.dark;
  return variants.light;
}

/** Outer section panel surface used by every almanac section. */
export const PANEL_SURFACE: ThemeVariants = {
  severe: "bg-slate-900 border-yellow-400 text-white",
  dark: "bg-night-surface border-night-border text-night-text",
  light: "bg-paper-card border-ink text-ink",
};

/** Text inputs and selects. */
export const INPUT_SURFACE: ThemeVariants = {
  severe: "bg-slate-950 border-slate-500 text-white",
  dark: "bg-night border-night-border text-night-text",
  light: "bg-paper border-ink text-ink",
};

/** Solid primary action / active pill. */
export const PRIMARY_FILL: ThemeVariants = {
  severe: "bg-yellow-400 text-slate-950 border-yellow-400",
  dark: "bg-teal-400 text-slate-950 border-teal-400",
  light: "bg-ink text-paper border-ink",
};

/** Outlined secondary action. */
export const SECONDARY_FILL: ThemeVariants = {
  severe: "border-slate-500 bg-slate-800 text-white",
  dark: "border-night-border bg-night text-night-text",
  light: "border-ink bg-paper text-ink",
};

/** Shared base classes for 44px touch-target buttons. */
export const BUTTON_BASE = "min-h-[44px] text-xs font-mono font-bold uppercase tracking-wider";

/** Shared field label style. */
export const FIELD_LABEL = "block text-xs font-mono uppercase font-bold mb-1";
