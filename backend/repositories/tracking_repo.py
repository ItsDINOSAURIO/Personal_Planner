"""Weight logs, daily check-ins, and rolled-up weekly health aggregates."""

from __future__ import annotations

import sqlite3
from typing import Any

from backend.repositories.base import now_iso, row_dict, rows_dicts


def list_weights(conn: sqlite3.Connection, limit: int = 30) -> list[dict[str, Any]]:
    return rows_dicts(
        conn.execute("SELECT * FROM weight_logs ORDER BY log_date DESC LIMIT ?", (limit,)).fetchall()
    )


def upsert_weight(
    conn: sqlite3.Connection,
    *,
    log_date: str,
    weight_kg: float,
    waist_cm: float | None,
    notes: str,
) -> None:
    conn.execute(
        """
        INSERT INTO weight_logs (log_date, weight_kg, waist_cm, notes, created_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(log_date) DO UPDATE SET
            weight_kg = excluded.weight_kg,
            waist_cm = excluded.waist_cm,
            notes = excluded.notes
        """,
        (log_date, weight_kg, waist_cm, notes, now_iso()),
    )
    conn.execute(
        "UPDATE user_profile SET weight_kg = ?, updated_at = ? WHERE id = 1",
        (weight_kg, now_iso()),
    )
    conn.commit()


def list_checkins(conn: sqlite3.Connection, limit: int = 14) -> list[dict[str, Any]]:
    return rows_dicts(
        conn.execute("SELECT * FROM daily_checkins ORDER BY log_date DESC LIMIT ?", (limit,)).fetchall()
    )


def get_latest_checkin(conn: sqlite3.Connection) -> dict[str, Any] | None:
    return row_dict(
        conn.execute("SELECT * FROM daily_checkins ORDER BY log_date DESC LIMIT 1").fetchone()
    )


def upsert_checkin(
    conn: sqlite3.Connection,
    *,
    log_date: str,
    sleep_hours: float | None,
    sleep_quality: int | None,
    fatigue: int | None,
    stress: int | None,
    symptoms_chest: bool,
    symptoms_neck: bool,
    notes: str,
) -> None:
    conn.execute(
        """
        INSERT INTO daily_checkins
        (log_date, sleep_hours, sleep_quality, fatigue, stress, symptoms_chest, symptoms_neck, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(log_date) DO UPDATE SET
            sleep_hours = excluded.sleep_hours,
            sleep_quality = excluded.sleep_quality,
            fatigue = excluded.fatigue,
            stress = excluded.stress,
            symptoms_chest = excluded.symptoms_chest,
            symptoms_neck = excluded.symptoms_neck,
            notes = excluded.notes
        """,
        (
            log_date, sleep_hours, sleep_quality, fatigue, stress,
            int(symptoms_chest), int(symptoms_neck), notes, now_iso(),
        ),
    )
    conn.commit()


def escalate_symptom_flag(
    conn: sqlite3.Connection,
    *,
    log_date: str,
    chest_symptom: bool,
    neck_symptom: bool,
    notes: str = "Symptom flagged during training log.",
) -> None:
    conn.execute(
        """
        INSERT INTO daily_checkins (log_date, symptoms_chest, symptoms_neck, notes, created_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(log_date) DO UPDATE SET
            symptoms_chest = MAX(daily_checkins.symptoms_chest, excluded.symptoms_chest),
            symptoms_neck = MAX(daily_checkins.symptoms_neck, excluded.symptoms_neck)
        """,
        (log_date, int(chest_symptom), int(neck_symptom), notes, now_iso()),
    )
    conn.commit()


def list_checkins_before(conn: sqlite3.Connection, cutoff_date: str) -> list[dict[str, Any]]:
    return rows_dicts(
        conn.execute(
            "SELECT * FROM daily_checkins WHERE log_date < ? ORDER BY log_date ASC",
            (cutoff_date,),
        ).fetchall()
    )


def upsert_weekly_aggregate(conn: sqlite3.Connection, agg: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO weekly_health_aggregates
        (week_start, avg_sleep_hours, avg_fatigue, avg_stress, chest_events, neck_events, sample_count, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(week_start) DO UPDATE SET
            avg_sleep_hours = excluded.avg_sleep_hours,
            avg_fatigue = excluded.avg_fatigue,
            avg_stress = excluded.avg_stress,
            chest_events = excluded.chest_events,
            neck_events = excluded.neck_events,
            sample_count = excluded.sample_count,
            updated_at = excluded.updated_at
        """,
        (
            agg["week_start"], agg["avg_sleep_hours"], agg["avg_fatigue"], agg["avg_stress"],
            agg["chest_events"], agg["neck_events"], agg["sample_count"], now_iso(),
        ),
    )


def delete_checkins_before(conn: sqlite3.Connection, cutoff_date: str) -> int:
    cur = conn.execute("DELETE FROM daily_checkins WHERE log_date < ?", (cutoff_date,))
    return cur.rowcount


def list_weekly_aggregates(conn: sqlite3.Connection, limit: int = 24) -> list[dict[str, Any]]:
    return rows_dicts(
        conn.execute(
            "SELECT * FROM weekly_health_aggregates ORDER BY week_start DESC LIMIT ?", (limit,)
        ).fetchall()
    )
