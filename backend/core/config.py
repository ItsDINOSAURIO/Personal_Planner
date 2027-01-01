"""Environment-driven application settings (zero external dotenv dependency)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def _resolve_path(raw: str) -> Path:
    p = Path(raw)
    return p if p.is_absolute() else BASE_DIR / p


@dataclass(frozen=True)
class Settings:
    app_name: str = "Personal Health Planner API"
    app_version: str = "1.0.0"
    env: str = "development"
    log_level: str = "INFO"
    api_prefix: str = "/api/v1"
    base_dir: Path = BASE_DIR
    db_path: Path = field(default_factory=lambda: BASE_DIR / "data" / "planner.db")
    backup_dir: Path = field(default_factory=lambda: BASE_DIR / "data" / "backups")
    static_dir: Path = field(default_factory=lambda: BASE_DIR / "static")
    discovery_dir: Path = field(default_factory=lambda: BASE_DIR / "discovery")
    cors_origins: tuple[str, ...] = ("http://127.0.0.1:8000", "http://localhost:8000")
    raw_retention_days: int = 180
    price_retention_days: int = 365
    backup_keep_count: int = 10
    market_timeout_s: int = 8
    stale_price_days: int = 1
    price_anomaly_pct: float = 25.0


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    _load_env_file(BASE_DIR / ".env")
    raw_origins = os.environ.get(
        "PLANNER_CORS_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000"
    )
    origins = tuple(o.strip() for o in raw_origins.split(",") if o.strip())
    return Settings(
        env=os.environ.get("PLANNER_ENV", "development"),
        log_level=os.environ.get("PLANNER_LOG_LEVEL", "INFO").upper(),
        api_prefix=os.environ.get("PLANNER_API_PREFIX", "/api/v1"),
        db_path=_resolve_path(os.environ.get("PLANNER_DB_PATH", "data/planner.db")),
        backup_dir=_resolve_path(os.environ.get("PLANNER_BACKUP_DIR", "data/backups")),
        cors_origins=origins,
        raw_retention_days=int(os.environ.get("PLANNER_RAW_RETENTION_DAYS", "180")),
        price_retention_days=int(os.environ.get("PLANNER_PRICE_RETENTION_DAYS", "365")),
        backup_keep_count=int(os.environ.get("PLANNER_BACKUP_KEEP_COUNT", "10")),
        market_timeout_s=int(os.environ.get("PLANNER_MARKET_TIMEOUT_S", "8")),
        stale_price_days=int(os.environ.get("PLANNER_STALE_PRICE_DAYS", "1")),
        price_anomaly_pct=float(os.environ.get("PLANNER_PRICE_ANOMALY_PCT", "25.0")),
    )
