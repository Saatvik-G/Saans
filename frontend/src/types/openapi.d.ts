/**
 * Auto-generated OpenAPI TypeScript definitions for Saans API v1 (`/openapi.json`).
 * Synchronized with FastAPI Pydantic v2 models (`backend/app/models/`).
 */

export type AQICategory = "Good" | "Satisfactory" | "Moderate" | "Poor" | "Very Poor" | "Severe";

export type CommuteMode = "walk" | "two_wheeler" | "bus" | "metro" | "car";
export type CookingFuel = "lpg" | "induction" | "biomass";
export type BudgetBand = "zero" | "low" | "moderate";
export type EffortLevel = "low" | "med" | "high";
export type ConfidenceLevel = "high" | "medium" | "low";
export type TimeOfDaySlot = "morning" | "commute" | "daytime" | "evening" | "night";
export type ActionCategory = "low_emission_routine" | "indoor_air_hack" | "sustainable_alternative";
export type SupportedLanguage = "en" | "hi";

export interface CoarseLocation {
  city: string;
  lat: number;
  lon: number;
}

export interface LocationSuggestion {
  name: string;
  state_or_country: string;
  lat: number;
  lon: number;
  demo_mode: boolean;
}

export interface LocationSearchResponse {
  results: LocationSuggestion[];
  demo_mode: boolean;
}

export interface HouseholdProfile {
  city: string;
  household_size: number;
  has_children_under_5: boolean;
  has_elderly: boolean;
  has_sensitive_member: boolean;
  commute_mode: CommuteMode;
  daily_commute_km: number;
  has_purifier: boolean;
  room_area_sqft: number;
  windows_sealed: boolean;
  cooking_fuel: CookingFuel;
  budget_band: BudgetBand;
  can_work_from_home: boolean;
}

export interface HourlyForecastPoint {
  hour_label: string;
  hour_index: number;
  aqi: number;
  pm25_ugm3: number;
  pm10_ugm3: number;
  category: AQICategory;
}

export interface TimeWindowRecommendation {
  start_hour: string;
  end_hour: string;
  average_aqi: number;
  average_pm25_ugm3: number;
  summary: string;
}

export interface AirQualitySnapshot {
  location: CoarseLocation;
  aqi: number;
  index_type: string;
  category: AQICategory;
  severity_icon: string;
  dominant_pollutant: string;
  pm25_ugm3: number;
  pm10_ugm3: number;
  health_advisory: string;
  hourly_forecast: HourlyForecastPoint[];
  best_window: TimeWindowRecommendation;
  worst_window: TimeWindowRecommendation;
  updated_at_iso: string;
  demo_mode: boolean;
  source_note: string;
}

export interface ImpactMetric {
  metric_id: string;
  label: string;
  reduction_pct: number;
  range_low_pct: number;
  range_high_pct: number;
  baseline_value: number;
  post_action_value: number;
  unit: string;
  formula: string;
  assumptions: string[];
  confidence: ConfidenceLevel;
  citation: string;
}

export interface TransportEmissionImpact {
  from_mode: CommuteMode;
  to_mode: CommuteMode;
  weekly_distance_km: number;
  co2_avoided_kg_per_week: number;
  pm25_avoided_g_per_week: number;
  formula: string;
  assumptions: string[];
  confidence: ConfidenceLevel;
  citation: string;
}

export interface CigaretteEquivalentHeuristic {
  baseline_cigarettes_per_day: number;
  post_plan_cigarettes_per_day: number;
  cigarettes_avoided_per_day: number;
  heuristic_disclaimer: string;
  formula: string;
  confidence: ConfidenceLevel;
}

export interface ImpactSummary {
  constants_version: string;
  baseline_pm25_exposure_ugm3: number;
  post_plan_pm25_exposure_ugm3: number;
  total_exposure_reduction_pct: number;
  exposure_reduction_range_pct: [number, number];
  room_ach_with_filtration: number;
  recommended_cadr_m3h: number;
  action_impacts: Record<string, ImpactMetric>;
  transport_impact: TransportEmissionImpact;
  cigarette_heuristic: CigaretteEquivalentHeuristic;
  exposure_formula: string;
  exposure_assumptions: string[];
  confidence: ConfidenceLevel;
}

export interface PlanActionItem {
  action_id: string;
  title: string;
  why: string;
  steps: string[];
  effort: EffortLevel;
  cost_inr_band: string;
  time_of_day: TimeOfDaySlot;
  action_category: ActionCategory;
  evidence_note: string;
  impact: ImpactMetric;
}

export interface EmergencyGuidanceCard {
  visible: boolean;
  headline: string;
  when_to_seek_help: string[];
  helpline_note: string;
  medical_disclaimer: string;
}

export interface PersonalizedPlanResponse {
  location: CoarseLocation;
  snapshot: AirQualitySnapshot;
  profile: HouseholdProfile;
  language: SupportedLanguage;
  headline_verdict: string;
  indoor_plant_myth_note: string;
  actions: PlanActionItem[];
  severe_day_top_actions: PlanActionItem[];
  impact_summary: ImpactSummary;
  safety_disclaimer: string;
  emergency_card: EmergencyGuidanceCard;
  demo_mode: boolean;
  generation_source: string;
}

export interface CommunityCollectiveAction {
  order: number;
  title: string;
  target_group: string;
  description: string;
  verification_tip: string;
}

export interface CommunityBriefResponse {
  location: CoarseLocation;
  aqi: number;
  category: string;
  dominant_pollutant: string;
  pm25_ugm3: number;
  participating_households: number;
  school_outdoor_advisory: string;
  collective_actions: CommunityCollectiveAction[];
  weekly_co2_avoided_kg: number;
  weekly_pm25_avoided_g: number;
  waste_burning_pm25_avoided_g: number;
  formula: string;
  assumptions: string[];
  confidence: ConfidenceLevel;
  shareable_text: string;
  demo_mode: boolean;
}

export interface ProfileRecordResponse {
  uid: string;
  profile: HouseholdProfile;
  updated_at_iso: string;
  expires_at_iso: string;
  storage_backend: string;
  demo_mode: boolean;
}

export interface DeleteProfileResponse {
  uid: string;
  deleted: boolean;
  message: string;
}
