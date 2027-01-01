"""Safety gate and readiness service (AHA, ACSM PMID:41843416, Craven PMID:35708888, Lopes PMID:36472094)."""

from __future__ import annotations

import sqlite3
from typing import Any

from backend.repositories import profile_repo, tracking_repo


def evaluate_safety_and_readiness(conn: sqlite3.Connection) -> dict[str, Any]:
    clearance = profile_repo.get_clearance(conn)
    latest = tracking_repo.get_latest_checkin(conn)

    chest_flag = bool(latest and latest.get("symptoms_chest"))
    neck_flag = bool(latest and latest.get("symptoms_neck"))
    cardio_ok = bool(clearance.get("cardio_cleared")) and not chest_flag
    cervical_ok = bool(clearance.get("cervical_cleared")) and not neck_flag

    sleep_hours = latest.get("sleep_hours") if latest else None
    fatigue = latest.get("fatigue") if latest else None
    poor_sleep = sleep_hours is not None and sleep_hours <= 6.0
    high_fatigue = fatigue is not None and fatigue >= 4

    alerts: list[dict[str, Any]] = []
    if not clearance.get("cardio_cleared"):
        alerts.append({
            "severity": "critical",
            "code": "CARDIO_CLEARANCE_PENDING",
            "title": "Exertional chest clearance pending",
            "message": (
                "Gentle walking and pain-free mobility only. Avoid heavy loads, "
                "max-effort intervals, hard running, Hyrox simulations, and breath-holding."
            ),
            "evidence": "AHA warning signs",
        })
    if chest_flag:
        alerts.append({
            "severity": "critical",
            "code": "CHEST_SYMPTOM_LOGGED",
            "title": "Recent chest symptom logged",
            "message": (
                "Training locked until medically evaluated. Stop activity for pressure, "
                "faintness, unusual shortness of breath, rapid/irregular heartbeat, nausea, or sweating."
            ),
            "evidence": "AHA warning signs",
        })
    if not clearance.get("cervical_cleared") or neck_flag:
        alerts.append({
            "severity": "warning",
            "code": "CERVICAL_PRECAUTION",
            "title": "Cervical spine precaution active",
            "message": (
                "Use leg press instead of goblet squat, chest-supported rows/machines instead of "
                "unsupported loading, and skip heavy carries or overhead pressing."
            ),
            "evidence": "PMID:41843416, PMID:42319264",
        })
    if poor_sleep or high_fatigue:
        alerts.append({
            "severity": "info",
            "code": "RECOVERY_ADJUSTMENT",
            "title": "Reduce session intensity today",
            "message": (
                "Sleep ≤ 6 h or high fatigue detected. Acute sleep loss lowers performance "
                "(~7.6%, worse in PM and endurance >30 min). Swap to easy morning movement or rest."
            ),
            "evidence": "PMID:35708888, PMID:36472094",
        })

    if not cardio_ok:
        mode = "mobility_only"
    elif poor_sleep or high_fatigue:
        mode = "recovery_modified"
    else:
        mode = "full_progression"

    return {
        "mode": mode,
        "cardio_cleared": bool(clearance.get("cardio_cleared")),
        "cervical_cleared": bool(clearance.get("cervical_cleared")),
        "cardio_active_safe": cardio_ok,
        "cervical_active_safe": cervical_ok,
        "poor_sleep": poor_sleep,
        "high_fatigue": high_fatigue,
        "alerts": alerts,
    }
