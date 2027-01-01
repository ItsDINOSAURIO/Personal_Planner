"""Training rotation, movement library, and session log router."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends

from backend.db.connection import get_db
from backend.schemas.training import TrainingLogCreate
from backend.services import training_service

router = APIRouter(prefix="/training", tags=["Training"])


@router.get("")
def get_training(conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return training_service.get_training_overview(conn)


@router.post("/logs")
def log_training(payload: TrainingLogCreate, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return training_service.log_training_session(
        conn,
        log_date=payload.log_date,
        session_code=payload.session_code,
        status=payload.status,
        rpe=payload.rpe,
        chest_symptom=payload.chest_symptom,
        neck_symptom=payload.neck_symptom,
        notes=payload.notes,
    )
