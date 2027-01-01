"""Timezone-safe .ics calendar generator linked to active training rotation."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any


def _stamp_local(dt: datetime) -> str:
    return dt.strftime("%Y%m%dT%H%M%S")


def _esc(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(",", "\\,")
        .replace(";", "\\;")
        .replace("\n", "\\n")
    )


def build_weekly_ics(
    week_start: date,
    days_config: list[dict[str, Any]],
    timezone: str = "America/Mexico_City",
    next_session_sequence: list[dict[str, Any]] | None = None,
    cardio_cleared: bool = False,
) -> str:
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Personal Health Planner API//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-TIMEZONE:{timezone}",
    ]

    now_stamp = _stamp_local(datetime.now())
    seq = next_session_sequence or []
    seq_idx = 0

    for day_offset, day_info in enumerate(days_config[:7]):
        current_date = week_start + timedelta(days=day_offset)
        blocks = day_info.get("blocks", [])
        wake_time = day_info.get("wake_time", "05:00")
        assigned = day_info.get("assigned_session")

        injected_label = None
        if any("next training rotation" in b[1].lower() for b in blocks):
            if not cardio_cleared:
                injected_label = "Gentle walk & pain-free mobility (pending clinical clearance)"
            elif assigned:
                injected_label = f"Gym - Session {assigned['code']}: {assigned['name']}"
            elif seq:
                s = seq[seq_idx % len(seq)]
                seq_idx += 1
                injected_label = f"Gym - Session {s['code']}: {s['name']}"

        for idx, block in enumerate(blocks):
            time_str, title = block[0], block[1]
            if injected_label and "next training rotation" in title.lower():
                title = injected_label

            h, m = map(int, time_str.split(":"))
            start_dt = datetime(current_date.year, current_date.month, current_date.day, h, m, 0)

            next_time = blocks[idx + 1][0] if idx + 1 < len(blocks) else wake_time
            nh, nm = map(int, next_time.split(":"))
            end_dt = datetime(current_date.year, current_date.month, current_date.day, nh, nm, 0)
            if end_dt <= start_dt:
                end_dt += timedelta(days=1)

            uid = f"{_stamp_local(start_dt)}-{day_offset}-{idx}@personal-planner"
            lines.extend(
                [
                    "BEGIN:VEVENT",
                    f"UID:{uid}",
                    f"DTSTAMP:{now_stamp}",
                    f"DTSTART;TZID={timezone}:{_stamp_local(start_dt)}",
                    f"DTEND;TZID={timezone}:{_stamp_local(end_dt)}",
                    f"SUMMARY:{_esc(title)}",
                    "END:VEVENT",
                ]
            )

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
