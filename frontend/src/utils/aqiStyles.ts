import type { AQICategory } from "../types/api";

export interface BadgeStyle {
  bg: string;
  border: string;
  text: string;
  symbol: string;
  patternLabel: string;
}

const CATEGORY_STYLES: Record<AQICategory, BadgeStyle> = {
  Good: {
    bg: "bg-emerald-900",
    border: "border-emerald-950",
    text: "text-white",
    symbol: "●",
    patternLabel: "BAND I • CLEAR",
  },
  Satisfactory: {
    bg: "bg-verdigris",
    border: "border-verdigris-dark",
    text: "text-white",
    symbol: "◆",
    patternLabel: "BAND II • SATISFACTORY",
  },
  Moderate: {
    bg: "bg-amber-800",
    border: "border-amber-950",
    text: "text-white",
    symbol: "■",
    patternLabel: "BAND III • MODERATE",
  },
  Poor: {
    bg: "bg-orange-900",
    border: "border-orange-950",
    text: "text-white",
    symbol: "▲",
    patternLabel: "BAND IV • POOR",
  },
  "Very Poor": {
    bg: "bg-rose-900",
    border: "border-rose-950",
    text: "text-white",
    symbol: "⬢",
    patternLabel: "BAND V • VERY POOR",
  },
  Severe: {
    bg: "bg-red-950",
    border: "border-red-900",
    text: "text-white",
    symbol: "✖",
    patternLabel: "BAND VI • SEVERE",
  },
};

const SEVERE_MODE_BADGE: BadgeStyle = {
  bg: "bg-yellow-400",
  border: "border-yellow-300",
  text: "text-slate-950",
  symbol: "▲",
  patternLabel: "HIGH-CONTRAST ALERT",
};

export function getAccessibleCategoryStyle(category: AQICategory, severeMode: boolean): BadgeStyle {
  if (severeMode) {
    return SEVERE_MODE_BADGE;
  }
  return CATEGORY_STYLES[category] ?? CATEGORY_STYLES.Severe;
}
