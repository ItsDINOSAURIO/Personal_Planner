"""Training sessions, movement library, and logs repository."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from backend.repositories.base import now_iso, row_dict, rows_dicts


def list_sessions(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM training_sessions ORDER BY sort_order ASC").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["items"] = json.loads(d.pop("items_json"))
        out.append(d)
    return out


def session_exists(conn: sqlite3.Connection, code: str) -> bool:
    return (
        conn.execute("SELECT 1 FROM training_sessions WHERE code = ?", (code,)).fetchone()
        is not None
    )


def list_exercises(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM exercises ORDER BY id ASC").fetchall()
    out = []
    for r in rows:
        e = dict(r)
        e["session_codes"] = json.loads(e.pop("session_codes_json"))
        out.append(e)
    return out


def get_last_completed_rotation_log(conn: sqlite3.Connection) -> dict[str, Any] | None:
    return row_dict(
        conn.execute(
            "SELECT * FROM training_logs WHERE status = 'completed' "
            "AND session_code IN ('A','B','C','D') ORDER BY log_date DESC, id DESC LIMIT 1"
        ).fetchone()
    )


def list_training_logs(conn: sqlite3.Connection, limit: int = 12) -> list[dict[str, Any]]:
    return rows_dicts(
        conn.execute(
            "SELECT * FROM training_logs ORDER BY log_date DESC, id DESC LIMIT ?", (limit,)
        ).fetchall()
    )


def create_training_log(
    conn: sqlite3.Connection,
    *,
    log_date: str,
    session_code: str,
    status: str,
    rpe: int | None,
    chest_symptom: bool,
    neck_symptom: bool,
    notes: str,
) -> int:
    cur = conn.execute(
        """
        INSERT INTO training_logs
        (log_date, session_code, status, rpe, chest_symptom, neck_symptom, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (log_date, session_code, status, rpe, int(chest_symptom), int(neck_symptom), notes, now_iso()),
    )
    conn.commit()
    return int(cur.lastrowid)
