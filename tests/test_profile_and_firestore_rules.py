"""Tests for ProfileRepository, Firebase Anonymous Auth token verification, 30-day TTL,
'Delete my data' endpoint, Firestore mocks, Secret Manager mocks, and Firestore rules.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings, _fetch_secret_from_gcp
from backend.app.models.domain import HouseholdProfile
from backend.app.services.profile_repo import ProfileRepository, verify_firebase_or_demo_uid
from backend.app.services.sample_data import resolve_closest_demo_city


def test_profile_crud_and_delete_my_data_flow(client: TestClient) -> None:
    headers = {"X-Anonymous-UID": "anon_user_12345"}

    # 1. GET default ephemeral profile
    r_get1 = client.get("/api/v1/profile", headers=headers)
    assert r_get1.status_code == 200
    assert r_get1.json()["uid"] == "anon_user_12345"

    # 2. PUT updated household profile
    updated_profile = {
        "city": "Lucknow",
        "household_size": 5,
        "has_children_under_5": True,
        "has_elderly": True,
        "has_sensitive_member": True,
        "commute_mode": "metro",
        "daily_commute_km": 18.0,
        "has_purifier": True,
        "room_area_sqft": 180.0,
        "windows_sealed": True,
        "cooking_fuel": "induction",
        "budget_band": "moderate",
        "can_work_from_home": True,
    }
    r_put = client.put("/api/v1/profile", json=updated_profile, headers=headers)
    assert r_put.status_code == 200
    saved = r_put.json()
    assert saved["profile"]["city"] == "Lucknow"
    assert saved["profile"]["room_area_sqft"] == 180.0
    assert saved["expires_at_iso"] > saved["updated_at_iso"]

    # 3. GET persisted profile
    r_get2 = client.get("/api/v1/profile", headers=headers)
    assert r_get2.status_code == 200
    assert r_get2.json()["profile"]["city"] == "Lucknow"

    # 4. DELETE ('Delete my data') actually deletes
    r_del = client.delete("/api/v1/profile", headers=headers)
    assert r_del.status_code == 200
    assert r_del.json()["deleted"] is True

    # 5. Subsequent GET returns default profile (Lucknow record erased)
    r_get3 = client.get("/api/v1/profile", headers=headers)
    assert r_get3.status_code == 200
    assert r_get3.json()["profile"]["city"] == "Delhi"
    assert r_get3.json()["storage_backend"] == "default-ephemeral"


def test_auth_token_verification_rejects_malformed_tokens(client: TestClient) -> None:
    # Malicious UID characters rejected with 401
    r_bad_uid = client.get(
        "/api/v1/profile",
        headers={"X-Anonymous-UID": "../../etc/passwd"},
    )
    assert r_bad_uid.status_code == 401

    # Unverified bearer token rejected with 401
    r_bad_bearer = client.get(
        "/api/v1/profile",
        headers={"Authorization": "Bearer forged_jwt_token"},
    )
    assert r_bad_bearer.status_code == 401

    # Valid demo bearer token accepted
    uid, is_demo = verify_firebase_or_demo_uid(
        authorization_header="Bearer demo-token-valid_uid_99",
        x_anonymous_uid=None,
        gcp_project_id="",
    )
    assert uid == "valid_uid_99"
    assert is_demo is True


def test_firestore_security_rules_enforce_owner_only_and_coarse_schema() -> None:
    rules_path = Path(__file__).resolve().parents[1] / "firestore.rules"
    assert rules_path.is_file()
    content = rules_path.read_text(encoding="utf-8")
    assert "request.auth != null && request.auth.uid == uid" in content
    assert "saans_profiles/{uid}" in content
    assert "!( 'name' in request.resource.data )" in content


@pytest.mark.asyncio
async def test_firestore_mock_get_save_delete_and_ttl_expiry() -> None:
    settings = Settings(gcp_project_id="mock-gcp-proj", firestore_collection="saans_profiles")
    repo = ProfileRepository(settings=settings)

    mock_doc_ref = MagicMock()
    mock_snap = MagicMock()
    mock_snap.exists = True
    future_iso = (datetime.now(UTC) + timedelta(days=15)).isoformat()
    mock_snap.to_dict.return_value = {
        "uid": "live_uid_1",
        "profile": {"city": "Kolkata", "household_size": 3},
        "updated_at_iso": datetime.now(UTC).isoformat(),
        "expires_at_iso": future_iso,
    }
    mock_doc_ref.get.return_value = mock_snap

    mock_collection = MagicMock()
    mock_collection.document.return_value = mock_doc_ref
    mock_fs = MagicMock()
    mock_fs.collection.return_value = mock_collection
    repo._firestore_client = mock_fs

    # 1. Live Firestore get
    res_get = await repo.get_profile("live_uid_1", is_demo_auth=False)
    assert res_get.storage_backend == "firestore"
    assert res_get.profile.city == "Kolkata"

    # 2. Live Firestore expired document triggers delete
    expired_iso = (datetime.now(UTC) - timedelta(days=2)).isoformat()
    mock_snap.to_dict.return_value["expires_at_iso"] = expired_iso
    res_expired = await repo.get_profile("live_uid_1", is_demo_auth=False)
    mock_doc_ref.delete.assert_called_once()
    assert res_expired.storage_backend == "default-ephemeral"

    # 3. Live Firestore save
    res_save = await repo.save_profile(
        "live_uid_1",
        HouseholdProfile(city="Lucknow"),
        is_demo_auth=False,
    )
    assert res_save.storage_backend == "firestore"
    mock_doc_ref.set.assert_called_once()

    # 4. Live Firestore delete
    res_del = await repo.delete_profile("live_uid_1", is_demo_auth=False)
    assert res_del.deleted is True

    # 5. Firestore mid-operation failure (unavailable/503) falls back cleanly to in-memory store
    mock_doc_ref.get.side_effect = RuntimeError("Firestore 503 Unavailable")
    mock_doc_ref.set.side_effect = RuntimeError("Firestore 503 Unavailable")
    mock_doc_ref.delete.side_effect = RuntimeError("Firestore 503 Unavailable")

    fallback_save = await repo.save_profile(
        "live_uid_1",
        HouseholdProfile(city="Kolkata"),
        is_demo_auth=False,
    )
    assert fallback_save.storage_backend == "in-memory-ttl"
    assert fallback_save.demo_mode is True

    fallback_get = await repo.get_profile("live_uid_1", is_demo_auth=False)
    assert fallback_get.profile.city == "Kolkata"
    assert fallback_get.storage_backend == "in-memory-ttl"

    fallback_del = await repo.delete_profile("live_uid_1", is_demo_auth=False)
    assert fallback_del.deleted is True


def test_secret_manager_and_city_resolution_helpers() -> None:
    assert _fetch_secret_from_gcp("", "GEMINI_API_KEY") is None
    settings = Settings(
        gcp_project_id="test-proj",
        enable_secret_manager=True,
        gemini_api_key="",
        google_air_quality_api_key="",
        google_maps_api_key="",
    )
    with patch("backend.app.config._fetch_secret_from_gcp", return_value="resolved-secret"):
        settings.resolve_secrets()
        assert settings.gemini_api_key == "resolved-secret"
        assert settings.google_air_quality_api_key == "resolved-secret"
        assert settings.google_maps_api_key == "resolved-secret"

    assert resolve_closest_demo_city(28.46, 77.03, "Gurugram") == "delhi"
    assert resolve_closest_demo_city(25.59, 85.14, "Patna") == "lucknow"
    assert resolve_closest_demo_city(19.08, 72.88, None) == "mumbai"
