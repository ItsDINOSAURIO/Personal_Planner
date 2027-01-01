"""SQLite WAL connection helper and FastAPI dependency."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterator

from backend.core.config import get_settings


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    target = db_path or get_settings().db_path
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def get_db() -> Iterator[sqlite3.Connection]:
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()
