"""Initialize, verify, and seed isolated DEV, PRE, and PRO databases via SQLAlchemy/Alembic."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.core.config import get_settings
from backend.db.connection import get_connection
from backend.db.seed import seed_db


def main() -> None:
    targets = sys.argv[1:] or ["dev", "pre", "pro"]
    for env_name in targets:
        if env_name not in ("dev", "pre", "pro"):
            raise SystemExit(f"Invalid env '{env_name}'. Choose from: dev, pre, pro")
        sub_env = os.environ.copy()
        sub_env["PLANNER_ENV"] = env_name
        sub_env.pop("PLANNER_DB_PATH", None)
        sub_env.pop("PLANNER_DATABASE_URL", None)

        print(f"=== [{env_name.upper()}] alembic upgrade head ===")
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BASE_DIR, env=sub_env, check=True)

        os.environ["PLANNER_ENV"] = env_name
        os.environ.pop("PLANNER_DB_PATH", None)
        os.environ.pop("PLANNER_DATABASE_URL", None)
        get_settings.cache_clear()
        settings = get_settings()

        conn = get_connection(settings.db_path)
        try:
            seed_db(conn)
            tables = conn.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchone()[0]
            research = conn.execute("SELECT COUNT(*) FROM research_records").fetchone()[0]
            ingredients = conn.execute("SELECT COUNT(*) FROM ingredients").fetchone()[0]
            rev = conn.execute("SELECT version_num FROM alembic_version").fetchone()
            print(
                f"  URL={settings.database_url}\n"
                f"  alembic_rev={rev[0] if rev else 'none'} | tables={tables} | "
                f"ingredients={ingredients} | research={research}"
            )
        finally:
            conn.close()


if __name__ == "__main__":
    main()
