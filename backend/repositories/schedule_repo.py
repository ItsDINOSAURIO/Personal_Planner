"""Schedule templates and weekly plan repository."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from backend.repositories.base import row_dict


def list_day_templates(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM day_templates ORDER BY code ASC").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["blocks"] = json.loads(d.pop("blocks_json"))
        out.append(d)
    return out


def get_day_template(conn: sqlite3.Connection, code: str) -> dict[str, Any] | None:
    d = row_dict(conn.execute("SELECT * FROM day_templates WHERE code = ?", (code,)).fetchone())
    if d:
        d["blocks"] = json.loads(d.pop("blocks_json"))
    return d


def get_week_plan_rows(conn: sqlite3.Connection, week_start: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT day_index, day_type FROM weekly_plan WHERE week_start = ? ORDER BY day_index ASC",
        (week_start,),
    ).fetchall()
    return [dict(r) for r in rows]


def get_day_type_for_date(conn: sqlite3.Connection, week_start: str, day_index: int) -> str | None:
    row = conn.execute(
        "SELECT day_type FROM weekly_plan WHERE week_start = ? AND day_index = ?",
        (week_start, day_index),
    ).fetchone()
    return row["day_type"] if row else None


def save_week_plan(conn: sqlite3.Connection, week_start: str, days: list[str]) -> None:
    for idx, day_type in enumerate(days):
        conn.execute(
            """
            INSERT INTO weekly_plan (week_start, day_index, day_type)
            VALUES (?, ?, ?)
            ON CONFLICT(week_start, day_index) DO UPDATE SET day_type = excluded.day_type
            """,
            (week_start, idx, day_type),
        )
    conn.commit()
