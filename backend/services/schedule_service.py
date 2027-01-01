"""Schedule analysis and timezone-safe .ics export service."""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from typing import Any

from backend.core.exceptions import ValidationRuleError
from backend.repositories import profile_repo, schedule_repo
from backend.services.safety_service import evaluate_safety_and_readiness
from backend.services.training_service import compute_next_rotation
from backend.utils.ics import build_weekly_ics


def current_monday() -> date:
    today = date.today()
    return today - timedelta(days=today.weekday())


def compute_sleep_hours(wake_time: str, sleep_time: str) -> float:
    wh, wm = map(int, wake_time.split(":"))
    sh, sm = map(int, sleep_time.split(":"))
    wake_min = wh * 60 + wm
    sleep_min = sh * 60 + sm
    if wake_min <= sleep_min:
        wake_min += 24 * 60
    return round((wake_min - sleep_min) / 60.0, 2)


def analyze_schedule_health(day_template: dict[str, Any]) -> dict[str, Any]:
    sleep_hrs = compute_sleep_hours(day_template["wake_time"], day_template["sleep_time"])
    blocks = day_template.get("blocks", [])
    leisure_keywords = ("hobby", "wind-down", "free time", "reading", "study", "meditate")
    movement_keywords = ("gym", "walk", "mobility", "stretch")

    has_am_movement = any(
        any(k in b[1].lower() for k in movement_keywords) and b[0] < "14:00"
        for b in blocks
    )
    has_leisure = any(any(k in b[1].lower() for k in leisure_keywords) for b in blocks)
    notes = []
    if sleep_hrs < 7.0:
        notes.append("Below 7 h adult sleep guideline (AASM/SRS, PMID:26039963).")
    elif sleep_hrs < 8.0:
        notes.append("Meets ≥7 h minimum (7.5 h); protect bedtime strictly (PMID:26039963).")
    else:
        notes.append("Optimal ≥8 h sleep window scheduled.")
    if has_am_movement:
        notes.append("Includes movement before 14:00 — linked to longer sleep duration in young adults (PMID:36116773).")
    if has_leisure:
        notes.append("Preserves leisure/recovery block (PMID:40903203, PMID:36737260).")

    return {
        "sleep_hours": sleep_hrs,
        "has_morning_movement": has_am_movement,
        "has_leisure_block": has_leisure,
        "block_count": len(blocks),
        "notes": notes,
    }


def list_templates_with_health(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    tpls = schedule_repo.list_day_templates(conn)
    for t in tpls:
        t["health"] = analyze_schedule_health(t)
    return tpls


def get_week_plan(conn: sqlite3.Connection, week_start: str | None = None) -> dict[str, Any]:
    ws = week_start or current_monday().isoformat()
    rows = schedule_repo.get_week_plan_rows(conn, ws)
    days = [r["day_type"] for r in rows] if len(rows) == 7 else ["Day1", "Day2", "Day1", "Day2", "Day1", "Day3", "Day3"]
    return {"week_start": ws, "days": days}


def save_week_plan(conn: sqlite3.Connection, week_start: str, days: list[str]) -> dict[str, Any]:
    valid_codes = {t["code"] for t in schedule_repo.list_day_templates(conn)}
    for code in days:
        if code not in valid_codes:
            raise ValidationRuleError(f"Unknown day template: {code}")
    schedule_repo.save_week_plan(conn, week_start, days)
    return {"week_start": week_start, "days": days, "saved": True}


def get_today_schedule(conn: sqlite3.Connection, today: date | None = None) -> dict[str, Any] | None:
    ref = today or date.today()
    monday_str = (ref - timedelta(days=ref.weekday())).isoformat()
    day_idx = ref.weekday()
    day_code = schedule_repo.get_day_type_for_date(conn, monday_str, day_idx) or ("Day3" if day_idx >= 5 else "Day1")
    tpl = schedule_repo.get_day_template(conn, day_code)
    if tpl:
        tpl["health"] = analyze_schedule_health(tpl)
    return tpl


def export_weekly_ics(
    conn: sqlite3.Connection, *, week_start: str | None = None, days_csv: str | None = None
) -> tuple[str, str]:
    try:
        ws_date = date.fromisoformat(week_start) if week_start else current_monday()
    except ValueError as exc:
        raise ValidationRuleError("week_start must be YYYY-MM-DD") from exc

    day_codes = (
        [d.strip() for d in days_csv.split(",") if d.strip()]
        if days_csv
        else get_week_plan(conn, ws_date.isoformat())["days"]
    )
    if len(day_codes) != 7:
        raise ValidationRuleError("Exactly 7 day types are required.")

    tpl_map = {t["code"]: t for t in list_templates_with_health(conn)}
    configs = []
    for code in day_codes:
        if code not in tpl_map:
            raise ValidationRuleError(f"Invalid day code: {code}")
        configs.append(tpl_map[code])

    profile = profile_repo.get_profile(conn)
    safety = evaluate_safety_and_readiness(conn)
    rotation = compute_next_rotation(conn)
    ics_text = build_weekly_ics(
        week_start=ws_date,
        days_config=configs,
        timezone=profile.get("timezone", "America/Mexico_City"),
        next_session_sequence=rotation["sequence"],
        cardio_cleared=safety["cardio_active_safe"],
    )
    return ics_text, f"personal-routine-{ws_date.isoformat()}.ics"
