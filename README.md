# Personal Health Planner

Local-first, **layered FastAPI + SQLite + Minimalist Sidebar SPA** featuring constrained macro tuning with full per-meal specifications, daily market-price ingestion (3 MXN tiers: `cheap` / `medium` / `expensive`), personal data governance & SHA-256 backups, safety-gated training rotation, adaptive feedback suggestions, and **40 audited PubMed research records**.

## Quick start (Windows)

```powershell
.\start.ps1
```

Open:
- **Planner UI:** `http://127.0.0.1:8000`
- **Interactive REST API Docs (`/api/v1`):** `http://127.0.0.1:8000/docs`
- **Raw Discovery Library:** `http://127.0.0.1:8000/discovery/index.html`

Copy `.env.example` to `.env` if you want custom paths, retention days, or CORS origins.

## Layered Architecture

```text
backend/
  main.py            # Slim create_app() factory (/api/v1 primary + /api compat alias)
  core/              # config.py, logging.py, exceptions.py, middleware.py
  db/                # connection.py, migrations.py (v1/v2 additive), seed.py
  schemas/           # Pydantic models for every domain
  repositories/      # Isolated SQLite CRUD repositories
  services/          # macro_optimizer.py (HIGH), governance_service.py (MED),
                     # market_ingest_service.py (MED), feedback_service.py (LOW),
                     # nutrition, safety, schedule, training, research
  routers/           # 11 domain routers under /api/v1
  utils/             # ics.py (RFC 5545 timezone-safe calendar export)
static/
  styles.css         # Minimalist botanical design system
  app.js             # Modular SPA client consuming /api/v1
tests/               # unittest suite covering optimizer, governance, market, feedback, API smoke
data/                # Local temporal SQLite DB & SHA-256 backups (.gitignore'd)
```

## Run automated tests

```powershell
C:\Users\emili\AppData\Local\Python\bin\python.exe -m unittest discover -s tests -v
```
