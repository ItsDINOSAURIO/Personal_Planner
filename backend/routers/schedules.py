"""Schedules and .ics calendar export router."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from backend.db.connection import get_db
from backend.schemas.schedule import WeeklyPlanSave
from backend.services import schedule_service

router = APIRouter(prefix="/schedules", tags=["Schedules"])


@router.get("/templates")
def get_templates(conn: sqlite3.Connection = Depends(get_db)) -> list[dict[str, Any]]:
    return schedule_service.list_templates_with_health(conn)


@router.get("/week")
def get_week(
    week_start: str | None = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return schedule_service.get_week_plan(conn, week_start)


@router.put("/week")
def save_week(payload: WeeklyPlanSave, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return schedule_service.save_week_plan(conn, payload.week_start, payload.days)


@router.get("/export.ics")
def export_ics(
    week_start: str | None = None,
    days: str | None = Query(default=None, description="Comma-separated 7 day codes"),
    conn: sqlite3.Connection = Depends(get_db),
) -> Response:
    ics_text, filename = schedule_service.export_weekly_ics(conn, week_start=week_start, days_csv=days)
    return Response(
        content=ics_text,
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
