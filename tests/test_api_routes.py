"""Tests for /api/v1 endpoints, ETag caching, health checks, and SSE chat streaming."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_and_readiness_endpoints(client: TestClient) -> None:
    h = client.get("/healthz")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    r = client.get("/readyz")
    assert r.status_code == 200
    assert r.json()["status"] == "ready"
    assert r.json()["demo_fallback_ready"] is True

    # Test built SPA static route serving
    root_page = client.get("/")
    assert root_page.status_code in (200, 404)
    missing_api = client.get("/api/v1/nonexistent_route")
    assert missing_api.status_code == 404


def test_locations_search_and_coordinate_rounding(client: TestClient) -> None:
    resp = client.get("/api/v1/locations?q=Del")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["results"]) >= 1
    first = data["results"][0]
    assert first["name"] == "Delhi"
    assert round(first["lat"], 2) == first["lat"]
    assert round(first["lon"], 2) == first["lon"]


def test_air_snapshot_and_etag_304_caching(client: TestClient) -> None:
    # Request with 5 decimal places -> server must round to 2 decimals
    resp1 = client.get("/api/v1/air?lat=28.61394&lon=77.20902&city=Delhi")
    assert resp1.status_code == 200
    etag = resp1.headers.get("etag")
    assert etag is not None
    body = resp1.json()
    assert body["location"]["lat"] == 28.61
    assert body["location"]["lon"] == 77.21
    assert len(body["hourly_forecast"]) == 24
    assert body["best_window"]["start_hour"] == "13:00"
    assert body["worst_window"]["start_hour"] == "06:00"

    # Conditional GET with matching ETag returns 304 Not Modified
    resp2 = client.get(
        "/api/v1/air?lat=28.61111&lon=77.21444&city=Delhi",
        headers={"If-None-Match": etag},
    )
    assert resp2.status_code == 304


def test_create_plan_english_and_hindi(client: TestClient) -> None:
    for lang in ("en", "hi"):
        payload = {
            "location": {"city": "Delhi", "lat": 28.6149, "lon": 77.2099},
            "profile": {
                "city": "Delhi",
                "household_size": 4,
                "has_children_under_5": True,
                "has_elderly": True,
                "has_sensitive_member": True,
                "commute_mode": "car",
                "daily_commute_km": 20.0,
                "has_purifier": False,
                "room_area_sqft": 140.0,
                "windows_sealed": False,
                "cooking_fuel": "lpg",
                "budget_band": "low",
                "can_work_from_home": True,
            },
            "language": lang,
        }
        resp = client.post("/api/v1/plan", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["location"]["lat"] == 28.61
        assert len(data["actions"]) == 6
        assert len(data["severe_day_top_actions"]) == 3
        assert data["emergency_card"]["visible"] is True
        assert data["impact_summary"]["total_exposure_reduction_pct"] > 0


def test_chat_sse_stream_and_scope_refusal(client: TestClient) -> None:
    base_payload = {
        "question": "Can my 3-year-old play outside today?",
        "location": {"city": "Lucknow", "lat": 26.85, "lon": 80.95},
        "profile": {"city": "Lucknow"},
        "language": "en",
    }
    resp = client.post("/api/v1/chat", json=base_payload)
    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers["content-type"]
    text = resp.text
    assert "data:" in text
    assert "[DONE]" in text
    assert "13:00" in text

    # Out-of-scope query refusal
    out_of_scope_payload = {
        **base_payload,
        "question": "Give me stock market tips and crypto trading strategies",
    }
    refusal_resp = client.post("/api/v1/chat", json=out_of_scope_payload)
    assert refusal_resp.status_code == 200
    assert "questions about air quality (AQI)" in refusal_resp.text


def test_community_brief_endpoint(client: TestClient) -> None:
    for lang in ("en", "hi"):
        resp = client.post(
            "/api/v1/community-brief",
            json={
                "location": {"city": "Kolkata", "lat": 22.57, "lon": 88.36},
                "participating_households": 200,
                "avg_commute_Shift_km_per_day": 15.0,
                "language": lang,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["collective_actions"]) == 5
        assert data["weekly_co2_avoided_kg"] > 0
        assert data["waste_burning_pm25_avoided_g"] == 840.0
