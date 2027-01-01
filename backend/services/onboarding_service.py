"""Persistent onboarding service: draft sync, Mifflin-St Jeor macro & routine personalization."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any

from backend.repositories import nutrition_repo, onboarding_repo, profile_repo, schedule_repo
from backend.schemas.onboarding import (
    OnboardingCompleteAnswers,
    OnboardingDraftUpdate,
    OnboardingSyncRequest,
)
from backend.services.schedule_service import compute_sleep_hours, current_monday

ACTIVITY_FACTORS: dict[str, float] = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "very_active": 1.725,
}

GOAL_DELTAS: dict[str, int] = {
    "fat_loss": -500,        # Capped by Murphy & Koehler (PMID:34623696)
    "recomposition": -250,
    "maintenance": 0,
    "lean_gain": 200,
}

# Maps quick dietary exclusion preset chips to ingredient slugs.
EXCLUSION_SLUG_MAP: dict[str, list[str]] = {
    "no_fish": ["canned-tuna-water", "salmon-fillet"],
    "no_dairy": ["milk-whole", "yogurt-greek-plain", "cottage-cheese-sky", "whey-isolate"],
    "no_beef_pork": ["ground-beef-90", "ribeye-sirloin"],
    "no_peanuts": ["peanuts-natural"],
    "no_legumes": ["pinto-beans-dry"],
}

MEAL_DISTRIBUTIONS: dict[int, dict[str, float]] = {
    3: {"breakfast": 0.30, "lunch": 0.38, "dinner": 0.32, "snack": 0.0},
    4: {"breakfast": 0.25, "lunch": 0.30, "dinner": 0.28, "snack": 0.17},
    5: {"breakfast": 0.24, "lunch": 0.28, "dinner": 0.26, "snack": 0.22},
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _parse_iso(ts: str | None) -> datetime:
    if not ts:
        return datetime.fromtimestamp(0, tz=timezone.utc)
    normalized = ts.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(normalized)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.fromtimestamp(0, tz=timezone.utc)


def _map_exclusions_to_ids(conn: sqlite3.Connection, tags: list[str]) -> list[int]:
    slugs: set[str] = set()
    for tag in tags:
        slugs.update(EXCLUSION_SLUG_MAP.get(tag, []))
    if not slugs:
        return []
    return [i["id"] for i in nutrition_repo.list_ingredients(conn) if i["slug"] in slugs]


def derive_personalization(conn: sqlite3.Connection, raw_answers: dict[str, Any]) -> dict[str, Any]:
    """Deterministically derive personalized macros and routine plan from onboarding answers."""
    age = int(raw_answers.get("age") or 23)
    sex = raw_answers.get("sex") or "male"
    height_cm = float(raw_answers.get("height_cm") or 178)
    weight_kg = float(raw_answers.get("weight_kg") or 89)
    goal = raw_answers.get("goal") or "recomposition"
    activity = raw_answers.get("activity_level") or "moderate"
    protein_per_kg = float(raw_answers.get("protein_g_per_kg") or 1.8)
    meals_per_day = int(raw_answers.get("meals_per_day") or 4)
    tier = raw_answers.get("default_tier") or "cheap"
    optimize_for = raw_answers.get("default_optimize_for") or "balanced"
    exclusions = list(raw_answers.get("dietary_exclusions") or [])

    # Mifflin-St Jeor BMR
    bmr_base = 10.0 * weight_kg + 6.25 * height_cm - 5.0 * age
    bmr = round(bmr_base + 5.0 if sex == "male" else bmr_base - 161.0)
    factor = ACTIVITY_FACTORS.get(activity, 1.55)
    tdee = round(bmr * factor)
    delta = max(-500, GOAL_DELTAS.get(goal, -250))
    target_kcal = max(1500, tdee + delta)

    protein_g = round(weight_kg * protein_per_kg)
    protein_plateau_g = round(weight_kg * 1.5)
    fat_g = max(round(weight_kg * 0.6), round((target_kcal * 0.28) / 9.0))
    carbs_g = max(50, round((target_kcal - protein_g * 4 - fat_g * 9) / 4.0))
    fiber_min = max(25, round((target_kcal / 1000.0) * 14.0))
    fiber_max = max(35, fiber_min + 10)
    water_min = round(weight_kg * 0.030, 1)
    water_max = round(weight_kg * 0.038, 1)
    meal_dist = MEAL_DISTRIBUTIONS.get(meals_per_day, MEAL_DISTRIBUTIONS[4])
    excluded_ids = _map_exclusions_to_ids(conn, exclusions)

    # Routine derivation
    wake_time = raw_answers.get("wake_time") or "05:00"
    bedtime = raw_answers.get("bedtime") or "21:00"
    sleep_hours = compute_sleep_hours(wake_time, bedtime)
    office_days = [int(d) for d in (raw_answers.get("office_weekdays") or []) if 0 <= int(d) <= 4]
    commute_one_way = int(raw_answers.get("commute_one_way_min") or 0)
    training_days = int(raw_answers.get("training_days_per_week") or 4)
    pref_window = raw_answers.get("preferred_training_window") or "morning"
    equipment = raw_answers.get("equipment_access") or "full_gym"

    weekly_days = [
        ("Day3" if idx >= 5 else ("Day2" if idx in office_days else "Day1"))
        for idx in range(7)
    ]

    routine_notes: list[str] = []
    if sleep_hours < 7.0:
        routine_notes.append(f"Sleep window ({sleep_hours} h) is below the 7 h adult guideline (PMID:26039963).")
    else:
        routine_notes.append(f"Sleep window ({sleep_hours} h) meets adult recovery target (PMID:26039963).")
    if pref_window == "morning":
        routine_notes.append("Morning training (<14:00) aligns with longer sleep duration in young adults (PMID:36116773).")
    if commute_one_way >= 90:
        routine_notes.append(f"Office days include {commute_one_way * 2} min total commute — assigned to Day 2 recovery.")
    if equipment != "full_gym":
        routine_notes.append(f"Equipment set to '{equipment}' — substitute machine rows/presses with supported dumbbell/bodyweight options.")

    has_chest = bool(raw_answers.get("has_chest_symptoms"))
    has_neck = bool(raw_answers.get("has_neck_pain"))
    cardio_cleared = bool(raw_answers.get("cardio_cleared")) and not has_chest
    cervical_cleared = bool(raw_answers.get("cervical_cleared")) and not has_neck

    safety_warnings: list[str] = []
    if has_chest or not cardio_cleared:
        safety_warnings.append("Mobility-only safety gate active until exertional symptoms are clinically cleared (AHA).")
    if has_neck or not cervical_cleared:
        safety_warnings.append("Cervical precautions active: neutral-neck/supported variations prioritized (PMID:41843416).")

    return {
        "macros": {
            "bmr_kcal": bmr,
            "tdee_kcal": tdee,
            "activity_factor": factor,
            "goal": goal,
            "goal_delta_kcal": delta,
            "target_kcal": target_kcal,
            "protein_g": protein_g,
            "protein_g_per_kg": protein_per_kg,
            "protein_plateau_g": protein_plateau_g,
            "carbs_g": carbs_g,
            "fat_g": fat_g,
            "fiber_range_g": [fiber_min, fiber_max],
            "water_range_l": [water_min, water_max],
            "meals_per_day": meals_per_day,
            "meal_distribution": meal_dist,
            "default_tier": tier,
            "default_optimize_for": optimize_for,
            "dietary_exclusions": exclusions,
            "excluded_ingredient_ids": excluded_ids,
        },
        "routine": {
            "wake_time": wake_time,
            "bedtime": bedtime,
            "sleep_hours": sleep_hours,
            "office_weekdays": office_days,
            "commute_one_way_min": commute_one_way,
            "commute_round_trip_min": commute_one_way * 2,
            "training_days_per_week": training_days,
            "preferred_training_window": pref_window,
            "equipment_access": equipment,
            "weekly_days": weekly_days,
            "notes": routine_notes,
        },
        "safety": {
            "cardio_cleared": cardio_cleared,
            "cervical_cleared": cervical_cleared,
            "warnings": safety_warnings,
        },
        "evidence": ["PMID:34623696", "PMID:36057893", "PMID:26039963", "PMID:36116773", "PMID:41843416"],
    }


def get_status(conn: sqlite3.Connection) -> dict[str, Any]:
    return {
        "onboarding": onboarding_repo.get_onboarding_state(conn),
        "nutrition_preferences": onboarding_repo.get_nutrition_preferences(conn),
        "routine_preferences": onboarding_repo.get_routine_preferences(conn),
    }


def save_draft(conn: sqlite3.Connection, payload: OnboardingDraftUpdate) -> dict[str, Any]:
    current = onboarding_repo.get_onboarding_state(conn)
    merged = {**(current.get("answers") or {}), **(payload.answers or {})}
    status = "completed" if current.get("status") == "completed" else "in_progress"
    updated = onboarding_repo.save_onboarding_state(
        conn,
        status=status,
        current_step=payload.current_step,
        answers=merged,
        updated_at=payload.client_updated_at or _now_iso(),
    )
    return {"onboarding": updated, "saved": True}


def sync_draft(conn: sqlite3.Connection, payload: OnboardingSyncRequest) -> dict[str, Any]:
    """Reconcile offline client draft vs server state using UTC timestamp."""
    server = onboarding_repo.get_onboarding_state(conn)
    client_dt = _parse_iso(payload.client_updated_at)
    server_dt = _parse_iso(server.get("updated_at"))

    if server.get("status") == "completed" and payload.status != "completed":
        return {"resolution": "server_newer", "onboarding": server}

    if client_dt > server_dt or (server.get("status") == "not_started" and payload.answers):
        merged = {**(server.get("answers") or {}), **(payload.answers or {})}
        new_status = payload.status if payload.status in ("in_progress", "completed") else "in_progress"
        saved = onboarding_repo.save_onboarding_state(
            conn,
            status=new_status,
            current_step=payload.current_step,
            answers=merged,
            updated_at=payload.client_updated_at,
        )
        return {"resolution": "client_applied", "onboarding": saved}

    if server_dt > client_dt:
        return {"resolution": "server_newer", "onboarding": server}

    return {"resolution": "in_sync", "onboarding": server}


def complete_onboarding(conn: sqlite3.Connection, payload: OnboardingCompleteAnswers) -> dict[str, Any]:
    answers = payload.model_dump()
    derived = derive_personalization(conn, answers)
    macros = derived["macros"]
    routine = derived["routine"]
    safety = derived["safety"]

    profile_repo.update_profile(
        conn,
        {
            "name": payload.name,
            "age": payload.age,
            "sex": payload.sex,
            "height_cm": payload.height_cm,
            "weight_kg": payload.weight_kg,
            "location": payload.location,
            "timezone": payload.timezone,
            "baseline_kcal": macros["target_kcal"],
            "protein_g_per_kg": payload.protein_g_per_kg,
            "fiber_min_g": macros["fiber_range_g"][0],
            "fiber_max_g": macros["fiber_range_g"][1],
            "water_min_l": macros["water_range_l"][0],
            "water_max_l": macros["water_range_l"][1],
        },
    )

    profile_repo.update_clearance(
        conn,
        cardio_cleared=safety["cardio_cleared"],
        cervical_cleared=safety["cervical_cleared"],
        last_clinical_review=None,
        notes=payload.clinical_notes or (
            "Symptoms reported during onboarding; clinical evaluation required before intensity."
            if (payload.has_chest_symptoms or payload.has_neck_pain)
            else "Updated via onboarding safety screening."
        ),
    )

    nut_prefs = onboarding_repo.save_nutrition_preferences(
        conn,
        {
            "goal": macros["goal"],
            "activity_level": payload.activity_level,
            "meals_per_day": macros["meals_per_day"],
            "meal_distribution": macros["meal_distribution"],
            "default_tier": macros["default_tier"],
            "default_optimize_for": macros["default_optimize_for"],
            "dietary_exclusions": macros["dietary_exclusions"],
            "excluded_ingredient_ids": macros["excluded_ingredient_ids"],
        },
    )

    rout_prefs = onboarding_repo.save_routine_preferences(
        conn,
        {
            "wake_time": routine["wake_time"],
            "bedtime": routine["bedtime"],
            "office_weekdays": routine["office_weekdays"],
            "commute_one_way_min": routine["commute_one_way_min"],
            "training_days_per_week": routine["training_days_per_week"],
            "preferred_training_window": routine["preferred_training_window"],
            "equipment_access": routine["equipment_access"],
        },
    )

    # Persist personalized default weekly plan for current Monday
    schedule_repo.save_week_plan(conn, current_monday().isoformat(), routine["weekly_days"])

    # Update wake/sleep windows on Day1 & Day3 (and Day2 wake time) without wiping block labels.
    conn.execute(
        "UPDATE day_templates SET wake_time = ?, sleep_time = ? WHERE code IN ('Day1', 'Day3')",
        (routine["wake_time"], routine["bedtime"]),
    )
    conn.execute(
        "UPDATE day_templates SET wake_time = ? WHERE code = 'Day2'",
        (routine["wake_time"],),
    )
    conn.commit()

    ts = _now_iso()
    state = onboarding_repo.save_onboarding_state(
        conn,
        status="completed",
        current_step=4,
        answers=answers,
        derived_summary=derived,
        updated_at=ts,
        completed_at=ts,
    )
    return {
        "onboarding": state,
        "derived": derived,
        "nutrition_preferences": nut_prefs,
        "routine_preferences": rout_prefs,
    }


def reset_onboarding(conn: sqlite3.Connection) -> dict[str, Any]:
    """Re-open wizard at step 1 while preserving all logs and historical records."""
    current = onboarding_repo.get_onboarding_state(conn)
    state = onboarding_repo.save_onboarding_state(
        conn,
        status="in_progress",
        current_step=1,
        answers=current.get("answers") or {},
        updated_at=_now_iso(),
    )
    return {"onboarding": state, "reset": True}
