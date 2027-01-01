"""[HIGH] Nutrition, constrained macro optimizer, per-meal specs, snapshots, and meal logs."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, Query

from backend.core.exceptions import NotFoundError
from backend.db.connection import get_db
from backend.repositories import nutrition_repo
from backend.schemas.nutrition import MealLogCreate, OptimizeRequest, SaveMealPlanRequest
from backend.services import nutrition_service

router = APIRouter(prefix="/nutrition", tags=["Nutrition & Macro Tuning"])


@router.get("/targets")
def get_targets(conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return nutrition_service.compute_nutrition_targets(conn)


@router.get("/plan")
def get_plan(
    tier: str = Query(default="cheap", pattern="^(cheap|medium|expensive|mixed)$"),
    optimize_for: str = Query(default="balanced", pattern="^(min_cost|balanced|macro_precision)$"),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return nutrition_service.build_meal_plan(conn, tier=tier, optimize_for=optimize_for)


@router.post("/optimize")
def optimize_plan(payload: OptimizeRequest, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return nutrition_service.run_optimizer(conn, payload)


@router.post("/plans/save")
def save_plan(payload: SaveMealPlanRequest, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return nutrition_service.save_plan_snapshot(conn, payload.optimize_request, payload.plan_date)


@router.get("/plans/latest")
def get_latest_plan(conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    snap = nutrition_repo.get_latest_meal_plan_snapshot(conn)
    if not snap:
        raise NotFoundError("No saved meal plan snapshot yet.")
    return snap


@router.get("/meals/{slot}/spec")
def get_meal_spec(
    slot: str,
    tier: str = Query(default="cheap", pattern="^(cheap|medium|expensive|mixed)$"),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return nutrition_service.get_meal_slot_spec(conn, slot=slot, tier=tier)


@router.post("/logs")
def create_meal_log(payload: MealLogCreate, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return nutrition_service.log_meal(conn, payload)


@router.get("/logs/summary")
def get_meal_log_summary(
    log_date: str | None = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return nutrition_service.get_daily_meal_log_summary(conn, log_date)


@router.delete("/logs/{log_id}")
def delete_meal_log(log_id: int, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    if not nutrition_repo.delete_meal_log(conn, log_id):
        raise NotFoundError(f"Meal log {log_id} not found")
    return {"deleted": True, "id": log_id}
