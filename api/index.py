"""Vercel Python serverless entrypoint exposing the FastAPI application (`app`)."""

from __future__ import annotations

from backend.app.main import app

__all__ = ["app"]
