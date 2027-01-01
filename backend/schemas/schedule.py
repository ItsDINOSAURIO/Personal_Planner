"""Schedule and weekly plan schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class WeeklyPlanSave(BaseModel):
    week_start: str
    days: list[str] = Field(min_length=7, max_length=7)
