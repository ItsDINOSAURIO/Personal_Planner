"""Repository for persistent onboarding state, nutrition preferences, and routine preferences."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from backend.repositories.base import now_iso, row_dict


def get_onboarding_state(conn: sqlite3.Connection) -> dict[str, Any]:
    d = row_dict(conn.execute("SELECT * FROM onboarding_state WHERE id = 1").fetchone())
    if not d:
        return {
            "client_key": "local-primary",
            "status": "not_started",
            "current_step": 1,
            "answers": {},
            "derived_summary": {},
            "version": 1,
            "updated_at": now_iso(),
            "completed_at": None,
        }
    d["answers"] = json.loads(d.pop("answers_json") or "{}")
    d["derived_summary"] = json.loads(d.pop("derived_summary_json") or "{}")
    return d


def save_onboarding_state(
    conn: sqlite3.Connection,
    *,
    status: str,
    current_step: int,
    answers: dict[str, Any],
    derived_summary: dict[str, Any] | None = None,
    updated_at: str | None = None,
    completed_at: str | None = None,
) -> dict[str, Any]:
    ts = updated_at or now_iso()
    current = get_onboarding_state(conn)
    summary_payload = derived_summary if derived_summary is not None else current.get("derived_summary", {})
    next_version = int(current.get("version", 1)) + 1
    conn.execute(
        """
        INSERT INTO onboarding_state
        (id, client_key, status, current_step, answers_json, derived_summary_json, version, updated_at, completed_at)
        VALUES (1, 'local-primary', ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            status = excluded.status,
            current_step = excluded.current_step,
            answers_json = excluded.answers_json,
            derived_summary_json = excluded.derived_summary_json,
            version = excluded.version,
            updated_at = excluded.updated_at,
            completed_at = COALESCE(excluded.completed_at, onboarding_state.completed_at)
        """,
        (
            status,
            current_step,
            json.dumps(answers, ensure_ascii=False),
            json.dumps(summary_payload, ensure_ascii=False),
            next_version,
            ts,
            completed_at,
        ),
    )
    conn.commit()
    return get_onboarding_state(conn)


def get_nutrition_preferences(conn: sqlite3.Connection) -> dict[str, Any]:
    d = row_dict(conn.execute("SELECT * FROM nutrition_preferences WHERE id = 1").fetchone())
    if not d:
        return {
            "goal": "recomposition",
            "activity_level": "moderate",
            "meals_per_day": 4,
            "meal_distribution": {"breakfast": 0.25, "lunch": 0.30, "dinner": 0.28, "snack": 0.17},
            "default_tier": "cheap",
            "default_optimize_for": "balanced",
            "dietary_exclusions": [],
            "excluded_ingredient_ids": [],
        }
    d["meal_distribution"] = json.loads(d.pop("meal_distribution_json") or "{}")
    d["dietary_exclusions"] = json.loads(d.pop("dietary_exclusions_json") or "[]")
    d["excluded_ingredient_ids"] = json.loads(d.pop("excluded_ingredient_ids_json") or "[]")
    return d


def save_nutrition_preferences(conn: sqlite3.Connection, prefs: dict[str, Any]) -> dict[str, Any]:
    conn.execute(
        """
        INSERT INTO nutrition_preferences
        (id, goal, activity_level, meals_per_day, meal_distribution_json,
         default_tier, default_optimize_for, dietary_exclusions_json, excluded_ingredient_ids_json, updated_at)
        VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            goal = excluded.goal,
            activity_level = excluded.activity_level,
            meals_per_day = excluded.meals_per_day,
            meal_distribution_json = excluded.meal_distribution_json,
            default_tier = excluded.default_tier,
            default_optimize_for = excluded.default_optimize_for,
            dietary_exclusions_json = excluded.dietary_exclusions_json,
            excluded_ingredient_ids_json = excluded.excluded_ingredient_ids_json,
            updated_at = excluded.updated_at
        """,
        (
            prefs["goal"],
            prefs["activity_level"],
            prefs["meals_per_day"],
            json.dumps(prefs["meal_distribution"]),
            prefs["default_tier"],
            prefs["default_optimize_for"],
            json.dumps(prefs["dietary_exclusions"]),
            json.dumps(prefs["excluded_ingredient_ids"]),
            now_iso(),
        ),
    )
    conn.commit()
    return get_nutrition_preferences(conn)


def get_routine_preferences(conn: sqlite3.Connection) -> dict[str, Any]:
    d = row_dict(conn.execute("SELECT * FROM routine_preferences WHERE id = 1").fetchone())
    if not d:
        return {
            "wake_time": "05:00",
            "bedtime": "21:00",
            "office_weekdays": [1, 3],
            "commute_one_way_min": 120,
            "training_days_per_week": 4,
            "preferred_training_window": "morning",
            "equipment_access": "full_gym",
        }
    d["office_weekdays"] = json.loads(d.pop("office_weekdays_json") or "[]")
    return d


def save_routine_preferences(conn: sqlite3.Connection, prefs: dict[str, Any]) -> dict[str, Any]:
    conn.execute(
        """
        INSERT INTO routine_preferences
        (id, wake_time, bedtime, office_weekdays_json, commute_one_way_min,
         training_days_per_week, preferred_training_window, equipment_access, updated_at)
        VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            wake_time = excluded.wake_time,
            bedtime = excluded.bedtime,
            office_weekdays_json = excluded.office_weekdays_json,
            commute_one_way_min = excluded.commute_one_way_min,
            training_days_per_week = excluded.training_days_per_week,
            preferred_training_window = excluded.preferred_training_window,
            equipment_access = excluded.equipment_access,
            updated_at = excluded.updated_at
        """,
        (
            prefs["wake_time"],
            prefs["bedtime"],
            json.dumps(sorted(set(prefs["office_weekdays"]))),
            prefs["commute_one_way_min"],
            prefs["training_days_per_week"],
            prefs["preferred_training_window"],
            prefs["equipment_access"],
            now_iso(),
        ),
    )
    conn.commit()
    return get_routine_preferences(conn)
