"""Dashboard summary router."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, Query

from backend.db.connection import get_db
from backend.repositories import feedback_repo, profile_repo, research_repo, tracking_repo
from backend.services import nutrition_service, safety_service, schedule_service, training_service

router = APIRouter(tags=["Dashboard"])


@router.get("/dashboard")
def get_dashboard(
    tier: str = Query(default="cheap", pattern="^(cheap|medium|expensive|mixed)$"),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    profile = profile_repo.get_profile(conn)
    safety = safety_service.evaluate_safety_and_readiness(conn)
    rotation = training_service.compute_next_rotation(conn)
    next_session = (
        training_service.adapt_session_for_safety(rotation["next_session"], safety)
        if rotation["next_session"]
        else None
    )
    bundle = nutrition_service.build_meal_plan(conn, tier=tier)
    plan = bundle["plan"]
    today_iso = date.today().isoformat()
    meal_logs = nutrition_service.get_daily_meal_log_summary(conn, today_iso)

    return {
        "today": today_iso,
        "profile": profile,
        "safety": safety,
        "latest_checkin": tracking_repo.get_latest_checkin(conn),
        "next_session": next_session,
        "today_schedule": schedule_service.get_today_schedule(conn),
        "nutrition": bundle["targets"],
        "meal_plan_preview": {
            "tier": plan["tier"],
            "daily_totals": plan["daily_totals"],
            "weekly_cost_mxn": plan["weekly_cost_mxn"],
            "macro_score": plan["daily_summary"]["macro_score"],
            "stale_ingredient_slots": plan["stale_ingredient_slots"],
            "eaten_today": meal_logs["eaten"],
        },
        "pending_suggestions": len(feedback_repo.list_suggestions(conn, status="pending")),
        "research_summary": research_repo.summarize_by_status(conn),
    }
