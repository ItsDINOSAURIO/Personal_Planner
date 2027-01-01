"""[MEDIUM] Personal data governance: JSON/CSV export, SQLite backups w/ SHA-256, retention purge."""

from __future__ import annotations

import csv
import hashlib
import io
import sqlite3
import zipfile
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from backend.core.config import get_settings
from backend.core.exceptions import NotFoundError, ValidationRuleError
from backend.repositories import governance_repo, market_repo, tracking_repo

EXPORT_TABLES = {
    "weights": ["weight_logs"],
    "checkins": ["daily_checkins", "weekly_health_aggregates"],
    "training": ["training_logs"],
    "meals": ["meal_logs", "meal_plan_snapshots"],
    "prices": ["ingredients", "market_prices", "price_ingestion_runs"],
    "all": [
        "user_profile", "clearance_status", "weight_logs", "daily_checkins",
        "weekly_health_aggregates", "weekly_plan", "training_logs",
        "meal_logs", "meal_plan_snapshots", "ingredients", "market_prices",
        "price_ingestion_runs", "adaptation_suggestions", "data_policies",
    ],
}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def export_data_json(conn: sqlite3.Connection, scope: str = "all") -> dict[str, Any]:
    tables = EXPORT_TABLES.get(scope)
    if not tables:
        raise ValidationRuleError(f"Invalid export scope: {scope}")
    data: dict[str, list[dict[str, Any]]] = {}
    for tbl in tables:
        rows = conn.execute(f"SELECT * FROM {tbl}").fetchall()
        data[tbl] = [dict(r) for r in rows]
    return {
        "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": scope,
        "row_counts": {k: len(v) for k, v in data.items()},
        "data": data,
    }


def export_data_csv_zip(conn: sqlite3.Connection, scope: str = "all") -> tuple[bytes, str]:
    bundle = export_data_json(conn, scope=scope)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for tbl, rows in bundle["data"].items():
            sio = io.StringIO()
            if rows:
                writer = csv.DictWriter(sio, fieldnames=list(rows[0].keys()))
                writer.writeheader()
                writer.writerows(rows)
            else:
                sio.write("# empty\n")
            zf.writestr(f"{tbl}.csv", sio.getvalue())
    filename = f"personal-planner-export-{scope}-{date.today().isoformat()}.zip"
    return buf.getvalue(), filename


def create_backup(conn: sqlite3.Connection, notes: str = "") -> dict[str, Any]:
    settings = get_settings()
    settings.backup_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")[:22]
    filename = f"planner-{ts}.db"
    dest = settings.backup_dir / filename

    dst_conn = sqlite3.connect(str(dest))
    try:
        conn.backup(dst_conn)
    finally:
        dst_conn.close()

    size_bytes = dest.stat().st_size
    digest = _sha256_file(dest)
    rec = governance_repo.insert_backup_record(
        conn, filename=filename, size_bytes=size_bytes, sha256=digest, notes=notes
    )

    # Rotate older backups beyond keep count
    policy = governance_repo.get_policy(conn)
    keep = max(1, int(policy.get("auto_backup_keep_count", settings.backup_keep_count)))
    all_bkps = governance_repo.list_backups(conn)
    for old in all_bkps[keep:]:
        old_path = settings.backup_dir / old["filename"]
        if old_path.exists():
            old_path.unlink()
        governance_repo.delete_backup_record(conn, old["id"])

    return rec


def list_backups_verified(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    settings = get_settings()
    items = governance_repo.list_backups(conn)
    for b in items:
        p = settings.backup_dir / b["filename"]
        b["exists"] = p.exists()
        b["checksum_valid"] = p.exists() and (_sha256_file(p) == b["sha256"])
    return items


def restore_backup(conn: sqlite3.Connection, backup_id: int) -> dict[str, Any]:
    settings = get_settings()
    rec = governance_repo.get_backup(conn, backup_id)
    if not rec:
        raise NotFoundError(f"Backup {backup_id} not found")
    src = settings.backup_dir / rec["filename"]
    if not src.exists():
        raise NotFoundError(f"Backup file missing on disk: {rec['filename']}")
    if _sha256_file(src) != rec["sha256"]:
        raise ValidationRuleError("Backup SHA-256 checksum mismatch; restore aborted.")

    # Always snapshot current DB before overwriting, and keep the backup ledger intact.
    safety_bkp = create_backup(conn, notes=f"Pre-restore safety snapshot before #{backup_id}")
    preserved_ledger = governance_repo.list_backups(conn)

    src_conn = sqlite3.connect(str(src))
    try:
        src_conn.backup(conn)
    finally:
        src_conn.close()

    # Reconcile backup_records so restoring an older snapshot never hides newer backups on disk.
    for row in preserved_ledger:
        conn.execute(
            """
            INSERT OR IGNORE INTO backup_records (filename, size_bytes, sha256, notes, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (row["filename"], row["size_bytes"], row["sha256"], row["notes"], row["created_at"]),
        )
    conn.commit()
    return {"restored_backup_id": backup_id, "safety_backup_id": safety_bkp["id"], "status": "restored"}


def run_retention_purge(conn: sqlite3.Connection, *, dry_run: bool = True) -> dict[str, Any]:
    policy = governance_repo.get_policy(conn)
    checkin_days = int(policy["raw_checkin_retention_days"])
    price_days = int(policy["raw_price_retention_days"])

    today = date.today()
    checkin_cutoff = (today - timedelta(days=checkin_days)).isoformat()
    price_cutoff = (today - timedelta(days=price_days)).isoformat()

    expired_checkins = tracking_repo.list_checkins_before(conn, checkin_cutoff)
    by_week: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in expired_checkins:
        d = date.fromisoformat(row["log_date"])
        monday = (d - timedelta(days=d.weekday())).isoformat()
        by_week[monday].append(row)

    aggregates_to_write = []
    for ws, rows in by_week.items():
        sleeps = [r["sleep_hours"] for r in rows if r["sleep_hours"] is not None]
        fatigues = [r["fatigue"] for r in rows if r["fatigue"] is not None]
        stresses = [r["stress"] for r in rows if r["stress"] is not None]
        aggregates_to_write.append({
            "week_start": ws,
            "avg_sleep_hours": round(sum(sleeps) / len(sleeps), 2) if sleeps else None,
            "avg_fatigue": round(sum(fatigues) / len(fatigues), 2) if fatigues else None,
            "avg_stress": round(sum(stresses) / len(stresses), 2) if stresses else None,
            "chest_events": sum(1 for r in rows if r["symptoms_chest"]),
            "neck_events": sum(1 for r in rows if r["symptoms_neck"]),
            "sample_count": len(rows),
        })

    if not dry_run:
        for agg in aggregates_to_write:
            tracking_repo.upsert_weekly_aggregate(conn, agg)
        deleted_checkins = tracking_repo.delete_checkins_before(conn, checkin_cutoff)
        deleted_prices = market_repo.delete_prices_before(conn, price_cutoff)
        conn.commit()
    else:
        deleted_checkins = len(expired_checkins)
        deleted_prices = conn.execute(
            """
            SELECT COUNT(*) FROM market_prices
            WHERE observed_date < ?
              AND id NOT IN (SELECT MAX(id) FROM market_prices GROUP BY ingredient_id)
            """,
            (price_cutoff,),
        ).fetchone()[0]

    return {
        "dry_run": dry_run,
        "checkin_cutoff_date": checkin_cutoff,
        "price_cutoff_date": price_cutoff,
        "weekly_aggregates_prepared": len(aggregates_to_write),
        "checkins_affected": deleted_checkins,
        "prices_affected": deleted_prices,
    }
