"""Environment-driven application settings supporting DEV / PRE / PRO and SQLAlchemy URLs."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

VALID_ENVS = ("dev", "pre", "pro")
ENV_PORTS = {"dev": 8000, "pre": 8001, "pro": 8002}


def _normalize_env(raw: str | None) -> str:
    val = (raw or "dev").strip().lower()
    if val in ("development", "local"):
        return "dev"
    if val in ("staging", "preview", "qa"):
        return "pre"
    if val in ("production", "prod"):
        return "pro"
    return val if val in VALID_ENVS else "dev"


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


def _sqlite_url_for_path(path: Path) -> str:
    return f"sqlite:///{path.resolve().as_posix()}"


@dataclass(frozen=True)
class Settings:
    app_name: str = "Personal Health Planner API"
    app_version: str = "1.1.0"
    env: str = "dev"
    port: int = 8000
    log_level: str = "INFO"
    api_prefix: str = "/api/v1"
    base_dir: Path = BASE_DIR
    db_path: Path = field(default_factory=lambda: BASE_DIR / "data" / "dev" / "planner_dev.db")
    database_url: str = ""
    backup_dir: Path = field(default_factory=lambda: BASE_DIR / "data" / "dev" / "backups")
    static_dir: Path = field(default_factory=lambda: BASE_DIR / "static")
    discovery_dir: Path = field(default_factory=lambda: BASE_DIR / "discovery")
    cors_origins: tuple[str, ...] = ("http://127.0.0.1:8000", "http://localhost:8000")
    raw_retention_days: int = 180
    price_retention_days: int = 365
    backup_keep_count: int = 10
    market_timeout_s: int = 8
    stale_price_days: int = 1
    price_anomaly_pct: float = 25.0
    sql_echo: bool = False

    @property
    def is_production(self) -> bool:
        return self.env == "pro"

    @property
    def db_dialect(self) -> str:
        return self.database_url.split(":", 1)[0].split("+", 1)[0] if self.database_url else "sqlite"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    # Load environment-specific file (.env.dev / .env.pre / .env.pro) before fallback .env.
    env_name = _normalize_env(os.environ.get("PLANNER_ENV"))
    _load_env_file(BASE_DIR / f".env.{env_name}")
    _load_env_file(BASE_DIR / ".env")
    env_name = _normalize_env(os.environ.get("PLANNER_ENV", env_name))

    default_db_rel = f"data/{env_name}/planner_{env_name}.db"
    default_bkp_rel = f"data/{env_name}/backups"
    port = int(os.environ.get("PLANNER_PORT", str(ENV_PORTS.get(env_name, 8000))))

    raw_origins = os.environ.get(
        "PLANNER_CORS_ORIGINS", f"http://127.0.0.1:{port},http://localhost:{port}"
    )
    origins = tuple(o.strip() for o in raw_origins.split(",") if o.strip())

    db_path = _resolve_path(os.environ.get("PLANNER_DB_PATH", default_db_rel))
    raw_db_url = os.environ.get("PLANNER_DATABASE_URL", "").strip()
    if raw_db_url:
        if raw_db_url.startswith("sqlite:///") and not raw_db_url.startswith("sqlite:////"):
            rel = raw_db_url[len("sqlite:///"):]
            resolved = _resolve_path(rel)
            database_url = _sqlite_url_for_path(resolved)
            if "PLANNER_DB_PATH" not in os.environ:
                db_path = resolved
        else:
            database_url = raw_db_url
    else:
        database_url = _sqlite_url_for_path(db_path)

    sql_echo = os.environ.get("PLANNER_SQL_ECHO", "false").lower() in ("1", "true", "yes")

    return Settings(
        env=env_name,
        port=port,
        log_level=os.environ.get("PLANNER_LOG_LEVEL", "DEBUG" if env_name == "dev" else "INFO").upper(),
        api_prefix=os.environ.get("PLANNER_API_PREFIX", "/api/v1"),
        db_path=db_path,
        database_url=database_url,
        backup_dir=_resolve_path(os.environ.get("PLANNER_BACKUP_DIR", default_bkp_rel)),
        cors_origins=origins,
        raw_retention_days=int(os.environ.get("PLANNER_RAW_RETENTION_DAYS", "180")),
        price_retention_days=int(os.environ.get("PLANNER_PRICE_RETENTION_DAYS", "365")),
        backup_keep_count=int(os.environ.get("PLANNER_BACKUP_KEEP_COUNT", "10")),
        market_timeout_s=int(os.environ.get("PLANNER_MARKET_TIMEOUT_S", "8")),
        stale_price_days=int(os.environ.get("PLANNER_STALE_PRICE_DAYS", "1")),
        price_anomaly_pct=float(os.environ.get("PLANNER_PRICE_ANOMALY_PCT", "25.0")),
        sql_echo=sql_echo,
    )
