"""Audited research library service."""

from __future__ import annotations

import sqlite3
from typing import Any

from backend.repositories import research_repo


def get_research_library(
    conn: sqlite3.Connection, *, topic: str | None = None, status: str | None = None
) -> dict[str, Any]:
    records = research_repo.list_records(conn, topic=topic, status=status)
    return {
        "total": len(records),
        "records": records,
        "summary": research_repo.summarize_by_topic_status(conn),
    }
