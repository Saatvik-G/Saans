"""API request and response schemas for /api/v1 endpoints."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.app.models.domain import (
    AirQualitySnapshot,
    CoarseLocation,
    ConfidenceLevel,
    HouseholdProfile,
    ImpactSummary,
    PlanActionItem,
    SupportedLanguage,
)


class LocationSuggestion(BaseModel):
    """Autocomplete location result with coarse 2-decimal coordinates."""

    model_config = ConfigDict(extra="forbid")

    name: str
    state_or_country: str
    lat: float = Field(ge=-90.0, le=90.0)
    lon: float = Field(ge=-180.0, le=180.0)
    demo_mode: bool = False


class LocationSearchResponse(BaseModel):
    """Response for GET /api/v1/locations."""

    model_config = ConfigDict(extra="forbid")

    results: list[LocationSuggestion]
    demo_mode: bool = False


class PlanRequest(BaseModel):
    """Request body for POST /api/v1/plan."""

    model_config = ConfigDict(extra="forbid")

    location: CoarseLocation
    profile: HouseholdProfile
    language: SupportedLanguage = SupportedLanguage.EN


class EmergencyGuidanceCard(BaseModel):
    """Safety layer emergency symptoms guidance shown on Severe days or for sensitive groups."""

    model_config = ConfigDict(extra="forbid")

    visible: bool
    headline: str
    when_to_seek_help: list[str]
    helpline_note: str
    medical_disclaimer: str


class PersonalizedPlanResponse(BaseModel):
    """Validated response for POST /api/v1/plan."""

    model_config = ConfigDict(extra="forbid")

    location: CoarseLocation
    snapshot: AirQualitySnapshot
    profile: HouseholdProfile
    language: SupportedLanguage
    headline_verdict: str
    indoor_plant_myth_note: str
    actions: list[PlanActionItem] = Field(min_length=5, max_length=12)
    severe_day_top_actions: list[PlanActionItem] = Field(min_length=3, max_length=3)
    impact_summary: ImpactSummary
    safety_disclaimer: str
    emergency_card: EmergencyGuidanceCard
    demo_mode: bool = False
    generation_source: str = Field(description="'gemini-2.5-flash' or 'deterministic-fallback'")


class ChatRequest(BaseModel):
    """Request body for POST /api/v1/chat (SSE stream)."""

    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=2, max_length=600)
    location: CoarseLocation
    profile: HouseholdProfile
    language: SupportedLanguage = SupportedLanguage.EN

    @field_validator("question")
    @classmethod
    def sanitize_question(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Question cannot be empty")
        return cleaned


class CommunityCollectiveAction(BaseModel):
    """Single collective neighborhood/school action in the Community Brief."""

    model_config = ConfigDict(extra="forbid")

    order: int = Field(ge=1, le=5)
    title: str
    target_group: str
    description: str
    verification_tip: str


class CommunityBriefRequest(BaseModel):
    """Request body for POST /api/v1/community-brief."""

    model_config = ConfigDict(extra="forbid")

    location: CoarseLocation
    participating_households: int = Field(default=100, ge=5, le=10000)
    avg_commute_Shift_km_per_day: float = Field(default=12.0, ge=1.0, le=100.0)
    language: SupportedLanguage = SupportedLanguage.EN


class CommunityBriefResponse(BaseModel):
    """Shareable Neighborhood Action Brief for RWAs and schools."""

    model_config = ConfigDict(extra="forbid")

    location: CoarseLocation
    aqi: int
    category: str
    dominant_pollutant: str
    pm25_ugm3: float
    participating_households: int
    school_outdoor_advisory: str
    collective_actions: list[CommunityCollectiveAction] = Field(min_length=5, max_length=5)
    weekly_co2_avoided_kg: float = Field(ge=0.0)
    weekly_pm25_avoided_g: float = Field(ge=0.0)
    waste_burning_pm25_avoided_g: float = Field(ge=0.0)
    formula: str
    assumptions: list[str]
    confidence: ConfidenceLevel
    shareable_text: str
    demo_mode: bool = False


class ProfileRecordResponse(BaseModel):
    """Response for GET/PUT/DELETE /api/v1/profile."""

    model_config = ConfigDict(extra="forbid")

    uid: str
    profile: HouseholdProfile
    updated_at_iso: str
    expires_at_iso: str
    storage_backend: str
    demo_mode: bool = False


class DeleteProfileResponse(BaseModel):
    """Response for DELETE /api/v1/profile ('Delete my data')."""

    model_config = ConfigDict(extra="forbid")

    uid: str
    deleted: bool
    message: str
