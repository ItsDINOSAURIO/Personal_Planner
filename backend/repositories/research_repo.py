"""Audited research records repository."""

from __future__ import annotations

import sqlite3
from typing import Any

from backend.repositories.base import rows_dicts


def list_records(
    conn: sqlite3.Connection, *, topic: str | None = None, status: str | None = None
) -> list[dict[str, Any]]:
    query = "SELECT * FROM research_records WHERE 1=1"
    params: list[Any] = []
    if topic:
        query += " AND topic = ?"
        params.append(topic)
    if status:
        query += " AND audit_status = ?"
        params.append(status)
    query += " ORDER BY topic ASC, record_num ASC"
    return rows_dicts(conn.execute(query, params).fetchall())


def summarize_by_topic_status(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return rows_dicts(
        conn.execute(
            "SELECT topic, audit_status, COUNT(*) AS cnt FROM research_records GROUP BY topic, audit_status"
        ).fetchall()
    )


def summarize_by_status(conn: sqlite3.Connection) -> dict[str, int]:
    rows = conn.execute(
        "SELECT audit_status, COUNT(*) AS cnt FROM research_records GROUP BY audit_status"
    ).fetchall()
    return {r["audit_status"]: r["cnt"] for r in rows}
