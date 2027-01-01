"""Personal Health Planner FastAPI application factory."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from backend.core.config import get_settings
from backend.core.exceptions import register_exception_handlers
from backend.core.logging import configure_logging, get_logger
from backend.core.middleware import configure_middleware
from backend.db.connection import get_connection
from backend.db.migrations import run_migrations
from backend.db.seed import seed_db
from backend.routers import (
    dashboard,
    feedback,
    governance,
    health,
    market,
    nutrition,
    onboarding,
    profile,
    research,
    schedules,
    tracking,
    training,
)

logger = get_logger("app")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    conn = get_connection(settings.db_path)
    try:
        applied = run_migrations(conn)
        seed_db(conn)
        logger.info("DB ready at %s (migrations applied: %s)", settings.db_path, applied or "up-to-date")
    finally:
        conn.close()
    yield


def _build_api_router() -> APIRouter:
    api = APIRouter()
    for mod in (
        health,
        onboarding,
        dashboard,
        profile,
        tracking,
        schedules,
        training,
        nutrition,
        market,
        governance,
        feedback,
        research,
    ):
        api.include_router(mod.router)
    return api


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Layered local-first REST API powering constrained macro tuning & meal specifications, "
            "daily market-price ingestion, personal data governance & backups, safety-gated training "
            "rotation, adaptive feedback suggestions, and 40 audited PubMed research links."
        ),
        lifespan=lifespan,
    )

    configure_middleware(app, settings)
    register_exception_handlers(app)

    # Primary versioned API (/api/v1/*)
    api_router = _build_api_router()
    app.include_router(api_router, prefix=settings.api_prefix)
    # Backwards-compatible alias (/api/*) omitted from duplicate OpenAPI schema noise
    app.include_router(api_router, prefix="/api", include_in_schema=False)

    if settings.static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(settings.static_dir)), name="static")
    if settings.discovery_dir.exists():
        app.mount("/discovery", StaticFiles(directory=str(settings.discovery_dir), html=True), name="discovery")

    @app.get("/", include_in_schema=False)
    def serve_index():
        index_path = settings.base_dir / "index.html"
        if not index_path.exists():
            return PlainTextResponse("index.html not found", status_code=404)
        return FileResponse(str(index_path))

    return app


app = create_app()
