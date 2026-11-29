"""Application configuration loaded from environment variables and optional Secret Manager."""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


def _fetch_secret_from_gcp(project_id: str, secret_id: str) -> str | None:
    """Fetch a secret payload from Google Cloud Secret Manager if enabled."""
    if not project_id:
        return None
    try:
        from google.cloud import secretmanager

        client = secretmanager.SecretManagerServiceClient()
        name = f"projects/{project_id}/secrets/{secret_id}/versions/latest"
        response = client.access_secret_version(request={"name": name})
        payload: str = response.payload.data.decode("UTF-8").strip()
        return payload
    except Exception as exc:
        logger.warning(
            "Secret Manager lookup failed for %s; falling back to env/demo mode: %s",
            secret_id,
            type(exc).__name__,
        )
        return None


class Settings(BaseSettings):
    """Strongly-typed application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "staging", "production", "test"] = "development"
    app_port: int = Field(default=8080, ge=1, le=65535)
    log_level: str = "INFO"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    google_air_quality_api_key: str = ""
    google_maps_api_key: str = ""

    gcp_project_id: str = ""
    firestore_collection: str = "saans_profiles"
    enable_secret_manager: bool = False

    allowed_origins: str = "http://localhost:5173,http://localhost:8080,http://127.0.0.1:8080"
    rate_limit_per_minute: int = Field(default=60, ge=5, le=10000)
    cache_ttl_seconds: int = Field(default=900, ge=10, le=86400)
    max_request_bytes: int = Field(default=32768, ge=1024, le=1048576)

    def _resolve_single_secret(self, attr_name: str, secret_name: str) -> None:
        """Populate a single setting attribute from Secret Manager if currently empty."""
        if getattr(self, attr_name):
            return
        resolved = _fetch_secret_from_gcp(self.gcp_project_id, secret_name)
        if resolved:
            setattr(self, attr_name, resolved)

    def resolve_secrets(self) -> None:
        """Resolve secrets from Secret Manager if enabled and env vars are empty."""
        if not self.enable_secret_manager or not self.gcp_project_id:
            return
        secret_mappings = (
            ("gemini_api_key", "GEMINI_API_KEY"),
            ("google_air_quality_api_key", "GOOGLE_AIR_QUALITY_API_KEY"),
            ("google_maps_api_key", "GOOGLE_MAPS_API_KEY"),
        )
        for attr_name, secret_name in secret_mappings:
            self._resolve_single_secret(attr_name, secret_name)

    @property
    def cors_origins(self) -> list[str]:
        """Parse comma-separated allowed origins."""
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def is_live_air_enabled(self) -> bool:
        """Return True if a Google Air Quality API key is configured."""
        return bool(self.google_air_quality_api_key or self.google_maps_api_key)

    @property
    def is_live_gemini_enabled(self) -> bool:
        """Return True if a Gemini API key is configured."""
        return bool(self.gemini_api_key or os.environ.get("GEMINI_API_KEY"))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    settings = Settings()
    settings.resolve_secrets()
    return settings
