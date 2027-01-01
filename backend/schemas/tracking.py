"""Weight logs and daily check-in schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class WeightLogCreate(BaseModel):
    log_date: str | None = None
    weight_kg: float = Field(gt=30, lt=300)
    waist_cm: float | None = Field(default=None, gt=40, lt=200)
    notes: str = ""


class CheckinCreate(BaseModel):
    log_date: str | None = None
    sleep_hours: float | None = Field(default=None, ge=0, le=18)
    sleep_quality: int | None = Field(default=None, ge=1, le=5)
    fatigue: int | None = Field(default=None, ge=1, le=5)
    stress: int | None = Field(default=None, ge=1, le=5)
    symptoms_chest: bool = False
    symptoms_neck: bool = False
    notes: str = ""
