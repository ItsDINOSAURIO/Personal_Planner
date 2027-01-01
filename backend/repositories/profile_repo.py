"""Profile and clearance repository."""

from __future__ import annotations

import sqlite3
from typing import Any

from backend.repositories.base import now_iso, row_dict


def get_profile(conn: sqlite3.Connection) -> dict[str, Any]:
    return row_dict(conn.execute("SELECT * FROM user_profile WHERE id = 1").fetchone()) or {}


def update_profile(conn: sqlite3.Connection, updates: dict[str, Any]) -> dict[str, Any]:
    if updates:
        payload = dict(updates)
        if "creatine_enabled" in payload:
            payload["creatine_enabled"] = int(payload["creatine_enabled"])
        payload["updated_at"] = now_iso()
        cols = ", ".join(f"{k} = ?" for k in payload)
        conn.execute(f"UPDATE user_profile SET {cols} WHERE id = 1", list(payload.values()))
        conn.commit()
    return get_profile(conn)


def get_clearance(conn: sqlite3.Connection) -> dict[str, Any]:
    return row_dict(conn.execute("SELECT * FROM clearance_status WHERE id = 1").fetchone()) or {
        "cardio_cleared": 0,
        "cervical_cleared": 0,
        "last_clinical_review": None,
        "notes": "",
    }


def update_clearance(
    conn: sqlite3.Connection,
    *,
    cardio_cleared: bool,
    cervical_cleared: bool,
    last_clinical_review: str | None,
    notes: str,
) -> dict[str, Any]:
    conn.execute(
        """
        UPDATE clearance_status
        SET cardio_cleared = ?, cervical_cleared = ?, last_clinical_review = ?,
            notes = ?, updated_at = ?
        WHERE id = 1
        """,
        (int(cardio_cleared), int(cervical_cleared), last_clinical_review, notes, now_iso()),
    )
    conn.commit()
    return get_clearance(conn)
