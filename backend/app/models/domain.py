"""Core domain models and enumerations for Saans."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AQICategory(StrEnum):
    """Plain-language AQI category (India NAQI / Universal)."""

    GOOD = "Good"
    SATISFACTORY = "Satisfactory"
    MODERATE = "Moderate"
    POOR = "Poor"
    VERY_POOR = "Very Poor"
    SEVERE = "Severe"


class CommuteMode(StrEnum):
    """Coarse primary commute modes."""

    WALK = "walk"
    TWO_WHEELER = "two_wheeler"
    BUS = "bus"
    METRO = "metro"
    CAR = "car"


class CookingFuel(StrEnum):
    """Household cooking fuel types."""

    LPG = "lpg"
    INDUCTION = "induction"
    BIOMASS = "biomass"


class BudgetBand(StrEnum):
    """Coarse household budget tier for air quality interventions."""

    ZERO = "zero"  # ₹0
    LOW = "low"  # ₹100–₹2,500
    MODERATE = "moderate"  # ₹2,500+


class EffortLevel(StrEnum):
    """Effort level for a recommended action."""

    LOW = "low"
    MED = "med"
    HIGH = "high"


class ConfidenceLevel(StrEnum):
    """Confidence rating for deterministic impact calculations."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TimeOfDaySlot(StrEnum):
    """Daily plan sections."""

    MORNING = "morning"
    COMMUTE = "commute"
    DAYTIME = "daytime"
    EVENING = "evening"
    NIGHT = "night"


class ActionCategory(StrEnum):
    """Action classification aligned with problem statement."""

    LOW_EMISSION_ROUTINE = "low_emission_routine"
    INDOOR_AIR_HACK = "indoor_air_hack"
    SUSTAINABLE_ALTERNATIVE = "sustainable_alternative"


class SupportedLanguage(StrEnum):
    """Supported application locales."""

    EN = "en"
    HI = "hi"


