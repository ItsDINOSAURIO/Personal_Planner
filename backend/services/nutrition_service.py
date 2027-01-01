"""Nutrition service: adaptive targets, optimized meal specs, single-meal drilldowns, and meal logs."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from backend.core.exceptions import NotFoundError
from backend.repositories import nutrition_repo, onboarding_repo, profile_repo, tracking_repo
from backend.schemas.nutrition import MealLogCreate, OptimizeRequest
from backend.services.macro_optimizer import optimize_daily_plan
from backend.services.market_ingest_service import get_ingredients_with_latest_prices


def compute_nutrition_targets(conn: sqlite3.Connection) -> dict[str, Any]:
    profile = profile_repo.get_profile(conn)
    logs = tracking_repo.list_weights(conn, limit=21)

    current_weight = logs[0]["weight_kg"] if logs else float(profile.get("weight_kg", 89))
    baseline_kcal = int(profile.get("baseline_kcal", 2450))
    protein_per_kg = float(profile.get("protein_g_per_kg", 1.8))

    protein_floor_g = round(current_weight * 1.5)
    protein_target_g = round(current_weight * protein_per_kg)

    today = date.today()
    last_7 = [l["weight_kg"] for l in logs if (today - date.fromisoformat(l["log_date"])).days < 7]
    prev_7 = [l["weight_kg"] for l in logs if 7 <= (today - date.fromisoformat(l["log_date"])).days < 14]
    last_14 = [l["weight_kg"] for l in logs if (today - date.fromisoformat(l["log_date"])).days < 14]

    avg_7 = round(sum(last_7) / len(last_7), 2) if last_7 else None
    prev_7_avg = round(sum(prev_7) / len(prev_7), 2) if prev_7 else None
    avg_14 = round(sum(last_14) / len(last_14), 2) if last_14 else None
    weekly_delta_kg = round(avg_7 - prev_7_avg, 2) if (avg_7 is not None and prev_7_avg is not None) else None

    suggested_kcal = baseline_kcal
    adjustment_reason = "Keep 14-day baseline trial until at least 3 logs exist in both weeks."
    if weekly_delta_kg is not None and len(last_7) >= 3 and len(prev_7) >= 3:
        if weekly_delta_kg > -0.1:
            suggested_kcal = max(1800, baseline_kcal - 150)
            adjustment_reason = (
                f"14-day trend flat/up ({weekly_delta_kg:+.2f} kg/wk): trim ~150 kcal/day "
                "while keeping deficit moderate (≤500 kcal/day guardrail, PMID:34623696)."
            )
        elif weekly_delta_kg < -0.75:
            suggested_kcal = baseline_kcal + 200
            adjustment_reason = (
                f"Weight dropping rapidly ({weekly_delta_kg:+.2f} kg/wk): add ~200 kcal/day "
                "to protect lean mass (PMID:34623696, PMID:40909191)."
            )
        else:
            adjustment_reason = f"Trend on target ({weekly_delta_kg:+.2f} kg/wk): maintain {baseline_kcal} kcal/day."

    protein_kcal = protein_target_g * 4
    fat_g = round((suggested_kcal * 0.28) / 9)
    carbs_g = max(0, round((suggested_kcal - protein_kcal - fat_g * 9) / 4))

    return {
        "current_weight_kg": current_weight,
        "baseline_kcal": baseline_kcal,
        "suggested_kcal": suggested_kcal,
        "adjustment_reason": adjustment_reason,
        "max_recommended_deficit_kcal": 500,
        "protein_g_per_kg": protein_per_kg,
        "protein_target_g": protein_target_g,
        "protein_evidence_plateau_g": protein_floor_g,
        "protein_per_meal_range_g": [round(protein_target_g / 4 - 5), round(protein_target_g / 4 + 5)],
        "carbs_target_g": carbs_g,
        "fat_target_g": fat_g,
        "fiber_range_g": [profile.get("fiber_min_g", 25), profile.get("fiber_max_g", 35)],
        "water_range_l": [profile.get("water_min_l", 2.0), profile.get("water_max_l", 3.0)],
        "creatine_enabled": bool(profile.get("creatine_enabled", 0)),
        "creatine_note": (
            "Creatine monohydrate 3–5 g/day; may increase scale water weight. "
            "Confirm with clinician while chest symptoms are under review."
        ),
        "trend": {
            "avg_7d_kg": avg_7,
            "prev_7d_kg": prev_7_avg,
            "avg_14d_kg": avg_14,
            "weekly_delta_kg": weekly_delta_kg,
            "logs_last_7d": len(last_7),
            "logs_prev_7d": len(prev_7),
            "recent_logs": logs[:14],
        },
        "evidence": ["PMID:40909191", "PMID:34623696", "PMID:36057893", "PMID:40651334", "PMID:38836788"],
    }


def build_meal_plan(
    conn: sqlite3.Connection, tier: str | None = None, optimize_for: str | None = None
) -> dict[str, Any]:
    targets = compute_nutrition_targets(conn)
    prefs = onboarding_repo.get_nutrition_preferences(conn)
    eff_tier = tier or prefs.get("default_tier", "cheap")
    eff_mode = optimize_for or prefs.get("default_optimize_for", "balanced")
    req = OptimizeRequest(
        tier=eff_tier,  # type: ignore[arg-type]
        optimize_for=eff_mode,  # type: ignore[arg-type]
        meal_distribution=prefs.get("meal_distribution") or None,
        excluded_ingredient_ids=prefs.get("excluded_ingredient_ids") or [],
    )
    plan = optimize_daily_plan(conn, req, targets)
    return {"targets": targets, "plan": plan}


def run_optimizer(conn: sqlite3.Connection, req: OptimizeRequest) -> dict[str, Any]:
    targets = compute_nutrition_targets(conn)
    prefs = onboarding_repo.get_nutrition_preferences(conn)
    merged_excl = sorted(set(req.excluded_ingredient_ids or []) | set(prefs.get("excluded_ingredient_ids") or []))
    eff_req = req.model_copy(
        update={
            "meal_distribution": req.meal_distribution or (prefs.get("meal_distribution") or None),
            "excluded_ingredient_ids": merged_excl,
        }
    )
    plan = optimize_daily_plan(conn, eff_req, targets)
    return {"targets": targets, "plan": plan}


def save_plan_snapshot(
    conn: sqlite3.Connection, req: OptimizeRequest, plan_date: str | None = None
) -> dict[str, Any]:
    targets = compute_nutrition_targets(conn)
    plan = optimize_daily_plan(conn, req, targets)
    eff_date = plan_date or date.today().isoformat()
    snap_id = nutrition_repo.save_meal_plan_snapshot(
        conn,
        plan_date=eff_date,
        tier=plan["tier"],
        optimize_for=plan["optimize_for"],
        targets=plan["targets"],
        meals=plan["meals"],
        daily_summary=plan["daily_summary"],
        grocery_list=plan["weekly_groceries"],
        solver_meta=plan["solver_meta"],
    )
    return {"snapshot_id": snap_id, "plan_date": eff_date, "plan": plan}


def get_meal_slot_spec(conn: sqlite3.Connection, slot: str, tier: str = "cheap") -> dict[str, Any]:
    targets = compute_nutrition_targets(conn)
    plan = optimize_daily_plan(conn, OptimizeRequest(tier=tier), targets)  # type: ignore[arg-type]
    meal = next((m for m in plan["meals"] if m["slot"] == slot), None)
    if not meal:
        raise NotFoundError(f"Unknown meal slot: {slot}")

    all_ings = get_ingredients_with_latest_prices(conn)
    swaps: dict[str, list[dict[str, Any]]] = {}
    for item in meal["items"]:
        cat = item["category"]
        swaps[cat] = [
            {
                "id": i["id"],
                "name": i["name"],
                "price_tier": i["price_tier"],
                "protein_per_100g": i["protein_per_100g"],
                "kcal_per_100g": i["kcal_per_100g"],
                "cost_per_30g_protein_mxn": i["cost_per_30g_protein_mxn"],
                "price_per_unit_mxn": i["price_per_unit_mxn"],
            }
            for i in all_ings
            if i["category"] == cat and slot in i.get("allowed_slots", [])
        ]
    return {"meal": meal, "swap_candidates": swaps}


def log_meal(conn: sqlite3.Connection, payload: MealLogCreate) -> dict[str, Any]:
    eff_date = payload.log_date or date.today().isoformat()
    items = [it.model_dump() for it in payload.items]
    totals = {
        "kcal": round(sum(i["kcal"] for i in items)),
        "protein_g": round(sum(i["protein_g"] for i in items), 1),
        "carbs_g": round(sum(i["carbs_g"] for i in items), 1),
        "fat_g": round(sum(i["fat_g"] for i in items), 1),
        "fiber_g": round(sum(i["fiber_g"] for i in items), 1),
        "cost_mxn": round(sum(i["cost_mxn"] for i in items), 2),
    }
    log_id = nutrition_repo.create_meal_log(
        conn,
        log_date=eff_date,
        slot=payload.slot,
        meal_name=payload.meal_name,
        items=items,
        totals=totals,
        notes=payload.notes,
    )
    return {"id": log_id, "log_date": eff_date, "totals": totals, "daily": get_daily_meal_log_summary(conn, eff_date)}


def get_daily_meal_log_summary(conn: sqlite3.Connection, log_date: str | None = None) -> dict[str, Any]:
    eff_date = log_date or date.today().isoformat()
    logs = nutrition_repo.list_meal_logs(conn, log_date=eff_date)
    targets = compute_nutrition_targets(conn)
    eaten = {
        "kcal": round(sum(l["total_kcal"] for l in logs)),
        "protein_g": round(sum(l["total_protein_g"] for l in logs), 1),
        "carbs_g": round(sum(l["total_carbs_g"] for l in logs), 1),
        "fat_g": round(sum(l["total_fat_g"] for l in logs), 1),
        "fiber_g": round(sum(l["total_fiber_g"] for l in logs), 1),
        "cost_mxn": round(sum(l["total_cost_mxn"] for l in logs), 2),
    }
    remaining = {
        "kcal": targets["suggested_kcal"] - eaten["kcal"],
        "protein_g": round(targets["protein_target_g"] - eaten["protein_g"], 1),
        "carbs_g": round(targets["carbs_target_g"] - eaten["carbs_g"], 1),
        "fat_g": round(targets["fat_target_g"] - eaten["fat_g"], 1),
        "fiber_g": round(targets["fiber_range_g"][0] - eaten["fiber_g"], 1),
    }
    return {
        "log_date": eff_date,
        "meals_logged": len(logs),
        "logs": logs,
        "eaten": eaten,
        "remaining": remaining,
        "targets": {
            "kcal": targets["suggested_kcal"],
            "protein_g": targets["protein_target_g"],
            "carbs_g": targets["carbs_target_g"],
            "fat_g": targets["fat_target_g"],
            "fiber_min_g": targets["fiber_range_g"][0],
        },
    }
