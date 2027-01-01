"""Ingredient catalog and market-price ingestion schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class IngredientCreate(BaseModel):
    name: str
    name_es: str
    category: Literal["protein", "carb", "produce", "dairy", "fat", "pantry"]
    price_tier: Literal["cheap", "medium", "expensive"]
    unit: Literal["kg", "L", "piece"] = "kg"
    kcal_per_100g: float = Field(ge=0)
    protein_per_100g: float = Field(ge=0)
    carbs_per_100g: float = Field(ge=0)
    fat_per_100g: float = Field(ge=0)
    fiber_per_100g: float = Field(default=0, ge=0)
    typical_serving_g: float = Field(default=100, gt=0)
    measurement_basis: Literal["ready", "cooked", "dry"] = "ready"
    yield_factor: float = Field(default=1.0, gt=0.1, le=6.0)
    min_serving_g: float = Field(default=20, gt=0)
    max_serving_g: float = Field(default=300, gt=0)
    step_g: float = Field(default=5, gt=0)
    allowed_slots: list[str] = Field(default_factory=lambda: ["breakfast", "lunch", "dinner", "snack"])
    price_mxn: float | None = Field(default=None, gt=0)
    source_name: str = "user_entry"
    notes: str = ""


class MarketPriceCreate(BaseModel):
    ingredient_id: int
    price_mxn: float = Field(gt=0)
    unit_qty: float = Field(default=1.0, gt=0)
    source_name: str = "user_entry"
    location: str = "CDMX / Estado de México"
    observed_date: str | None = None
    is_live_snapshot: bool = True


class MarketPriceBulk(BaseModel):
    provider: str = "bulk_api"
    deduplicate: bool = True
    prices: list[MarketPriceCreate]


class ProviderRunRequest(BaseModel):
    provider: Literal["sniim", "ceda_ficeda", "profeco_qqp"]
    dry_run: bool = True
