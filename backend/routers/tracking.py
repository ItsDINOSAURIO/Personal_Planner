"""Weight logs and daily check-ins router."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, Query

from backend.db.connection import get_db
from backend.repositories import tracking_repo
from backend.schemas.tracking import CheckinCreate, WeightLogCreate
from backend.services.nutrition_service import compute_nutrition_targets
from backend.services.safety_service import evaluate_safety_and_readiness

router = APIRouter(tags=["Tracking"])


@router.get("/weights")
def list_weights(
    limit: int = Query(default=30, ge=1, le=365),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict[str, Any]]:
    return tracking_repo.list_weights(conn, limit=limit)


@router.post("/weights")
def add_weight(payload: WeightLogCreate, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    log_date = payload.log_date or date.today().isoformat()
    tracking_repo.upsert_weight(
        conn, log_date=log_date, weight_kg=payload.weight_kg, waist_cm=payload.waist_cm, notes=payload.notes
    )
    return compute_nutrition_targets(conn)


@router.get("/checkins")
def list_checkins(
    limit: int = Query(default=14, ge=1, le=180),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict[str, Any]]:
    return tracking_repo.list_checkins(conn, limit=limit)


@router.post("/checkins")
def add_checkin(payload: CheckinCreate, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    log_date = payload.log_date or date.today().isoformat()
    tracking_repo.upsert_checkin(
        conn,
        log_date=log_date,
        sleep_hours=payload.sleep_hours,
        sleep_quality=payload.sleep_quality,
        fatigue=payload.fatigue,
        stress=payload.stress,
        symptoms_chest=payload.symptoms_chest,
        symptoms_neck=payload.symptoms_neck,
        notes=payload.notes,
    )
    return {"saved_date": log_date, "safety": evaluate_safety_and_readiness(conn)}
