"""Health check router."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter

from backend.core.config import get_settings
from backend.schemas.common import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    s = get_settings()
    return HealthResponse(
        status="ok",
        service="personal-planner-api",
        version=s.app_version,
        today=date.today().isoformat(),
        env=s.env,
        db_dialect=s.db_dialect,
    )
