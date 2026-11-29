"""Pydantic structured-output schemas, prompt serializers, and ground-truth merger for Gemini 2.5 Flash."""

from __future__ import annotations

import json

from pydantic import BaseModel, ConfigDict, Field

from backend.app.models.api import PersonalizedPlanResponse
from backend.app.models.domain import (
    ActionCategory,
    AirQualitySnapshot,
    EffortLevel,
    HouseholdProfile,
    ImpactSummary,
    PlanActionItem,
    SupportedLanguage,
    TimeOfDaySlot,
)
from backend.app.services.grounding_validator import sanitize_text


class _LLMGeneratedAction(BaseModel):
    """Schema for Gemini structured output per action item (linked by metric_id)."""

    model_config = ConfigDict(extra="forbid")

    action_id: str
    metric_id: str
    title: str
    why: str
    steps: list[str] = Field(min_length=2, max_length=4)
    effort: EffortLevel
    cost_inr_band: str
    time_of_day: TimeOfDaySlot
    action_category: ActionCategory
    evidence_note: str


class _LLMGeneratedPlanPayload(BaseModel):
    """Schema for Gemini structured JSON output."""

    model_config = ConfigDict(extra="forbid")

    headline_verdict: str
    indoor_plant_myth_note: str
    actions: list[_LLMGeneratedAction] = Field(min_length=6, max_length=6)


def build_plan_prompt_payload(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
) -> str:
    """Serialize snapshot, coarse profile, and deterministic impact payload into XML-delimited JSON."""
    metrics = {
        k: {
            "reduction_pct": v.reduction_pct,
            "baseline_value": v.baseline_value,
            "post_action_value": v.post_action_value,
            "unit": v.unit,
        }
        for k, v in impact.action_impacts.items()
    }
    prompt_data = {
        "city": snapshot.location.city,
        "aqi": snapshot.aqi,
        "category": snapshot.category.value,
        "pm25_ugm3": snapshot.pm25_ugm3,
        "best_window": f"{snapshot.best_window.start_hour}-{snapshot.best_window.end_hour} ({snapshot.best_window.average_pm25_ugm3} µg/m³)",
        "worst_window": f"{snapshot.worst_window.start_hour}-{snapshot.worst_window.end_hour} ({snapshot.worst_window.average_pm25_ugm3} µg/m³)",
        "profile": profile.model_dump(),
        "impact_ground_truth": {
            "baseline_24h_pm25_ugm3": impact.baseline_pm25_exposure_ugm3,
            "post_plan_24h_pm25_ugm3": impact.post_plan_pm25_exposure_ugm3,
            "total_reduction_pct": impact.total_exposure_reduction_pct,
            "room_ach": impact.room_ach_with_filtration,
            "recommended_cadr_m3h": impact.recommended_cadr_m3h,
            "co2_avoided_kg_per_week": impact.transport_impact.co2_avoided_kg_per_week,
            "pm25_avoided_g_per_week": impact.transport_impact.pm25_avoided_g_per_week,
            "metrics": metrics,
        },
    }
    return f"<context_and_impact_ground_truth>\n{json.dumps(prompt_data, ensure_ascii=False)}\n</context_and_impact_ground_truth>"


def build_chat_user_payload(
    cleaned_q: str,
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
) -> str:
    """Format XML-delimited ground truth and user question for Gemini chat."""
    return (
        f"<ground_truth>City: {snapshot.location.city}, AQI: {snapshot.aqi} ({snapshot.category.value}), PM2.5: {snapshot.pm25_ugm3} µg/m³. "
        f"Best: {snapshot.best_window.start_hour}-{snapshot.best_window.end_hour} ({snapshot.best_window.average_pm25_ugm3} µg/m³). "
        f"Worst: {snapshot.worst_window.start_hour}-{snapshot.worst_window.end_hour} ({snapshot.worst_window.average_pm25_ugm3} µg/m³). "
        f"Room: {profile.room_area_sqft} sq ft, Target CADR: {impact.recommended_cadr_m3h} m³/h. "
        f"Plan drops 24h PM2.5 from {impact.baseline_pm25_exposure_ugm3} to {impact.post_plan_pm25_exposure_ugm3} µg/m³ ({impact.total_exposure_reduction_pct}%).</ground_truth>\n"
        f"<user_query>{cleaned_q}</user_query>"
    )


def merge_llm_plan_with_ground_truth(
    parsed: _LLMGeneratedPlanPayload,
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
    language: SupportedLanguage,
    baseline_plan: PersonalizedPlanResponse,
    model_name: str,
) -> PersonalizedPlanResponse:
    """Merge validated Gemini narrative fields with immutable deterministic ImpactMetric objects."""
    merged_actions = [
        PlanActionItem(
            action_id=sanitize_text(act.action_id)
            or baseline_plan.actions[idx % len(baseline_plan.actions)].action_id,
            title=sanitize_text(act.title),
            why=sanitize_text(act.why),
            steps=[sanitize_text(s) for s in act.steps],
            effort=act.effort,
            cost_inr_band=sanitize_text(act.cost_inr_band),
            time_of_day=act.time_of_day,
            action_category=act.action_category,
            evidence_note=sanitize_text(act.evidence_note),
            impact=impact.action_impacts.get(
                act.metric_id, baseline_plan.actions[idx % len(baseline_plan.actions)].impact
            ),
        )
        for idx, act in enumerate(parsed.actions)
    ]
    plant_note = sanitize_text(parsed.indoor_plant_myth_note)
    if "plant" not in plant_note.lower() and "पौध" not in plant_note:
        plant_note = baseline_plan.indoor_plant_myth_note

    return PersonalizedPlanResponse(
        location=snapshot.location,
        snapshot=snapshot,
        profile=profile,
        language=language,
        headline_verdict=sanitize_text(parsed.headline_verdict),
        indoor_plant_myth_note=plant_note,
        actions=merged_actions,
        severe_day_top_actions=merged_actions[:3],
        impact_summary=impact,
        safety_disclaimer=baseline_plan.safety_disclaimer,
        emergency_card=baseline_plan.emergency_card,
        demo_mode=snapshot.demo_mode,
        generation_source=model_name,
    )
