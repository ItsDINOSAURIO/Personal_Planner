"""Ingredients, meal templates, meal logs, and saved optimized snapshots repository."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Any

from backend.repositories.base import now_iso, row_dict, rows_dicts


def list_ingredients(
    conn: sqlite3.Connection,
    *,
    tier: str | None = None,
    category: str | None = None,
) -> list[dict[str, Any]]:
    query = "SELECT * FROM ingredients WHERE active = 1"
    params: list[Any] = []
    if tier in ("cheap", "medium", "expensive"):
        query += " AND price_tier = ?"
        params.append(tier)
    if category:
        query += " AND category = ?"
        params.append(category)
    query += (
        " ORDER BY category ASC, "
        "CASE price_tier WHEN 'cheap' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, name ASC"
    )
    rows = conn.execute(query, params).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["allowed_slots"] = json.loads(d.pop("allowed_slots_json", '["breakfast","lunch","dinner","snack"]'))
        out.append(d)
    return out


def get_ingredient(conn: sqlite3.Connection, ingredient_id: int) -> dict[str, Any] | None:
    d = row_dict(conn.execute("SELECT * FROM ingredients WHERE id = ?", (ingredient_id,)).fetchone())
    if d:
        d["allowed_slots"] = json.loads(d.pop("allowed_slots_json", '["breakfast","lunch","dinner","snack"]'))
    return d


def create_ingredient(conn: sqlite3.Connection, data: dict[str, Any]) -> tuple[int, str]:
    slug = data["name"].lower().strip().replace(" ", "-")[:48] + "-" + datetime.now().strftime("%H%M%S")
    cur = conn.execute(
        """
        INSERT INTO ingredients
        (slug, name, name_es, category, price_tier, unit,
         kcal_per_100g, protein_per_100g, carbs_per_100g, fat_per_100g,
         fiber_per_100g, typical_serving_g, notes, active,
         measurement_basis, yield_factor, min_serving_g, max_serving_g, step_g, allowed_slots_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?)
        """,
        (
            slug, data["name"], data["name_es"], data["category"], data["price_tier"], data["unit"],
            data["kcal_per_100g"], data["protein_per_100g"], data["carbs_per_100g"], data["fat_per_100g"],
            data.get("fiber_per_100g", 0), data.get("typical_serving_g", 100), data.get("notes", ""),
            data.get("measurement_basis", "ready"), data.get("yield_factor", 1.0),
            data.get("min_serving_g", 20), data.get("max_serving_g", 300),
            data.get("step_g", 5), json.dumps(data.get("allowed_slots", ["breakfast", "lunch", "dinner", "snack"])),
        ),
    )
    conn.commit()
    return int(cur.lastrowid), slug


def list_meal_templates(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM meal_templates ORDER BY "
        "CASE slot WHEN 'breakfast' THEN 1 WHEN 'lunch' THEN 2 WHEN 'dinner' THEN 3 ELSE 4 END, id ASC"
    ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["components"] = json.loads(d.pop("components_json"))
        out.append(d)
    return out


def save_meal_plan_snapshot(
    conn: sqlite3.Connection,
    *,
    plan_date: str,
    tier: str,
    optimize_for: str,
    targets: dict[str, Any],
    meals: list[dict[str, Any]],
    daily_summary: dict[str, Any],
    grocery_list: list[dict[str, Any]],
    solver_meta: dict[str, Any],
) -> int:
    cur = conn.execute(
        """
        INSERT INTO meal_plan_snapshots
        (plan_date, tier, optimize_for, targets_json, meals_json,
         daily_summary_json, grocery_list_json, solver_meta_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            plan_date, tier, optimize_for,
            json.dumps(targets), json.dumps(meals),
            json.dumps(daily_summary), json.dumps(grocery_list),
            json.dumps(solver_meta), now_iso(),
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def get_latest_meal_plan_snapshot(conn: sqlite3.Connection) -> dict[str, Any] | None:
    d = row_dict(
        conn.execute("SELECT * FROM meal_plan_snapshots ORDER BY id DESC LIMIT 1").fetchone()
    )
    if not d:
        return None
    d["targets"] = json.loads(d.pop("targets_json"))
    d["meals"] = json.loads(d.pop("meals_json"))
    d["daily_summary"] = json.loads(d.pop("daily_summary_json"))
    d["grocery_list"] = json.loads(d.pop("grocery_list_json"))
    d["solver_meta"] = json.loads(d.pop("solver_meta_json"))
    return d


def create_meal_log(
    conn: sqlite3.Connection,
    *,
    log_date: str,
    slot: str,
    meal_name: str,
    items: list[dict[str, Any]],
    totals: dict[str, float],
    notes: str,
) -> int:
    cur = conn.execute(
        """
        INSERT INTO meal_logs
        (log_date, slot, meal_name, items_json, total_kcal, total_protein_g,
         total_carbs_g, total_fat_g, total_fiber_g, total_cost_mxn, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            log_date, slot, meal_name, json.dumps(items),
            totals["kcal"], totals["protein_g"], totals["carbs_g"],
            totals["fat_g"], totals["fiber_g"], totals["cost_mxn"],
            notes, now_iso(),
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_meal_logs(conn: sqlite3.Connection, log_date: str | None = None, limit: int = 40) -> list[dict[str, Any]]:
    if log_date:
        rows = conn.execute(
            "SELECT * FROM meal_logs WHERE log_date = ? ORDER BY id ASC", (log_date,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM meal_logs ORDER BY log_date DESC, id DESC LIMIT ?", (limit,)
        ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["items"] = json.loads(d.pop("items_json"))
        out.append(d)
    return out


def delete_meal_log(conn: sqlite3.Connection, log_id: int) -> bool:
    cur = conn.execute("DELETE FROM meal_logs WHERE id = ?", (log_id,))
    conn.commit()
    return cur.rowcount > 0
