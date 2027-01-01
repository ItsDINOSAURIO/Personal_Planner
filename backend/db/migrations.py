"""Versioned, idempotent additive SQLite migrations."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from backend.core.logging import get_logger

logger = get_logger("migrations")

BASE_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT NOT NULL DEFAULT 'Personal Profile',
    age INTEGER NOT NULL DEFAULT 23,
    sex TEXT NOT NULL DEFAULT 'male',
    height_cm REAL NOT NULL DEFAULT 178,
    weight_kg REAL NOT NULL DEFAULT 89,
    target_bf_min REAL NOT NULL DEFAULT 17,
    target_bf_max REAL NOT NULL DEFAULT 20,
    location TEXT NOT NULL DEFAULT 'Estado de México',
    timezone TEXT NOT NULL DEFAULT 'America/Mexico_City',
    baseline_kcal INTEGER NOT NULL DEFAULT 2450,
    protein_g_per_kg REAL NOT NULL DEFAULT 1.8,
    fiber_min_g INTEGER NOT NULL DEFAULT 25,
    fiber_max_g INTEGER NOT NULL DEFAULT 35,
    water_min_l REAL NOT NULL DEFAULT 2.0,
    water_max_l REAL NOT NULL DEFAULT 3.0,
    creatine_enabled INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS clearance_status (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    cardio_cleared INTEGER NOT NULL DEFAULT 0,
    cervical_cleared INTEGER NOT NULL DEFAULT 0,
    last_clinical_review TEXT,
    notes TEXT DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS weight_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    log_date TEXT NOT NULL UNIQUE,
    weight_kg REAL NOT NULL,
    waist_cm REAL,
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_checkins (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    log_date TEXT NOT NULL UNIQUE,
    sleep_hours REAL,
    sleep_quality INTEGER,
    fatigue INTEGER,
    stress INTEGER,
    symptoms_chest INTEGER NOT NULL DEFAULT 0,
    symptoms_neck INTEGER NOT NULL DEFAULT 0,
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS day_templates (
    code TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    description TEXT NOT NULL,
    wake_time TEXT NOT NULL DEFAULT '05:00',
    sleep_time TEXT NOT NULL DEFAULT '21:00',
    is_office_day INTEGER NOT NULL DEFAULT 0,
    blocks_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS weekly_plan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week_start TEXT NOT NULL,
    day_index INTEGER NOT NULL CHECK (day_index BETWEEN 0 AND 6),
    day_type TEXT NOT NULL REFERENCES day_templates(code),
    assigned_session_code TEXT,
    UNIQUE(week_start, day_index)
);

CREATE TABLE IF NOT EXISTS training_sessions (
    code TEXT PRIMARY KEY,
    sort_order INTEGER NOT NULL,
    name TEXT NOT NULL,
    duration_min INTEGER NOT NULL,
    focus TEXT NOT NULL,
    rpe_target TEXT NOT NULL,
    requires_cardio_clearance INTEGER NOT NULL DEFAULT 1,
    requires_cervical_clearance INTEGER NOT NULL DEFAULT 0,
    is_optional INTEGER NOT NULL DEFAULT 0,
    notes TEXT DEFAULT '',
    items_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS exercises (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    setup TEXT NOT NULL,
    execution TEXT NOT NULL,
    breathing TEXT NOT NULL,
    avoid TEXT NOT NULL,
    neck_safe INTEGER NOT NULL DEFAULT 1,
    cardio_safe INTEGER NOT NULL DEFAULT 0,
    ace_url TEXT,
    session_codes_json TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS training_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    log_date TEXT NOT NULL,
    session_code TEXT NOT NULL REFERENCES training_sessions(code),
    status TEXT NOT NULL DEFAULT 'completed',
    rpe INTEGER,
    chest_symptom INTEGER NOT NULL DEFAULT 0,
    neck_symptom INTEGER NOT NULL DEFAULT 0,
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ingredients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    name_es TEXT NOT NULL,
    category TEXT NOT NULL,
    price_tier TEXT NOT NULL CHECK (price_tier IN ('cheap', 'medium', 'expensive')),
    unit TEXT NOT NULL DEFAULT 'kg',
    kcal_per_100g REAL NOT NULL,
    protein_per_100g REAL NOT NULL,
    carbs_per_100g REAL NOT NULL,
    fat_per_100g REAL NOT NULL,
    fiber_per_100g REAL NOT NULL DEFAULT 0,
    typical_serving_g REAL NOT NULL DEFAULT 100,
    notes TEXT DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS market_prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ingredient_id INTEGER NOT NULL REFERENCES ingredients(id) ON DELETE CASCADE,
    price_mxn REAL NOT NULL,
    unit_qty REAL NOT NULL DEFAULT 1.0,
    source_name TEXT NOT NULL,
    location TEXT NOT NULL DEFAULT 'CDMX / Estado de México',
    observed_date TEXT NOT NULL,
    is_live_snapshot INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_market_prices_ing_date
    ON market_prices(ingredient_id, observed_date DESC, id DESC);

CREATE TABLE IF NOT EXISTS meal_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    slot TEXT NOT NULL CHECK (slot IN ('breakfast', 'lunch', 'dinner', 'snack')),
    name TEXT NOT NULL,
    prep_note TEXT NOT NULL,
    components_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS research_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic TEXT NOT NULL,
    record_num INTEGER NOT NULL,
    title TEXT NOT NULL,
    authors_year TEXT NOT NULL,
    pmid TEXT,
    doi TEXT,
    url TEXT NOT NULL,
    evidence_level TEXT NOT NULL,
    audit_status TEXT NOT NULL,
    audit_notes TEXT NOT NULL,
    planner_rule_link TEXT DEFAULT '',
    summary TEXT NOT NULL,
    UNIQUE(topic, record_num)
);
"""

