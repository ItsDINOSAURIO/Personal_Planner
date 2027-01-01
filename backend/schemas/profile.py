"""Profile and clinical clearance schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ProfileUpdate(BaseModel):
    name: str | None = None
    age: int | None = Field(default=None, ge=14, le=110)
    sex: str | None = None
    height_cm: float | None = Field(default=None, gt=80, lt=250)
    weight_kg: float | None = Field(default=None, gt=30, lt=300)
    target_bf_min: float | None = Field(default=None, ge=5, le=50)
    target_bf_max: float | None = Field(default=None, ge=5, le=50)
    location: str | None = None
    timezone: str | None = None
    baseline_kcal: int | None = Field(default=None, ge=1200, le=5500)
    protein_g_per_kg: float | None = Field(default=None, ge=0.8, le=3.0)
    fiber_min_g: int | None = Field(default=None, ge=10, le=80)
    fiber_max_g: int | None = Field(default=None, ge=10, le=100)
    water_min_l: float | None = Field(default=None, ge=1.0, le=6.0)
    water_max_l: float | None = Field(default=None, ge=1.0, le=8.0)
    creatine_enabled: bool | None = None


class ClearanceUpdate(BaseModel):
    cardio_cleared: bool
    cervical_cleared: bool
    last_clinical_review: str | None = None
    notes: str = ""
