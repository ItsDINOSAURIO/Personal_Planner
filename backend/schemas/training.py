"""Training session log schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class TrainingLogCreate(BaseModel):
    log_date: str | None = None
    session_code: str
    status: str = Field(default="completed", pattern="^(completed|modified|skipped)$")
    rpe: int | None = Field(default=None, ge=1, le=10)
    chest_symptom: bool = False
    neck_symptom: bool = False
    notes: str = ""
