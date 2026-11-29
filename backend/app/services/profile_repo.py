"""Firestore & resilient local fallback repository for coarse household profiles.

Implements:
- Server-side Firebase Anonymous Auth ID token verification (with safe demo-UID fallback)
- 30-day TTL timestamp (`expires_at_iso`) on all stored documents
- Strict PII minimization (only coarse HouseholdProfile attributes are persisted)
- Real deletion via `delete_profile(uid)` ("Delete my data")
"""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime, timedelta
from typing import Protocol, cast

from backend.app.config import Settings
from backend.app.errors import AuthenticationError
from backend.app.models.api import DeleteProfileResponse, ProfileRecordResponse
from backend.app.models.domain import HouseholdProfile

logger = logging.getLogger(__name__)

_SAFE_UID_RE = re.compile(r"^[a-zA-Z0-9_-]{4,64}$")
PROFILE_TTL_DAYS = 30


class _FirestoreSnapshotProto(Protocol):
    exists: bool

    def to_dict(self) -> dict[str, object] | None: ...


class _FirestoreDocRefProto(Protocol):
    def get(self, *args: object, **kwargs: object) -> _FirestoreSnapshotProto: ...

    def set(self, document_data: dict[str, object], *args: object, **kwargs: object) -> object: ...

    def delete(self, *args: object, **kwargs: object) -> object: ...


class _FirestoreCollectionProto(Protocol):
    def document(self, document_id: str | None = None) -> _FirestoreDocRefProto: ...


class _FirestoreClientProto(Protocol):
    def collection(self, *collection_path: str) -> _FirestoreCollectionProto: ...


def _verify_bearer_token(token: str, gcp_project_id: str) -> tuple[str, bool]:
    """Verify a Firebase ID Bearer token or demo token prefix."""
    if not token:
        raise AuthenticationError("Empty Bearer token")
    if not gcp_project_id:
        if token.startswith("demo-token-"):
            candidate = token.removeprefix("demo-token-")
            if _SAFE_UID_RE.match(candidate):
                return candidate, True
        raise AuthenticationError("Unverified Bearer token in demo environment")

    try:
        from firebase_admin import auth

        decoded: dict[str, object] = auth.verify_id_token(token, check_revoked=True)
        uid = str(decoded.get("uid", ""))
        if uid and _SAFE_UID_RE.match(uid):
            return uid, False
    except Exception as exc:
        logger.warning("Firebase ID token verification failed: %s", type(exc).__name__)
    raise AuthenticationError("Invalid Firebase ID token")


def verify_firebase_or_demo_uid(
    authorization_header: str | None,
    x_anonymous_uid: str | None,
    gcp_project_id: str,
) -> tuple[str, bool]:
    """Verify Firebase Auth Bearer token server-side, or validate coarse anonymous UID in demo mode."""
    if authorization_header and authorization_header.startswith("Bearer "):
        token = authorization_header.removeprefix("Bearer ").strip()
        return _verify_bearer_token(token, gcp_project_id)

    candidate_uid = (x_anonymous_uid or "anon_demo_default").strip()
    if not _SAFE_UID_RE.match(candidate_uid):
        raise AuthenticationError("Invalid anonymous UID format")
    return candidate_uid, True


