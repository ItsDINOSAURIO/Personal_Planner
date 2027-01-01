"""SQLAlchemy 2.0 ORM models matching every table in Personal Health Planner.

Works unchanged with SQLite (local DEV/PRE/PRO) and PostgreSQL (future cloud PRE/PRO).
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.db.orm_base import Base


class UserProfile(Base):
    __tablename__ = "user_profile"
    __table_args__ = (CheckConstraint("id = 1", name="singleton"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    name: Mapped[str] = mapped_column(String(80), nullable=False, default="Personal Profile")
    age: Mapped[int] = mapped_column(Integer, nullable=False, default=23)
    sex: Mapped[str] = mapped_column(String(16), nullable=False, default="male")
    height_cm: Mapped[float] = mapped_column(Float, nullable=False, default=178.0)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False, default=89.0)
    target_bf_min: Mapped[float] = mapped_column(Float, nullable=False, default=17.0)
    target_bf_max: Mapped[float] = mapped_column(Float, nullable=False, default=20.0)
    location: Mapped[str] = mapped_column(String(120), nullable=False, default="Estado de México")
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="America/Mexico_City")
    baseline_kcal: Mapped[int] = mapped_column(Integer, nullable=False, default=2450)
    protein_g_per_kg: Mapped[float] = mapped_column(Float, nullable=False, default=1.8)
    fiber_min_g: Mapped[int] = mapped_column(Integer, nullable=False, default=25)
    fiber_max_g: Mapped[int] = mapped_column(Integer, nullable=False, default=35)
    water_min_l: Mapped[float] = mapped_column(Float, nullable=False, default=2.0)
    water_max_l: Mapped[float] = mapped_column(Float, nullable=False, default=3.0)
    creatine_enabled: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)


class ClearanceStatus(Base):
    __tablename__ = "clearance_status"
    __table_args__ = (CheckConstraint("id = 1", name="singleton"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    cardio_cleared: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cervical_cleared: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_clinical_review: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)


class OnboardingState(Base):
    __tablename__ = "onboarding_state"
    __table_args__ = (
        CheckConstraint("id = 1", name="singleton"),
        CheckConstraint("status IN ('not_started', 'in_progress', 'completed')", name="status_valid"),
        CheckConstraint("current_step BETWEEN 1 AND 4", name="step_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    client_key: Mapped[str] = mapped_column(String(64), nullable=False, default="local-primary")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="not_started")
    current_step: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    answers_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    derived_summary_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)
    completed_at: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class NutritionPreferences(Base):
    __tablename__ = "nutrition_preferences"
    __table_args__ = (
        CheckConstraint("id = 1", name="singleton"),
        CheckConstraint("meals_per_day BETWEEN 3 AND 5", name="meals_range"),
        CheckConstraint("default_tier IN ('cheap', 'medium', 'expensive', 'mixed')", name="tier_valid"),
        CheckConstraint("default_optimize_for IN ('min_cost', 'balanced', 'macro_precision')", name="opt_valid"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    goal: Mapped[str] = mapped_column(String(32), nullable=False, default="recomposition")
    activity_level: Mapped[str] = mapped_column(String(32), nullable=False, default="moderate")
    meals_per_day: Mapped[int] = mapped_column(Integer, nullable=False, default=4)
    meal_distribution_json: Mapped[str] = mapped_column(Text, nullable=False)
    default_tier: Mapped[str] = mapped_column(String(16), nullable=False, default="cheap")
    default_optimize_for: Mapped[str] = mapped_column(String(24), nullable=False, default="balanced")
    dietary_exclusions_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    excluded_ingredient_ids_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)


class RoutinePreferences(Base):
    __tablename__ = "routine_preferences"
    __table_args__ = (
        CheckConstraint("id = 1", name="singleton"),
        CheckConstraint("training_days_per_week BETWEEN 2 AND 6", name="train_days_range"),
        CheckConstraint("preferred_training_window IN ('morning', 'midday', 'evening')", name="window_valid"),
        CheckConstraint("equipment_access IN ('full_gym', 'dumbbells_only', 'home_minimal')", name="equip_valid"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    wake_time: Mapped[str] = mapped_column(String(5), nullable=False, default="05:00")
    bedtime: Mapped[str] = mapped_column(String(5), nullable=False, default="21:00")
    office_weekdays_json: Mapped[str] = mapped_column(Text, nullable=False, default="[1,3]")
    commute_one_way_min: Mapped[int] = mapped_column(Integer, nullable=False, default=120)
    training_days_per_week: Mapped[int] = mapped_column(Integer, nullable=False, default=4)
    preferred_training_window: Mapped[str] = mapped_column(String(16), nullable=False, default="morning")
    equipment_access: Mapped[str] = mapped_column(String(24), nullable=False, default="full_gym")
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)


class WeightLog(Base):
    __tablename__ = "weight_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    log_date: Mapped[str] = mapped_column(String(10), nullable=False, unique=True)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    waist_cm: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)


class DailyCheckin(Base):
    __tablename__ = "daily_checkins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    log_date: Mapped[str] = mapped_column(String(10), nullable=False, unique=True)
    sleep_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    sleep_quality: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    fatigue: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    stress: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    symptoms_chest: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    symptoms_neck: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)


class WeeklyHealthAggregate(Base):
    __tablename__ = "weekly_health_aggregates"

    week_start: Mapped[str] = mapped_column(String(10), primary_key=True)
    avg_sleep_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    avg_fatigue: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    avg_stress: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    chest_events: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    neck_events: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sample_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)


class DayTemplate(Base):
    __tablename__ = "day_templates"

    code: Mapped[str] = mapped_column(String(16), primary_key=True)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    wake_time: Mapped[str] = mapped_column(String(5), nullable=False, default="05:00")
    sleep_time: Mapped[str] = mapped_column(String(5), nullable=False, default="21:00")
    is_office_day: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    blocks_json: Mapped[str] = mapped_column(Text, nullable=False)

    weekly_entries: Mapped[list["WeeklyPlan"]] = relationship(back_populates="template")


class WeeklyPlan(Base):
    __tablename__ = "weekly_plan"
    __table_args__ = (
        UniqueConstraint("week_start", "day_index", name="uq_week_day"),
        CheckConstraint("day_index BETWEEN 0 AND 6", name="day_index_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    week_start: Mapped[str] = mapped_column(String(10), nullable=False)
    day_index: Mapped[int] = mapped_column(Integer, nullable=False)
    day_type: Mapped[str] = mapped_column(String(16), ForeignKey("day_templates.code"), nullable=False)
    assigned_session_code: Mapped[Optional[str]] = mapped_column(
        String(8), ForeignKey("training_sessions.code"), nullable=True
    )

    template: Mapped["DayTemplate"] = relationship(back_populates="weekly_entries")


class TrainingSession(Base):
    __tablename__ = "training_sessions"

    code: Mapped[str] = mapped_column(String(8), primary_key=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    duration_min: Mapped[int] = mapped_column(Integer, nullable=False)
    focus: Mapped[str] = mapped_column(String(120), nullable=False)
    rpe_target: Mapped[str] = mapped_column(String(120), nullable=False)
    requires_cardio_clearance: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    requires_cervical_clearance: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_optional: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    items_json: Mapped[str] = mapped_column(Text, nullable=False)

    logs: Mapped[list["TrainingLog"]] = relationship(back_populates="session")


class Exercise(Base):
    __tablename__ = "exercises"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    setup: Mapped[str] = mapped_column(Text, nullable=False)
    execution: Mapped[str] = mapped_column(Text, nullable=False)
    breathing: Mapped[str] = mapped_column(Text, nullable=False)
    avoid: Mapped[str] = mapped_column(Text, nullable=False)
    neck_safe: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    cardio_safe: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ace_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    session_codes_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")


class TrainingLog(Base):
    __tablename__ = "training_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    log_date: Mapped[str] = mapped_column(String(10), nullable=False)
    session_code: Mapped[str] = mapped_column(
        String(8), ForeignKey("training_sessions.code"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="completed")
    rpe: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    chest_symptom: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    neck_symptom: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)

    session: Mapped["TrainingSession"] = relationship(back_populates="logs")


class Ingredient(Base):
    __tablename__ = "ingredients"
    __table_args__ = (
        CheckConstraint("price_tier IN ('cheap', 'medium', 'expensive')", name="tier_valid"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    name_es: Mapped[str] = mapped_column(String(140), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    price_tier: Mapped[str] = mapped_column(String(16), nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False, default="kg")
    kcal_per_100g: Mapped[float] = mapped_column(Float, nullable=False)
    protein_per_100g: Mapped[float] = mapped_column(Float, nullable=False)
    carbs_per_100g: Mapped[float] = mapped_column(Float, nullable=False)
    fat_per_100g: Mapped[float] = mapped_column(Float, nullable=False)
    fiber_per_100g: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    typical_serving_g: Mapped[float] = mapped_column(Float, nullable=False, default=100.0)
    measurement_basis: Mapped[str] = mapped_column(String(16), nullable=False, default="ready")
    yield_factor: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    min_serving_g: Mapped[float] = mapped_column(Float, nullable=False, default=20.0)
    max_serving_g: Mapped[float] = mapped_column(Float, nullable=False, default=300.0)
    step_g: Mapped[float] = mapped_column(Float, nullable=False, default=5.0)
    allowed_slots_json: Mapped[str] = mapped_column(
        Text, nullable=False, default='["breakfast","lunch","dinner","snack"]'
    )
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    active: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    prices: Mapped[list["MarketPrice"]] = relationship(
        back_populates="ingredient", cascade="all, delete-orphan"
    )


class MarketPrice(Base):
    __tablename__ = "market_prices"
    __table_args__ = (
        Index("idx_market_prices_ing_date", "ingredient_id", "observed_date", "id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ingredient_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=False
    )
    price_mxn: Mapped[float] = mapped_column(Float, nullable=False)
    unit_qty: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    source_name: Mapped[str] = mapped_column(String(64), nullable=False)
    location: Mapped[str] = mapped_column(String(120), nullable=False, default="CDMX / Estado de México")
    observed_date: Mapped[str] = mapped_column(String(10), nullable=False)
    is_live_snapshot: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)

    ingredient: Mapped["Ingredient"] = relationship(back_populates="prices")


class PriceIngestionRun(Base):
    __tablename__ = "price_ingestion_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider: Mapped[str] = mapped_column(String(48), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    records_received: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_inserted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_skipped: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    anomalies_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str] = mapped_column(Text, nullable=False, default="")
    started_at: Mapped[str] = mapped_column(Text, nullable=False)
    finished_at: Mapped[str] = mapped_column(Text, nullable=False)


class MealTemplate(Base):
    __tablename__ = "meal_templates"
    __table_args__ = (
        CheckConstraint("slot IN ('breakfast', 'lunch', 'dinner', 'snack')", name="slot_valid"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    slot: Mapped[str] = mapped_column(String(16), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    prep_note: Mapped[str] = mapped_column(Text, nullable=False)
    components_json: Mapped[str] = mapped_column(Text, nullable=False)


class MealLog(Base):
    __tablename__ = "meal_logs"
    __table_args__ = (
        CheckConstraint("slot IN ('breakfast', 'lunch', 'dinner', 'snack')", name="slot_valid"),
        Index("idx_meal_logs_date", "log_date", "id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    log_date: Mapped[str] = mapped_column(String(10), nullable=False)
    slot: Mapped[str] = mapped_column(String(16), nullable=False)
    meal_name: Mapped[str] = mapped_column(String(120), nullable=False)
    items_json: Mapped[str] = mapped_column(Text, nullable=False)
    total_kcal: Mapped[float] = mapped_column(Float, nullable=False)
    total_protein_g: Mapped[float] = mapped_column(Float, nullable=False)
    total_carbs_g: Mapped[float] = mapped_column(Float, nullable=False)
    total_fat_g: Mapped[float] = mapped_column(Float, nullable=False)
    total_fiber_g: Mapped[float] = mapped_column(Float, nullable=False)
    total_cost_mxn: Mapped[float] = mapped_column(Float, nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)


class MealPlanSnapshot(Base):
    __tablename__ = "meal_plan_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_date: Mapped[str] = mapped_column(String(10), nullable=False)
    tier: Mapped[str] = mapped_column(String(16), nullable=False)
    optimize_for: Mapped[str] = mapped_column(String(24), nullable=False)
    targets_json: Mapped[str] = mapped_column(Text, nullable=False)
    meals_json: Mapped[str] = mapped_column(Text, nullable=False)
    daily_summary_json: Mapped[str] = mapped_column(Text, nullable=False)
    grocery_list_json: Mapped[str] = mapped_column(Text, nullable=False)
    solver_meta_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)


class DataPolicy(Base):
    __tablename__ = "data_policies"
    __table_args__ = (CheckConstraint("id = 1", name="singleton"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    raw_checkin_retention_days: Mapped[int] = mapped_column(Integer, nullable=False, default=180)
    raw_price_retention_days: Mapped[int] = mapped_column(Integer, nullable=False, default=365)
    auto_backup_keep_count: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)


class BackupRecord(Base):
    __tablename__ = "backup_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    filename: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)


class AdaptationSuggestion(Base):
    __tablename__ = "adaptation_suggestions"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'accepted', 'dismissed')", name="status_valid"),
        Index("idx_adaptation_status", "status", "week_start"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    week_start: Mapped[str] = mapped_column(String(10), nullable=False)
    category: Mapped[str] = mapped_column(String(48), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    proposed_action_json: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_pmid: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    resolved_at: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class ResearchRecord(Base):
    __tablename__ = "research_records"
    __table_args__ = (UniqueConstraint("topic", "record_num", name="uq_topic_num"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    topic: Mapped[str] = mapped_column(String(48), nullable=False)
    record_num: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    authors_year: Mapped[str] = mapped_column(String(160), nullable=False)
    pmid: Mapped[Optional[str]] = mapped_column(String(24), nullable=True)
    doi: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_level: Mapped[str] = mapped_column(String(32), nullable=False)
    audit_status: Mapped[str] = mapped_column(String(32), nullable=False)
    audit_notes: Mapped[str] = mapped_column(Text, nullable=False)
    planner_rule_link: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    summary: Mapped[str] = mapped_column(Text, nullable=False)