class CoarseLocation(BaseModel):
    """Privacy-preserving rounded location (max 2 decimal places ~= 1.1 km)."""

    model_config = ConfigDict(extra="forbid")

    city: str = Field(min_length=2, max_length=80, description="City or locality display name")
    lat: float = Field(ge=-90.0, le=90.0, description="Latitude rounded to 2 decimal places")
    lon: float = Field(ge=-180.0, le=180.0, description="Longitude rounded to 2 decimal places")

    @field_validator("city")
    @classmethod
    def sanitize_city(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or any(ch in cleaned for ch in ("<", ">", "{", "}")):
            raise ValueError("Invalid characters in city name")
        return cleaned

    @field_validator("lat", "lon")
    @classmethod
    def enforce_two_decimals(cls, value: float) -> float:
        return round(float(value), 2)


class HouseholdProfile(BaseModel):
    """Coarse, privacy-safe household profile (no PII or named medical diagnoses)."""

    model_config = ConfigDict(extra="forbid")

    city: str = Field(default="Delhi", min_length=2, max_length=80)
    household_size: int = Field(default=4, ge=1, le=25)
    has_children_under_5: bool = False
    has_elderly: bool = False
    has_sensitive_member: bool = Field(
        default=False,
        description="Coarse sensitive group flag (asthma/respiratory/heart vulnerability)",
    )
    commute_mode: CommuteMode = CommuteMode.TWO_WHEELER
    daily_commute_km: float = Field(default=16.0, ge=0.0, le=200.0)
    has_purifier: bool = False
    room_area_sqft: float = Field(default=150.0, ge=50.0, le=2000.0)
    windows_sealed: bool = False
    cooking_fuel: CookingFuel = CookingFuel.LPG
    budget_band: BudgetBand = BudgetBand.LOW
    can_work_from_home: bool = False

    @field_validator("city")
    @classmethod
    def validate_city_str(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or any(ch in cleaned for ch in ("<", ">", "{", "}")):
            raise ValueError("Invalid city name")
        return cleaned


class HourlyForecastPoint(BaseModel):
    """Single hour air quality forecast entry."""

    model_config = ConfigDict(extra="forbid")

    hour_label: str = Field(min_length=1, max_length=16, description="e.g. '08:00' or '14:00'")
    hour_index: int = Field(ge=0, le=23)
    aqi: int = Field(ge=0, le=1000)
    pm25_ugm3: float = Field(ge=0.0, le=2000.0)
    pm10_ugm3: float = Field(ge=0.0, le=3000.0)
    category: AQICategory


class TimeWindowRecommendation(BaseModel):
    """Recommended best or worst outdoor window."""

    model_config = ConfigDict(extra="forbid")

    start_hour: str
    end_hour: str
    average_aqi: int = Field(ge=0, le=1000)
    average_pm25_ugm3: float = Field(ge=0.0, le=2000.0)
    summary: str


class AirQualitySnapshot(BaseModel):
    """Normalized live air quality snapshot and 24-hour forecast."""

    model_config = ConfigDict(extra="forbid")

    location: CoarseLocation
    aqi: int = Field(ge=0, le=1000)
    index_type: str = Field(default="IND_NAQI", description="IND_NAQI or UNIVERSAL_AQI")
    category: AQICategory
    severity_icon: str = Field(
        description="Accessible icon identifier paired with text and color (check/shield/warning/alert)"
    )
    dominant_pollutant: str = Field(default="pm25")
    pm25_ugm3: float = Field(ge=0.0, le=2000.0)
    pm10_ugm3: float = Field(ge=0.0, le=3000.0)
    health_advisory: str
    hourly_forecast: list[HourlyForecastPoint] = Field(min_length=24, max_length=24)
    best_window: TimeWindowRecommendation
    worst_window: TimeWindowRecommendation
    updated_at_iso: str
    demo_mode: bool = False
    source_note: str


class ImpactMetric(BaseModel):
    """Deterministic, auditable impact calculation attached to an action or summary."""

    model_config = ConfigDict(extra="forbid")

    metric_id: str
    label: str
    reduction_pct: float = Field(ge=0.0, le=100.0)
    range_low_pct: float = Field(ge=0.0, le=100.0)
    range_high_pct: float = Field(ge=0.0, le=100.0)
    baseline_value: float
    post_action_value: float
    unit: str
    formula: str
    assumptions: list[str]
    confidence: ConfidenceLevel
    citation: str


class TransportEmissionImpact(BaseModel):
    """Weekly emission savings from shifting commute modes."""

    model_config = ConfigDict(extra="forbid")

    from_mode: CommuteMode
    to_mode: CommuteMode
    weekly_distance_km: float = Field(ge=0.0)
    co2_avoided_kg_per_week: float = Field(ge=0.0)
    pm25_avoided_g_per_week: float = Field(ge=0.0)
    formula: str
    assumptions: list[str]
    confidence: ConfidenceLevel
    citation: str


class CigaretteEquivalentHeuristic(BaseModel):
    """Explicitly labeled Berkeley Earth communication heuristic."""

    model_config = ConfigDict(extra="forbid")

    baseline_cigarettes_per_day: float = Field(ge=0.0)
    post_plan_cigarettes_per_day: float = Field(ge=0.0)
    cigarettes_avoided_per_day: float = Field(ge=0.0)
    heuristic_disclaimer: str
    formula: str
    confidence: ConfidenceLevel = ConfidenceLevel.LOW


class ImpactSummary(BaseModel):
    """Complete deterministic output computed by Impact Engine."""

    model_config = ConfigDict(extra="forbid")

    constants_version: str
    baseline_pm25_exposure_ugm3: float = Field(ge=0.0)
    post_plan_pm25_exposure_ugm3: float = Field(ge=0.0)
    total_exposure_reduction_pct: float = Field(ge=0.0, le=100.0)
    exposure_reduction_range_pct: tuple[float, float]
    room_ach_with_filtration: float = Field(ge=0.0)
    recommended_cadr_m3h: float = Field(ge=0.0)
    action_impacts: dict[str, ImpactMetric]
    transport_impact: TransportEmissionImpact
    cigarette_heuristic: CigaretteEquivalentHeuristic
    exposure_formula: str
    exposure_assumptions: list[str]
    confidence: ConfidenceLevel


class PlanActionItem(BaseModel):
    """Single actionable card within the personalized daily plan."""

    model_config = ConfigDict(extra="forbid")

    action_id: str
    title: str
    why: str
    steps: list[str] = Field(min_length=2, max_length=5)
    effort: EffortLevel
    cost_inr_band: str
    time_of_day: TimeOfDaySlot
    action_category: ActionCategory
    evidence_note: str
    impact: ImpactMetric
