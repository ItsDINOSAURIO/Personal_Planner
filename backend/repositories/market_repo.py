"""Market prices and ingestion run log repository."""

from __future__ import annotations

import sqlite3
from typing import Any

from backend.repositories.base import now_iso, rows_dicts


def get_latest_two_prices(conn: sqlite3.Connection, ingredient_id: int) -> list[dict[str, Any]]:
    return rows_dicts(
        conn.execute(
            "SELECT * FROM market_prices WHERE ingredient_id = ? "
            "ORDER BY observed_date DESC, id DESC LIMIT 2",
            (ingredient_id,),
        ).fetchall()
    )


def price_exists_for_day_source(
    conn: sqlite3.Connection, ingredient_id: int, source_name: str, observed_date: str
) -> bool:
    return (
        conn.execute(
            "SELECT 1 FROM market_prices WHERE ingredient_id = ? AND source_name = ? AND observed_date = ? LIMIT 1",
            (ingredient_id, source_name, observed_date),
        ).fetchone()
        is not None
    )


def insert_market_price(
    conn: sqlite3.Connection,
    *,
    ingredient_id: int,
    price_mxn: float,
    unit_qty: float,
    source_name: str,
    location: str,
    observed_date: str,
    is_live_snapshot: bool,
    commit: bool = True,
) -> int:
    cur = conn.execute(
        """
        INSERT INTO market_prices
        (ingredient_id, price_mxn, unit_qty, source_name, location, observed_date, is_live_snapshot, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ingredient_id, price_mxn, unit_qty, source_name,
            location, observed_date, int(is_live_snapshot), now_iso(),
        ),
    )
    if commit:
        conn.commit()
    return int(cur.lastrowid)


def list_price_history(conn: sqlite3.Connection, ingredient_id: int, limit: int = 30) -> list[dict[str, Any]]:
    return rows_dicts(
        conn.execute(
            "SELECT * FROM market_prices WHERE ingredient_id = ? ORDER BY observed_date DESC, id DESC LIMIT ?",
            (ingredient_id, limit),
        ).fetchall()
    )


def log_ingestion_run(
    conn: sqlite3.Connection,
    *,
    provider: str,
    status: str,
    records_received: int,
    records_inserted: int,
    records_skipped: int,
    anomalies_count: int,
    error_message: str,
    started_at: str,
    finished_at: str,
) -> int:
    cur = conn.execute(
        """
        INSERT INTO price_ingestion_runs
        (provider, status, records_received, records_inserted, records_skipped,
         anomalies_count, error_message, started_at, finished_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            provider, status, records_received, records_inserted, records_skipped,
            anomalies_count, error_message, started_at, finished_at,
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_ingestion_runs(conn: sqlite3.Connection, limit: int = 20) -> list[dict[str, Any]]:
    return rows_dicts(
        conn.execute(
            "SELECT * FROM price_ingestion_runs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    )


def delete_prices_before(conn: sqlite3.Connection, cutoff_date: str) -> int:
    # Keep at least the latest price per ingredient so pricing never disappears.
    cur = conn.execute(
        """
        DELETE FROM market_prices
        WHERE observed_date < ?
          AND id NOT IN (
              SELECT MAX(id) FROM market_prices GROUP BY ingredient_id
          )
        """,
        (cutoff_date,),
    )
    return cur.rowcount
