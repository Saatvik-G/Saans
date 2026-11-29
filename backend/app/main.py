"""FastAPI application entrypoint serving /api/v1, health probes, and built React static assets."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api.v1.routes import router as v1_router
from backend.app.config import Settings, get_settings
from backend.app.constants import CONSTANTS_VERSION
from backend.app.dependencies import get_http_client, get_rate_limiter
from backend.app.errors import register_exception_handlers
from backend.app.logging_config import configure_logging
from backend.app.middleware import SecurityAndObservabilityMiddleware

APP_VERSION = "1.0.0"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Manage startup logging and graceful shutdown of shared async HTTP connection pool."""
    settings = get_settings()
    configure_logging(settings.log_level)
    yield
    await get_http_client().close()


def _register_ops_probes(app: FastAPI, settings: Settings) -> None:
    """Register liveness (/healthz) and readiness (/readyz) probes."""

    @app.get("/healthz", tags=["ops"])
    async def healthz() -> dict[str, str]:
        return {"status": "ok", "service": "saans", "version": APP_VERSION}

    @app.get("/readyz", tags=["ops"])
    async def readyz() -> dict[str, object]:
        return {
            "status": "ready",
            "constants_version": CONSTANTS_VERSION,
            "live_air_enabled": settings.is_live_air_enabled,
            "live_gemini_enabled": settings.is_live_gemini_enabled,
            "demo_fallback_ready": True,
        }


def _mount_frontend_spa(app: FastAPI) -> None:
    """Mount compiled React static assets and SPA catch-all route if dist folder exists."""
    dist_dir = (Path(__file__).resolve().parents[2] / "frontend" / "dist").resolve()
    if not dist_dir.is_dir():
        return
    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False, response_model=None)
    async def serve_spa(full_path: str) -> FileResponse | JSONResponse:
        if full_path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "API endpoint not found"})
        candidate = (dist_dir / full_path).resolve()
        if full_path and candidate.is_file() and candidate.is_relative_to(dist_dir):
            return FileResponse(str(candidate))
        index_file = dist_dir / "index.html"
        if index_file.is_file():
            return FileResponse(str(index_file))
        return JSONResponse(status_code=404, content={"detail": "Frontend build not found"})


def _configure_middleware(app: FastAPI, settings: Settings) -> None:
    """Register CORS, GZip compression, and security/rate-limiting middleware."""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=[
            "Content-Type",
            "Authorization",
            "X-Anonymous-UID",
            "X-Request-ID",
            "If-None-Match",
        ],
        expose_headers=["ETag", "X-Request-ID"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=500)
    app.add_middleware(
        SecurityAndObservabilityMiddleware,
        rate_limiter=get_rate_limiter(),
        max_request_bytes=settings.max_request_bytes,
    )


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    is_dev = settings.app_env in ("development", "test")

    app = FastAPI(
        title="Saans API — Breathe Smarter Through Smog Season",
        version=APP_VERSION,
        description="Citizen Air-Quality Field Almanac & Deterministic Impact Engine.",
        docs_url="/docs" if is_dev else None,
        redoc_url="/redoc" if is_dev else None,
        openapi_url="/openapi.json" if is_dev else None,
        lifespan=lifespan,
    )
    register_exception_handlers(app)
    _configure_middleware(app, settings)
    app.include_router(v1_router)
    _register_ops_probes(app, settings)
    _mount_frontend_spa(app)
    return app


app = create_app()
