# Database Architecture, ORM Decision & 3-Environment Guide (`DEV` / `PRE` / `PRO`)

## 1. ORM Selection — Why SQLAlchemy 2.0 + Alembic?

| Option | Status (2026–2027) | Fit for Personal Planner | Verdict |
|---|---|---|---|
| **SQLAlchemy 2.0 + Alembic** | Actively maintained industry standard | Native Python 3.14 typed ORM (`Mapped`/`mapped_column`), supports SQLite locally & switches to PostgreSQL via a single `PLANNER_DATABASE_URL` env var with zero model rewrites. | **Chosen** |
| **SQLModel** | Maintained (wraps SQLAlchemy) | Reduces boilerplate, though complex constraints/relationships and Alembic edge cases are cleaner in pure SQLAlchemy 2.0. | Good alternative |
| **Prisma Client Python** | **Archived / deprecated** (April 2025) | Relies on older engine binaries with no future patches or security updates. | **Avoid** |
| **MongoDB (Beanie / Motor)** | Maintained | Great for document workloads, but our schema is strongly relational (`ingredients` 1→N `market_prices`, `weekly_plan` → `day_templates`, `training_logs` → `training_sessions`, atomic backups). No local Mongo server installed. | Not the best fit |

All 23 typed ORM models live in [models.py](file:///D:/Desarrollos/Personal_Planner/backend/db/models.py), session factory in [session.py](file:///D:/Desarrollos/Personal_Planner/backend/db/session.py), and Alembic migrations in [alembic/](file:///D:/Desarrollos/Personal_Planner/alembic/env.py).

---

## 2. The 3 Isolated Environments (`DEV` / `PRE` / `PRO`)

| Env | Git Branch | Port | SQLite DB File (local, `.gitignore`'d) | Backup Folder | Config Template |
|---|---|---:|---|---|---|
| **DEV** | `dev` *(active)* | `8000` | `data/dev/planner_dev.db` | `data/dev/backups/` | `.env.dev.example` |
| **PRE** | `pre` | `8001` | `data/pre/planner_pre.db` | `data/pre/backups/` | `.env.pre.example` |
| **PRO** | `pro` (mirrors `main`) | `8002` | `data/pro/planner_pro.db` | `data/pro/backups/` | `.env.pro.example` |

### Promotion flow
```text
feature work -> dev branch (DEV DB :8000)
            -> merge to pre branch (PRE DB :8001 — staging test)
            -> merge to pro / main branch (PRO DB :8002 — personal live data)
```

### Commands
```powershell
# Initialize or upgrade & seed all 3 environment DBs:
C:\Users\emili\AppData\Local\Python\bin\python.exe scripts\init_envs.py

# Run an environment:
.\start.ps1 -Env dev
.\start.ps1 -Env pre
.\start.ps1 -Env pro

# Generate a new Alembic migration after editing backend/db/models.py:
$env:PLANNER_ENV="dev"
C:\Users\emili\AppData\Local\Python\bin\python.exe -m alembic revision --autogenerate -m "describe_change"
C:\Users\emili\AppData\Local\Python\bin\python.exe -m alembic upgrade head
```

---

## 3. Visual Entity-Relationship Diagram (Mermaid)

```mermaid
erDiagram
    DAY_TEMPLATES ||--o{ WEEKLY_PLAN : "schedules"
    TRAINING_SESSIONS ||--o{ WEEKLY_PLAN : "assigns"
    TRAINING_SESSIONS ||--o{ TRAINING_LOGS : "records"
    INGREDIENTS ||--o{ MARKET_PRICES : "has price history"

    USER_PROFILE {
        int id PK
        string name
        int age
        string sex
        float height_cm
        float weight_kg
        int baseline_kcal
        float protein_g_per_kg
        string location
        string timezone
    }
    CLEARANCE_STATUS {
        int id PK
        int cardio_cleared
        int cervical_cleared
        string last_clinical_review
    }
    ONBOARDING_STATE {
        int id PK
        string status
        int current_step
        text answers_json
        text derived_summary_json
        int version
        string updated_at
    }
    NUTRITION_PREFERENCES {
        int id PK
        string goal
        string activity_level
        int meals_per_day
        string default_tier
        string default_optimize_for
        text excluded_ingredient_ids_json
    }
    ROUTINE_PREFERENCES {
        int id PK
        string wake_time
        string bedtime
        text office_weekdays_json
        int commute_one_way_min
        int training_days_per_week
        string equipment_access
    }
    WEIGHT_LOGS {
        int id PK
        string log_date UK
        float weight_kg
        float waist_cm
    }
    DAILY_CHECKINS {
        int id PK
        string log_date UK
        float sleep_hours
        int fatigue
        int stress
        int symptoms_chest
        int symptoms_neck
    }
    WEEKLY_HEALTH_AGGREGATES {
        string week_start PK
        float avg_sleep_hours
        float avg_fatigue
        int chest_events
        int neck_events
    }
    DAY_TEMPLATES {
        string code PK
        string label
        string wake_time
        string sleep_time
        int is_office_day
    }
    WEEKLY_PLAN {
        int id PK
        string week_start
        int day_index
        string day_type FK
        string assigned_session_code FK
    }
    TRAINING_SESSIONS {
        string code PK
        string name
        int duration_min
        int requires_cardio_clearance
    }
    EXERCISES {
        int id PK
        string slug UK
        string name
        int neck_safe
    }
    TRAINING_LOGS {
        int id PK
        string log_date
        string session_code FK
        string status
        int rpe
    }
    INGREDIENTS {
        int id PK
        string slug UK
        string name
        string category
        string price_tier
        float kcal_per_100g
        float protein_per_100g
        float yield_factor
        string measurement_basis
    }
    MARKET_PRICES {
        int id PK
        int ingredient_id FK
        float price_mxn
        string source_name
        string observed_date
    }
    PRICE_INGESTION_RUNS {
        int id PK
        string provider
        string status
        int records_inserted
        int anomalies_count
    }
    MEAL_TEMPLATES {
        int id PK
        string slug UK
        string slot
        string name
    }
    MEAL_LOGS {
        int id PK
        string log_date
        string slot
        float total_kcal
        float total_protein_g
        float total_cost_mxn
    }
    MEAL_PLAN_SNAPSHOTS {
        int id PK
        string plan_date
        string tier
        string optimize_for
    }
    DATA_POLICIES {
        int id PK
        int raw_checkin_retention_days
        int raw_price_retention_days
        int auto_backup_keep_count
    }
    BACKUP_RECORDS {
        int id PK
        string filename UK
        int size_bytes
        string sha256
    }
    ADAPTATION_SUGGESTIONS {
        int id PK
        string week_start
        string category
        string status
    }
    RESEARCH_RECORDS {
        int id PK
        string topic
        int record_num
        string pmid
        string audit_status
    }
```

---

## 4. How to Connect Graphically & Inspect the DB

### Option A — **DBeaver Community** *(Recommended — automatic visual ER diagram + future PostgreSQL support)*
1. Download free from https://dbeaver.io/download/
2. Click **Database → New Database Connection → SQLite**.
3. For **Path**, select one of:
   - **DEV:** `D:\Desarrollos\Personal_Planner\data\dev\planner_dev.db`
   - **PRE:** `D:\Desarrollos\Personal_Planner\data\pre\planner_pre.db`
   - **PRO:** `D:\Desarrollos\Personal_Planner\data\pro\planner_pro.db`
4. Click **Finish** (let DBeaver download the SQLite JDBC driver if prompted).
5. **To view the graphical ER Diagram:** expand the connection → right-click **`Tables`** → **`View Diagram`** (drag/zoom tables, inspect PKs/FKs, export PNG/SVG!).
6. Repeat steps 2–4 to keep DEV, PRE, and PRO open side by side with color-coded tabs (green=DEV, yellow=PRE, red=PRO).

### Option B — **DB Browser for SQLite** *(Fastest lightweight viewer)*
1. Download from https://sqlitebrowser.org/
2. Click **Open Database** → pick `data\dev\planner_dev.db` (or `pre`/`pro`).
3. Browse **Database Structure** and **Browse Data**, or run queries in **Execute SQL**.

### Option C — **Inside VS Code**
1. Install extension **SQLite Viewer** (`qwtel.sqlite-viewer`) or **Database Client**.
2. Click any `.db` file under `data/dev/`, `data/pre/`, or `data/pro/` in Explorer to view tables inline.

### Switching to PostgreSQL later (zero ORM rewrite)
In `.env.pre` or `.env.pro`:
```env
PLANNER_DATABASE_URL=postgresql+psycopg://user:password@host:5432/planner_pro
```
Install `psycopg[binary]` and run `alembic upgrade head` — all 23 SQLAlchemy models and migrations run on PostgreSQL unchanged.
