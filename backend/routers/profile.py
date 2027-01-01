"""Profile and medical clearance router."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends

from backend.db.connection import get_db
from backend.repositories import profile_repo
from backend.schemas.profile import ClearanceUpdate, ProfileUpdate
from backend.services.safety_service import evaluate_safety_and_readiness

router = APIRouter(tags=["Profile & Safety"])


@router.get("/profile")
def get_profile(conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return {
        "profile": profile_repo.get_profile(conn),
        "clearance": profile_repo.get_clearance(conn),
        "safety": evaluate_safety_and_readiness(conn),
    }


@router.put("/profile")
def update_profile(payload: ProfileUpdate, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    updates = payload.model_dump(exclude_none=True)
    if updates:
        profile_repo.update_profile(conn, updates)
    return get_profile(conn)


@router.put("/clearance")
def update_clearance(payload: ClearanceUpdate, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    clearance = profile_repo.update_clearance(
        conn,
        cardio_cleared=payload.cardio_cleared,
        cervical_cleared=payload.cervical_cleared,
        last_clinical_review=payload.last_clinical_review,
        notes=payload.notes,
    )
    return {"clearance": clearance, "safety": evaluate_safety_and_readiness(conn)}
