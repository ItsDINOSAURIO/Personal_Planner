"""Adaptive feedback suggestions repository."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from backend.repositories.base import now_iso, row_dict, rows_dicts


def list_suggestions(conn: sqlite3.Connection, status: str | None = None) -> list[dict[str, Any]]:
    if status:
        rows = conn.execute(
            "SELECT * FROM adaptation_suggestions WHERE status = ? ORDER BY id DESC", (status,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM adaptation_suggestions ORDER BY id DESC").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["proposed_action"] = json.loads(d.pop("proposed_action_json"))
        out.append(d)
    return out


def suggestion_exists(conn: sqlite3.Connection, week_start: str, category: str, status: str = "pending") -> bool:
    return (
        conn.execute(
            "SELECT 1 FROM adaptation_suggestions WHERE week_start = ? AND category = ? AND status = ? LIMIT 1",
            (week_start, category, status),
        ).fetchone()
        is not None
    )


def insert_suggestion(
    conn: sqlite3.Connection,
    *,
    week_start: str,
    category: str,
    severity: str,
    title: str,
    rationale: str,
    proposed_action: dict[str, Any],
    evidence_pmid: str,
) -> dict[str, Any]:
    cur = conn.execute(
        """
        INSERT INTO adaptation_suggestions
        (week_start, category, severity, title, rationale, proposed_action_json, evidence_pmid, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)
        """,
        (week_start, category, severity, title, rationale, json.dumps(proposed_action), evidence_pmid, now_iso()),
    )
    conn.commit()
    d = row_dict(conn.execute("SELECT * FROM adaptation_suggestions WHERE id = ?", (cur.lastrowid,)).fetchone()) or {}
    if d:
        d["proposed_action"] = json.loads(d.pop("proposed_action_json"))
    return d


def resolve_suggestion(conn: sqlite3.Connection, suggestion_id: int, status: str) -> dict[str, Any] | None:
    cur = conn.execute(
        "UPDATE adaptation_suggestions SET status = ?, resolved_at = ? WHERE id = ?",
        (status, now_iso(), suggestion_id),
    )
    conn.commit()
    if cur.rowcount == 0:
        return None
    d = row_dict(conn.execute("SELECT * FROM adaptation_suggestions WHERE id = ?", (suggestion_id,)).fetchone())
    if d:
        d["proposed_action"] = json.loads(d.pop("proposed_action_json"))
    return d
