"""Governance repository: data policies and backup records."""

from __future__ import annotations

import sqlite3
from typing import Any

from backend.repositories.base import now_iso, row_dict, rows_dicts


def get_policy(conn: sqlite3.Connection) -> dict[str, Any]:
    return row_dict(conn.execute("SELECT * FROM data_policies WHERE id = 1").fetchone()) or {
        "raw_checkin_retention_days": 180,
        "raw_price_retention_days": 365,
        "auto_backup_keep_count": 10,
    }


def update_policy(
    conn: sqlite3.Connection,
    *,
    raw_checkin_retention_days: int,
    raw_price_retention_days: int,
    auto_backup_keep_count: int,
) -> dict[str, Any]:
    conn.execute(
        """
        INSERT INTO data_policies
        (id, raw_checkin_retention_days, raw_price_retention_days, auto_backup_keep_count, updated_at)
        VALUES (1, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            raw_checkin_retention_days = excluded.raw_checkin_retention_days,
            raw_price_retention_days = excluded.raw_price_retention_days,
            auto_backup_keep_count = excluded.auto_backup_keep_count,
            updated_at = excluded.updated_at
        """,
        (raw_checkin_retention_days, raw_price_retention_days, auto_backup_keep_count, now_iso()),
    )
    conn.commit()
    return get_policy(conn)


def insert_backup_record(
    conn: sqlite3.Connection, *, filename: str, size_bytes: int, sha256: str, notes: str
) -> dict[str, Any]:
    cur = conn.execute(
        "INSERT INTO backup_records (filename, size_bytes, sha256, notes, created_at) VALUES (?, ?, ?, ?, ?)",
        (filename, size_bytes, sha256, notes, now_iso()),
    )
    conn.commit()
    return row_dict(conn.execute("SELECT * FROM backup_records WHERE id = ?", (cur.lastrowid,)).fetchone()) or {}


def list_backups(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return rows_dicts(conn.execute("SELECT * FROM backup_records ORDER BY id DESC").fetchall())


def get_backup(conn: sqlite3.Connection, backup_id: int) -> dict[str, Any] | None:
    return row_dict(conn.execute("SELECT * FROM backup_records WHERE id = ?", (backup_id,)).fetchone())


def delete_backup_record(conn: sqlite3.Connection, backup_id: int) -> None:
    conn.execute("DELETE FROM backup_records WHERE id = ?", (backup_id,))
    conn.commit()
