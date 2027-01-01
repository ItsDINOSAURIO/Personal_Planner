"""[LOW] Adaptive feedback loop router."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, Query

from backend.db.connection import get_db
from backend.repositories import feedback_repo
from backend.schemas.feedback import SuggestionResolveRequest
from backend.services import feedback_service

router = APIRouter(prefix="/feedback", tags=["Adaptive Feedback"])


@router.get("/suggestions")
def list_suggestions(
    status: str | None = Query(default=None, pattern="^(pending|accepted|dismissed)$"),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict[str, Any]]:
    return feedback_repo.list_suggestions(conn, status=status)


@router.post("/evaluate")
def evaluate_feedback(conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return feedback_service.evaluate_weekly_feedback(conn)


@router.post("/suggestions/{suggestion_id}/resolve")
def resolve_suggestion(
    suggestion_id: int,
    payload: SuggestionResolveRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return feedback_service.resolve_suggestion(conn, suggestion_id, payload.status)
