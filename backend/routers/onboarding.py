"""Persistent onboarding & personalization router."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends

from backend.db.connection import get_db
from backend.schemas.onboarding import (
    OnboardingCompleteAnswers,
    OnboardingDraftUpdate,
    OnboardingPreviewRequest,
    OnboardingSyncRequest,
)
from backend.services import onboarding_service

router = APIRouter(prefix="/onboarding", tags=["Onboarding & Personalization"])


@router.get("/status")
def get_onboarding_status(conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return onboarding_service.get_status(conn)


@router.put("/draft")
def put_onboarding_draft(
    payload: OnboardingDraftUpdate, conn: sqlite3.Connection = Depends(get_db)
) -> dict[str, Any]:
    return onboarding_service.save_draft(conn, payload)


@router.post("/sync")
def sync_onboarding_draft(
    payload: OnboardingSyncRequest, conn: sqlite3.Connection = Depends(get_db)
) -> dict[str, Any]:
    return onboarding_service.sync_draft(conn, payload)


@router.post("/preview")
def preview_onboarding(
    payload: OnboardingPreviewRequest, conn: sqlite3.Connection = Depends(get_db)
) -> dict[str, Any]:
    return onboarding_service.derive_personalization(conn, payload.answers)


@router.post("/complete")
def complete_onboarding(
    payload: OnboardingCompleteAnswers, conn: sqlite3.Connection = Depends(get_db)
) -> dict[str, Any]:
    return onboarding_service.complete_onboarding(conn, payload)


@router.post("/reset")
def reset_onboarding(conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return onboarding_service.reset_onboarding(conn)
