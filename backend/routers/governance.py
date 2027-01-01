"""[MEDIUM] Personal data governance, export, backup, restore, and retention router."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse, Response

from backend.db.connection import get_db
from backend.repositories import governance_repo, tracking_repo
from backend.schemas.governance import BackupCreateRequest, RetentionPolicyUpdate
from backend.services import governance_service

router = APIRouter(prefix="/governance", tags=["Data Governance & Backups"])


@router.get("/export")
def export_data(
    format: str = Query(default="json", pattern="^(json|csv)$"),
    scope: str = Query(default="all", pattern="^(all|weights|checkins|training|meals|prices)$"),
    conn: sqlite3.Connection = Depends(get_db),
) -> Response:
    if format == "csv":
        payload, filename = governance_service.export_data_csv_zip(conn, scope=scope)
        return Response(
            content=payload,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    bundle = governance_service.export_data_json(conn, scope=scope)
    return JSONResponse(
        content=bundle,
        headers={"Content-Disposition": f'attachment; filename="personal-planner-export-{scope}.json"'},
    )


@router.get("/backups")
def list_backups(conn: sqlite3.Connection = Depends(get_db)) -> list[dict[str, Any]]:
    return governance_service.list_backups_verified(conn)


@router.post("/backups")
def create_backup(
    payload: BackupCreateRequest | None = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    notes = payload.notes if payload else ""
    return governance_service.create_backup(conn, notes=notes)


@router.post("/backups/{backup_id}/restore")
def restore_backup(backup_id: int, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return governance_service.restore_backup(conn, backup_id)


@router.get("/retention")
def get_retention(conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return {
        "policy": governance_repo.get_policy(conn),
        "weekly_aggregates_count": len(tracking_repo.list_weekly_aggregates(conn, limit=500)),
    }


@router.put("/retention")
def update_retention(
    payload: RetentionPolicyUpdate, conn: sqlite3.Connection = Depends(get_db)
) -> dict[str, Any]:
    policy = governance_repo.update_policy(
        conn,
        raw_checkin_retention_days=payload.raw_checkin_retention_days,
        raw_price_retention_days=payload.raw_price_retention_days,
        auto_backup_keep_count=payload.auto_backup_keep_count,
    )
    return {"policy": policy}


@router.post("/retention/purge")
def purge_expired(
    dry_run: bool = Query(default=True),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return governance_service.run_retention_purge(conn, dry_run=dry_run)
