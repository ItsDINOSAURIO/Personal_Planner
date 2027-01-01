"""Onboarding wizard, draft sync, and personalization schemas."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

GoalType = Literal["recomposition", "fat_loss", "maintenance", "lean_gain"]
ActivityType = Literal["sedentary", "light", "moderate", "very_active"]
TierType = Literal["cheap", "medium", "expensive", "mixed"]
OptimizeMode = Literal["min_cost", "balanced", "macro_precision"]
TrainingWindow = Literal["morning", "midday", "evening"]
EquipmentType = Literal["full_gym", "dumbbells_only", "home_minimal"]
ExclusionTag = Literal["no_fish", "no_dairy", "no_beef_pork", "no_peanuts", "no_legumes"]


class OnboardingCompleteAnswers(BaseModel):
    # Step 1: Basics & Goal
    name: str = Field(min_length=1, max_length=80)
    age: int = Field(ge=14, le=110)
    sex: Literal["male", "female", "other"] = "male"
    height_cm: float = Field(gt=80, lt=250)
    weight_kg: float = Field(gt=30, lt=300)
    goal: GoalType = "recomposition"
    location: str = Field(default="Estado de México", min_length=1, max_length=120)
    timezone: str = Field(default="America/Mexico_City", min_length=1, max_length=64)

    # Step 2: Macros & Budget
    activity_level: ActivityType = "moderate"
    protein_g_per_kg: float = Field(default=1.8, ge=1.0, le=2.6)
    meals_per_day: int = Field(default=4, ge=3, le=5)
    default_tier: TierType = "cheap"
    default_optimize_for: OptimizeMode = "balanced"
    dietary_exclusions: list[ExclusionTag] = Field(default_factory=list)

    # Step 3: Routine Requirements
    wake_time: str = Field(default="05:00", pattern=r"^\d{2}:\d{2}$")
    bedtime: str = Field(default="21:00", pattern=r"^\d{2}:\d{2}$")
    office_weekdays: list[int] = Field(default_factory=list)
    commute_one_way_min: int = Field(default=60, ge=0, le=240)
    training_days_per_week: int = Field(default=4, ge=2, le=6)
    preferred_training_window: TrainingWindow = "morning"
    equipment_access: EquipmentType = "full_gym"

    # Step 4: Safety Screening
    has_chest_symptoms: bool = False
    has_neck_pain: bool = False
    cardio_cleared: bool = False
    cervical_cleared: bool = False
    clinical_notes: str = ""


class OnboardingDraftUpdate(BaseModel):
    current_step: int = Field(default=1, ge=1, le=4)
    answers: dict[str, Any] = Field(default_factory=dict)
    client_updated_at: str | None = None


class OnboardingSyncRequest(BaseModel):
    current_step: int = Field(default=1, ge=1, le=4)
    answers: dict[str, Any] = Field(default_factory=dict)
    status: Literal["not_started", "in_progress", "completed"] = "in_progress"
    client_updated_at: str


class OnboardingPreviewRequest(BaseModel):
    answers: dict[str, Any] = Field(default_factory=dict)