V2_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS meal_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    log_date TEXT NOT NULL,
    slot TEXT NOT NULL CHECK (slot IN ('breakfast', 'lunch', 'dinner', 'snack')),
    meal_name TEXT NOT NULL,
    items_json TEXT NOT NULL,
    total_kcal REAL NOT NULL,
    total_protein_g REAL NOT NULL,
    total_carbs_g REAL NOT NULL,
    total_fat_g REAL NOT NULL,
    total_fiber_g REAL NOT NULL,
    total_cost_mxn REAL NOT NULL,
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_meal_logs_date ON meal_logs(log_date DESC, id DESC);

CREATE TABLE IF NOT EXISTS meal_plan_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_date TEXT NOT NULL,
    tier TEXT NOT NULL,
    optimize_for TEXT NOT NULL,
    targets_json TEXT NOT NULL,
    meals_json TEXT NOT NULL,
    daily_summary_json TEXT NOT NULL,
    grocery_list_json TEXT NOT NULL,
    solver_meta_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS price_ingestion_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    provider TEXT NOT NULL,
    status TEXT NOT NULL,
    records_received INTEGER NOT NULL DEFAULT 0,
    records_inserted INTEGER NOT NULL DEFAULT 0,
    records_skipped INTEGER NOT NULL DEFAULT 0,
    anomalies_count INTEGER NOT NULL DEFAULT 0,
    error_message TEXT DEFAULT '',
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS data_policies (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    raw_checkin_retention_days INTEGER NOT NULL DEFAULT 180,
    raw_price_retention_days INTEGER NOT NULL DEFAULT 365,
    auto_backup_keep_count INTEGER NOT NULL DEFAULT 10,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS weekly_health_aggregates (
    week_start TEXT PRIMARY KEY,
    avg_sleep_hours REAL,
    avg_fatigue REAL,
    avg_stress REAL,
    chest_events INTEGER NOT NULL DEFAULT 0,
    neck_events INTEGER NOT NULL DEFAULT 0,
    sample_count INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS backup_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL UNIQUE,
    size_bytes INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS adaptation_suggestions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week_start TEXT NOT NULL,
    category TEXT NOT NULL,
    severity TEXT NOT NULL,
    title TEXT NOT NULL,
    rationale TEXT NOT NULL,
    proposed_action_json TEXT NOT NULL,
    evidence_pmid TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'dismissed')),
    created_at TEXT NOT NULL,
    resolved_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_adaptation_status ON adaptation_suggestions(status, week_start DESC);
