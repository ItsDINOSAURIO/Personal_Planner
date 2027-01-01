"""Shared temp SQLite DB fixture helper."""

from __future__ import annotations

import shutil
import sqlite3
import tempfile
from pathlib import Path

from backend.core.config import get_settings
from backend.db.connection import get_connection
from backend.db.migrations import run_migrations
from backend.db.seed import seed_db


def make_temp_db() -> tuple[Path, sqlite3.Connection]:
    tmp_dir = Path(tempfile.mkdtemp(prefix="planner_test_"))
    db_path = tmp_dir / "test_planner.db"
    conn = get_connection(db_path)
    run_migrations(conn)
    seed_db(conn)
    return tmp_dir, conn


def cleanup_temp_db(tmp_dir: Path, conn: sqlite3.Connection) -> None:
    conn.close()
    shutil.rmtree(tmp_dir, ignore_errors=True)
    get_settings.cache_clear()
