"""Audited research library router."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends

from backend.db.connection import get_db
from backend.services import research_service

router = APIRouter(tags=["Research"])


@router.get("/research")
def list_research(
    topic: str | None = None,
    status: str | None = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return research_service.get_research_library(conn, topic=topic, status=status)