"""


V3_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS onboarding_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    client_key TEXT NOT NULL DEFAULT 'local-primary',
    status TEXT NOT NULL DEFAULT 'not_started' CHECK (status IN ('not_started', 'in_progress', 'completed')),
    current_step INTEGER NOT NULL DEFAULT 1 CHECK (current_step BETWEEN 1 AND 4),
    answers_json TEXT NOT NULL DEFAULT '{}',
    derived_summary_json TEXT NOT NULL DEFAULT '{}',
    version INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS nutrition_preferences (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    goal TEXT NOT NULL DEFAULT 'recomposition',
    activity_level TEXT NOT NULL DEFAULT 'moderate',
    meals_per_day INTEGER NOT NULL DEFAULT 4 CHECK (meals_per_day BETWEEN 3 AND 5),
    meal_distribution_json TEXT NOT NULL DEFAULT '{"breakfast":0.25,"lunch":0.30,"dinner":0.28,"snack":0.17}',
    default_tier TEXT NOT NULL DEFAULT 'cheap' CHECK (default_tier IN ('cheap', 'medium', 'expensive', 'mixed')),
    default_optimize_for TEXT NOT NULL DEFAULT 'balanced' CHECK (default_optimize_for IN ('min_cost', 'balanced', 'macro_precision')),
    dietary_exclusions_json TEXT NOT NULL DEFAULT '[]',
    excluded_ingredient_ids_json TEXT NOT NULL DEFAULT '[]',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS routine_preferences (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    wake_time TEXT NOT NULL DEFAULT '05:00',
    bedtime TEXT NOT NULL DEFAULT '21:00',
    office_weekdays_json TEXT NOT NULL DEFAULT '[1,3]',
    commute_one_way_min INTEGER NOT NULL DEFAULT 120,
    training_days_per_week INTEGER NOT NULL DEFAULT 4 CHECK (training_days_per_week BETWEEN 2 AND 6),
    preferred_training_window TEXT NOT NULL DEFAULT 'morning' CHECK (preferred_training_window IN ('morning', 'midday', 'evening')),
    equipment_access TEXT NOT NULL DEFAULT 'full_gym' CHECK (equipment_access IN ('full_gym', 'dumbbells_only', 'home_minimal')),
    updated_at TEXT NOT NULL
);
"""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _has_column(conn: sqlite3.Connection, table: str, column: str) -> bool:
    cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    return column in cols


def _applied_versions(conn: sqlite3.Connection) -> set[int]:
    return {r["version"] for r in conn.execute("SELECT version FROM schema_migrations").fetchall()}


def _mark_applied(conn: sqlite3.Connection, version: int, name: str) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
        (version, name, _now_iso()),
    )


def run_migrations(conn: sqlite3.Connection) -> list[int]:
    conn.executescript(BASE_SCHEMA_SQL)
    applied = _applied_versions(conn)
    ran: list[int] = []

    if 1 not in applied:
        _mark_applied(conn, 1, "initial_planner_schema")
        ran.append(1)

    if 2 not in applied:
        logger.info("Applying migration v2: macro specs, meal logs, governance, market ingest, feedback")
        conn.executescript(V2_TABLES_SQL)

        ingredient_alters = [
            ("measurement_basis", "TEXT NOT NULL DEFAULT 'ready'"),
            ("yield_factor", "REAL NOT NULL DEFAULT 1.0"),
            ("min_serving_g", "REAL NOT NULL DEFAULT 20.0"),
            ("max_serving_g", "REAL NOT NULL DEFAULT 300.0"),
            ("step_g", "REAL NOT NULL DEFAULT 5.0"),
            ("allowed_slots_json", "TEXT NOT NULL DEFAULT '[\"breakfast\",\"lunch\",\"dinner\",\"snack\"]'"),
        ]
        for col, ddl in ingredient_alters:
            if not _has_column(conn, "ingredients", col):
                conn.execute(f"ALTER TABLE ingredients ADD COLUMN {col} {ddl}")

        _mark_applied(conn, 2, "macro_optimizer_governance_market_feedback")
        ran.append(2)

    if 3 not in applied:
        logger.info("Applying migration v3: persistent onboarding state, nutrition & routine preferences")
        conn.executescript(V3_TABLES_SQL)
        _mark_applied(conn, 3, "onboarding_and_personalization")
        ran.append(3)

    conn.commit()
    return ran
