"""[LOW PRIORITY] Adaptive feedback loop producing explicit accept/dismiss weekly suggestions."""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from typing import Any

from backend.core.exceptions import NotFoundError
from backend.repositories import feedback_repo, tracking_repo, training_repo


def _current_monday_iso() -> str:
    today = date.today()
    return (today - timedelta(days=today.weekday())).isoformat()


def evaluate_weekly_feedback(conn: sqlite3.Connection) -> dict[str, Any]:
    week_start = _current_monday_iso()
    checkins = tracking_repo.list_checkins(conn, limit=7)
    training_logs = training_repo.list_training_logs(conn, limit=7)
    created: list[dict[str, Any]] = []

    low_sleep_days = [c for c in checkins if c.get("sleep_hours") is not None and c["sleep_hours"] <= 6.0]
    if len(low_sleep_days) >= 2 and not feedback_repo.suggestion_exists(conn, week_start, "sleep_schedule_swap"):
        created.append(
            feedback_repo.insert_suggestion(
                conn,
                week_start=week_start,
                category="sleep_schedule_swap",
                severity="warning",
                title="Swap one weekday gym block to recovery (Day 2)",
                rationale=(
                    f"{len(low_sleep_days)} recent check-ins logged ≤6 h sleep. Acute sleep loss "
                    "reduces performance ~7.6% and worsens endurance >30 min."
                ),
                proposed_action={"action": "convert_day_to_recovery", "target_day_type": "Day2"},
                evidence_pmid="PMID:35708888, PMID:36472094",
            )
        )

    chest_events = sum(1 for c in checkins if c.get("symptoms_chest")) + sum(
        1 for l in training_logs if l.get("chest_symptom")
    )
    if chest_events > 0 and not feedback_repo.suggestion_exists(conn, week_start, "clinical_pause"):
        created.append(
            feedback_repo.insert_suggestion(
                conn,
                week_start=week_start,
                category="clinical_pause",
                severity="critical",
                title="Hold loaded training & schedule clinician review",
                rationale=f"{chest_events} chest-symptom flag(s) logged recently. Keep mobility-only until cleared.",
                proposed_action={"action": "keep_mobility_only"},
                evidence_pmid="AHA warning signs",
            )
        )

    skipped_count = sum(1 for l in training_logs if l.get("status") == "skipped")
    if skipped_count >= 2 and not feedback_repo.suggestion_exists(conn, week_start, "volume_deload"):
        created.append(
            feedback_repo.insert_suggestion(
                conn,
                week_start=week_start,
                category="volume_deload",
                severity="info",
                title="Keep 3 sets / RPE 6 — avoid doubling skipped sessions",
                rationale=f"{skipped_count} skipped sessions recently. Resume rotation in order rather than catching up.",
                proposed_action={"action": "resume_rotation_no_double"},
                evidence_pmid="PMID:35146569, PMID:36579835",
            )
        )

    return {
        "week_start": week_start,
        "new_suggestions_created": len(created),
        "created": created,
        "pending_total": len(feedback_repo.list_suggestions(conn, status="pending")),
    }


def resolve_suggestion(conn: sqlite3.Connection, suggestion_id: int, status: str) -> dict[str, Any]:
    updated = feedback_repo.resolve_suggestion(conn, suggestion_id, status)
    if not updated:
        raise NotFoundError(f"Suggestion {suggestion_id} not found")
    return updated
