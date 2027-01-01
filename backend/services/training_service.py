"""Training rotation, safety adaptation, and session logging service."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from backend.core.exceptions import ValidationRuleError
from backend.repositories import tracking_repo, training_repo
from backend.services.safety_service import evaluate_safety_and_readiness

ROTATION_ORDER = ["A", "B", "C", "D"]


def compute_next_rotation(conn: sqlite3.Connection) -> dict[str, Any]:
    sessions = {s["code"]: s for s in training_repo.list_sessions(conn)}
    last_log = training_repo.get_last_completed_rotation_log(conn)

    if last_log and last_log["session_code"] in ROTATION_ORDER:
        next_idx = (ROTATION_ORDER.index(last_log["session_code"]) + 1) % len(ROTATION_ORDER)
    else:
        next_idx = 0

    ordered_codes = ROTATION_ORDER[next_idx:] + ROTATION_ORDER[:next_idx]
    sequence = [sessions[c] for c in ordered_codes if c in sessions]
    return {
        "next_session": sequence[0] if sequence else None,
        "sequence": sequence,
        "last_completed": last_log,
    }


def adapt_session_for_safety(session: dict[str, Any], safety: dict[str, Any]) -> dict[str, Any]:
    adapted = dict(session)
    adapted_items = []
    if not safety["cardio_active_safe"]:
        adapted["effective_status"] = "gated_mobility_only"
        adapted["effective_note"] = (
            "Gated pending cardiac clearance: 15–25 min easy flat walking + pain-free "
            "neck/thoracic/hip mobility only. No straining or breath-holding."
        )
        for item in session.get("items", []):
            new_item = dict(item)
            new_item["active_prescription"] = "Hold until cleared — gentle mobility substitute"
            adapted_items.append(new_item)
    else:
        adapted["effective_status"] = (
            "recovery_reduced" if safety["mode"] == "recovery_modified" else "ready"
        )
        adapted["effective_note"] = (
            "Use lighter effort (RPE 5, talk-test) and keep morning timing (before 14:00)."
            if safety["mode"] == "recovery_modified"
            else session.get("notes", "")
        )
        for item in session.get("items", []):
            new_item = dict(item)
            if not safety["cervical_active_safe"] and item.get("cervical_alt"):
                new_item["active_prescription"] = f"{item['cervical_alt']} (cervical-safe swap)"
            elif safety["mode"] == "recovery_modified":
                new_item["active_prescription"] = f"{item.get('sets_reps', '')} — easy RPE 5, leave 4+ RIR"
            else:
                new_item["active_prescription"] = item.get("sets_reps", "")
            adapted_items.append(new_item)

    adapted["items"] = adapted_items
    return adapted


def get_training_overview(conn: sqlite3.Connection) -> dict[str, Any]:
    safety = evaluate_safety_and_readiness(conn)
    rotation = compute_next_rotation(conn)
    sessions = [adapt_session_for_safety(s, safety) for s in training_repo.list_sessions(conn)]
    return {
        "safety": safety,
        "next_session_code": rotation["next_session"]["code"] if rotation["next_session"] else "A",
        "sessions": sessions,
        "exercises": training_repo.list_exercises(conn),
        "recent_logs": training_repo.list_training_logs(conn, limit=12),
    }


def log_training_session(
    conn: sqlite3.Connection,
    *,
    log_date: str | None,
    session_code: str,
    status: str,
    rpe: int | None,
    chest_symptom: bool,
    neck_symptom: bool,
    notes: str,
) -> dict[str, Any]:
    if not training_repo.session_exists(conn, session_code):
        raise ValidationRuleError(f"Unknown session code: {session_code}")
    eff_date = log_date or date.today().isoformat()
    log_id = training_repo.create_training_log(
        conn,
        log_date=eff_date,
        session_code=session_code,
        status=status,
        rpe=rpe,
        chest_symptom=chest_symptom,
        neck_symptom=neck_symptom,
        notes=notes,
    )
    if chest_symptom or neck_symptom:
        tracking_repo.escalate_symptom_flag(
            conn, log_date=eff_date, chest_symptom=chest_symptom, neck_symptom=neck_symptom
        )
    return {
        "id": log_id,
        "saved": True,
        "safety": evaluate_safety_and_readiness(conn),
        "next_session": (compute_next_rotation(conn)["next_session"] or {}).get("code"),
    }
