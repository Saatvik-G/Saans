"""Versioned /api/v1 endpoints for Saans."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from fastapi.responses import StreamingResponse

from backend.app.config import Settings
from backend.app.dependencies import (
    get_air_service,
    get_app_settings,
    get_gemini_service,
    get_profile_repo,
)
from backend.app.models.api import (
    ChatRequest,
    CommunityBriefRequest,
    CommunityBriefResponse,
    DeleteProfileResponse,
    LocationSearchResponse,
    PersonalizedPlanResponse,
    PlanRequest,
    ProfileRecordResponse,
)
from backend.app.models.domain import AirQualitySnapshot, HouseholdProfile
from backend.app.services.air_service import AirQualityService
from backend.app.services.gemini_service import GeminiPlannerService, build_community_action_brief
from backend.app.services.profile_repo import ProfileRepository, verify_firebase_or_demo_uid

router = APIRouter(prefix="/api/v1", tags=["v1"])


@router.get("/locations", response_model=LocationSearchResponse)
async def search_locations(
    q: Annotated[str, Query(min_length=0, max_length=80)] = "",
    air_service: AirQualityService = Depends(get_air_service),
) -> LocationSearchResponse:
    """Autocomplete city/location search returning coarse 2-decimal coordinates."""
    return await air_service.search_locations(q)


@router.get("/air", response_model=AirQualitySnapshot)
async def get_air_quality_snapshot(
    request: Request,
    response: Response,
    lat: Annotated[float, Query(ge=-90.0, le=90.0, description="Latitude (-90 to 90)")],
    lon: Annotated[float, Query(ge=-180.0, le=180.0, description="Longitude (-180 to 180)")],
    city: Annotated[str | None, Query(max_length=80)] = None,
    air_service: AirQualityService = Depends(get_air_service),
) -> AirQualitySnapshot | Response:
    """Return normalized current AQI, pollutants, 24h forecast, and best/worst windows (15m cached)."""
    snapshot, etag = await air_service.get_air_snapshot(lat=lat, lon=lon, city_hint=city)
    if_none_match = request.headers.get("if-none-match")
    response.headers["ETag"] = etag
    response.headers["Cache-Control"] = "public, max-age=900"
    if if_none_match and if_none_match == etag:
        return Response(
            status_code=304, headers={"ETag": etag, "Cache-Control": "public, max-age=900"}
        )
    return snapshot


@router.post("/plan", response_model=PersonalizedPlanResponse)
async def create_personalized_plan(
    payload: PlanRequest,
    air_service: AirQualityService = Depends(get_air_service),
    gemini_service: GeminiPlannerService = Depends(get_gemini_service),
) -> PersonalizedPlanResponse:
    """Generate a personalized daily smog plan grounded in deterministic Impact Engine calculations."""
    snapshot, _etag = await air_service.get_air_snapshot(
        lat=payload.location.lat,
        lon=payload.location.lon,
        city_hint=payload.location.city,
    )
    return await gemini_service.generate_personalized_plan(
        snapshot=snapshot,
        profile=payload.profile,
        language=payload.language,
    )


@router.post("/chat")
async def stream_ask_saans_chat(
    payload: ChatRequest,
    air_service: AirQualityService = Depends(get_air_service),
    gemini_service: GeminiPlannerService = Depends(get_gemini_service),
) -> StreamingResponse:
    """Stream grounded Q&A via Server-Sent Events (SSE) scoped to air quality & sustainability."""
    snapshot, _etag = await air_service.get_air_snapshot(
        lat=payload.location.lat,
        lon=payload.location.lon,
        city_hint=payload.location.city,
    )

    async def _event_generator() -> AsyncIterator[str]:
        async for chunk in gemini_service.stream_chat_answer(
            question=payload.question,
            snapshot=snapshot,
            profile=payload.profile,
            language=payload.language,
        ):
            data = json.dumps({"text": chunk}, ensure_ascii=False)
            yield f"data: {data}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        _event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/community-brief", response_model=CommunityBriefResponse)
async def create_community_brief(
    payload: CommunityBriefRequest,
    air_service: AirQualityService = Depends(get_air_service),
) -> CommunityBriefResponse:
    """Generate a shareable Neighborhood Action Brief for RWAs and schools with N-household impact."""
    snapshot, _etag = await air_service.get_air_snapshot(
        lat=payload.location.lat,
        lon=payload.location.lon,
        city_hint=payload.location.city,
    )
    return build_community_action_brief(payload, snapshot)


def _resolve_uid(
    authorization: str | None,
    x_anonymous_uid: str | None,
    settings: Settings,
) -> tuple[str, bool]:
    try:
        return verify_firebase_or_demo_uid(
            authorization_header=authorization,
            x_anonymous_uid=x_anonymous_uid,
            gcp_project_id=settings.gcp_project_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@router.get("/profile", response_model=ProfileRecordResponse)
async def get_household_profile(
    authorization: Annotated[str | None, Header()] = None,
    x_anonymous_uid: Annotated[str | None, Header()] = None,
    repo: ProfileRepository = Depends(get_profile_repo),
    settings: Settings = Depends(get_app_settings),
) -> ProfileRecordResponse:
    """Fetch stored coarse household profile keyed by verified anonymous UID."""
    uid, is_demo = _resolve_uid(authorization, x_anonymous_uid, settings)
    return await repo.get_profile(uid=uid, is_demo_auth=is_demo)


@router.put("/profile", response_model=ProfileRecordResponse)
async def update_household_profile(
    profile: HouseholdProfile,
    authorization: Annotated[str | None, Header()] = None,
    x_anonymous_uid: Annotated[str | None, Header()] = None,
    repo: ProfileRepository = Depends(get_profile_repo),
    settings: Settings = Depends(get_app_settings),
) -> ProfileRecordResponse:
    """Save coarse household profile with 30-day TTL."""
    uid, is_demo = _resolve_uid(authorization, x_anonymous_uid, settings)
    return await repo.save_profile(uid=uid, profile=profile, is_demo_auth=is_demo)


@router.delete("/profile", response_model=DeleteProfileResponse)
async def delete_household_profile(
    authorization: Annotated[str | None, Header()] = None,
    x_anonymous_uid: Annotated[str | None, Header()] = None,
    repo: ProfileRepository = Depends(get_profile_repo),
    settings: Settings = Depends(get_app_settings),
) -> DeleteProfileResponse:
    """Permanently erase stored household profile ('Delete my data')."""
    uid, is_demo = _resolve_uid(authorization, x_anonymous_uid, settings)
    return await repo.delete_profile(uid=uid, is_demo_auth=is_demo)
