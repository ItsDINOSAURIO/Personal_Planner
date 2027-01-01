"""Nutrition, macro tuning, meal specification, and meal-log schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

TierType = Literal["cheap", "medium", "expensive", "mixed"]
SlotType = Literal["breakfast", "lunch", "dinner", "snack"]
OptimizeMode = Literal["min_cost", "balanced", "macro_precision"]


class LockedIngredientSpec(BaseModel):
    slot: SlotType
    ingredient_id: int
    fixed_grams: float | None = Field(default=None, gt=0, le=1000)


class OptimizeRequest(BaseModel):
    tier: TierType = "cheap"
    optimize_for: OptimizeMode = "balanced"
    target_kcal: float | None = Field(default=None, ge=1200, le=5500)
    target_protein_g: float | None = Field(default=None, ge=60, le=320)
    target_carbs_g: float | None = Field(default=None, ge=50, le=700)
    target_fat_g: float | None = Field(default=None, ge=25, le=200)
    target_fiber_min_g: float | None = Field(default=None, ge=10, le=80)
    target_fiber_max_g: float | None = Field(default=None, ge=15, le=100)
    meal_distribution: dict[SlotType, float] | None = None
    locked_ingredients: list[LockedIngredientSpec] = Field(default_factory=list)
    excluded_ingredient_ids: list[int] = Field(default_factory=list)
    max_iterations: int = Field(default=40, ge=5, le=150)


class SaveMealPlanRequest(BaseModel):
    plan_date: str | None = None
    optimize_request: OptimizeRequest


class MealLogItem(BaseModel):
    ingredient_id: int | None = None
    name: str
    grams: float = Field(gt=0, le=2000)
    kcal: float = Field(ge=0)
    protein_g: float = Field(ge=0)
    carbs_g: float = Field(default=0, ge=0)
    fat_g: float = Field(default=0, ge=0)
    fiber_g: float = Field(default=0, ge=0)
    cost_mxn: float = Field(default=0, ge=0)


class MealLogCreate(BaseModel):
    log_date: str | None = None
    slot: SlotType
    meal_name: str
    items: list[MealLogItem] = Field(min_length=1)
    notes: str = ""