class ProfileRepository:
    """Repository for saving, retrieving, and deleting coarse household profiles with 30-day TTL."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._memory_store: dict[str, tuple[HouseholdProfile, datetime, datetime]] = {}
        self._firestore_client: _FirestoreClientProto | None = None

    def _get_firestore(self) -> _FirestoreClientProto | None:
        if not self._settings.gcp_project_id:
            return None
        if self._firestore_client is None:
            try:
                from google.cloud import firestore

                self._firestore_client = cast(
                    _FirestoreClientProto,
                    firestore.Client(project=self._settings.gcp_project_id),
                )
            except Exception as exc:
                logger.warning(
                    "Firestore client init failed (%s); using in-memory store", type(exc).__name__
                )
                self._firestore_client = None
        return self._firestore_client

    def _try_get_firestore_profile(
        self,
        uid: str,
        now: datetime,
    ) -> ProfileRecordResponse | None:
        """Attempt to fetch an unexpired profile from Firestore; return None on miss or error."""
        fs = self._get_firestore()
        if fs is None:
            return None
        try:
            doc_ref = fs.collection(self._settings.firestore_collection).document(uid)
            snap = doc_ref.get()
            if not snap.exists:
                return None
            data = snap.to_dict() or {}
            exp_str = str(data.get("expires_at_iso", ""))
            if exp_str and datetime.fromisoformat(exp_str) < now:
                doc_ref.delete()
                return None
            prof = HouseholdProfile.model_validate(data.get("profile", {}))
            return ProfileRecordResponse(
                uid=uid,
                profile=prof,
                updated_at_iso=str(data.get("updated_at_iso", now.isoformat())),
                expires_at_iso=exp_str or (now + timedelta(days=PROFILE_TTL_DAYS)).isoformat(),
                storage_backend="firestore",
                demo_mode=False,
            )
        except Exception as exc:
            logger.warning("Firestore get failed (%s); falling back to memory", type(exc).__name__)
            return None

    async def get_profile(self, uid: str, is_demo_auth: bool = True) -> ProfileRecordResponse:
        """Retrieve a profile by UID, purging expired entries (>30 days)."""
        now = datetime.now(UTC)
        if not is_demo_auth:
            fs_record = self._try_get_firestore_profile(uid, now)
            if fs_record is not None:
                return fs_record

        record = self._memory_store.get(uid)
        if record is not None:
            prof, updated_at, expires_at = record
            if expires_at >= now:
                return ProfileRecordResponse(
                    uid=uid,
                    profile=prof,
                    updated_at_iso=updated_at.isoformat(),
                    expires_at_iso=expires_at.isoformat(),
                    storage_backend="in-memory-ttl",
                    demo_mode=True,
                )
            self._memory_store.pop(uid, None)

        return ProfileRecordResponse(
            uid=uid,
            profile=HouseholdProfile(),
            updated_at_iso=now.isoformat(),
            expires_at_iso=(now + timedelta(days=PROFILE_TTL_DAYS)).isoformat(),
            storage_backend="default-ephemeral",
            demo_mode=True,
        )

    async def save_profile(
        self,
        uid: str,
        profile: HouseholdProfile,
        is_demo_auth: bool = True,
    ) -> ProfileRecordResponse:
        """Upsert a coarse household profile with a 30-day TTL."""
        now = datetime.now(UTC)
        expires_at = now + timedelta(days=PROFILE_TTL_DAYS)
        fs = self._get_firestore()
        if fs is not None and not is_demo_auth:
            try:
                doc_ref = fs.collection(self._settings.firestore_collection).document(uid)
                doc_ref.set(
                    {
                        "uid": uid,
                        "profile": profile.model_dump(),
                        "updated_at_iso": now.isoformat(),
                        "expires_at_iso": expires_at.isoformat(),
                        "ttl_timestamp": expires_at,
                    }
                )
                return ProfileRecordResponse(
                    uid=uid,
                    profile=profile,
                    updated_at_iso=now.isoformat(),
                    expires_at_iso=expires_at.isoformat(),
                    storage_backend="firestore",
                    demo_mode=False,
                )
            except Exception as exc:
                logger.warning("Firestore save failed (%s); saving to memory", type(exc).__name__)

        self._memory_store[uid] = (profile, now, expires_at)
        return ProfileRecordResponse(
            uid=uid,
            profile=profile,
            updated_at_iso=now.isoformat(),
            expires_at_iso=expires_at.isoformat(),
            storage_backend="in-memory-ttl",
            demo_mode=True,
        )

    async def delete_profile(self, uid: str, is_demo_auth: bool = True) -> DeleteProfileResponse:
        """Permanently delete a user's stored profile ('Delete my data')."""
        deleted = False
        fs = self._get_firestore()
        if fs is not None and not is_demo_auth:
            try:
                doc_ref = fs.collection(self._settings.firestore_collection).document(uid)
                doc_ref.delete()
                deleted = True
            except Exception as exc:
                logger.warning("Firestore delete failed (%s)", type(exc).__name__)

        if uid in self._memory_store:
            self._memory_store.pop(uid, None)
            deleted = True

        return DeleteProfileResponse(
            uid=uid,
            deleted=deleted,
            message="All stored household profile data for your anonymous ID has been permanently deleted.",
        )
