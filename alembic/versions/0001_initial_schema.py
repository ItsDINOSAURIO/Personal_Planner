"""Initial SQLAlchemy 2.0 baseline schema (all 23 tables).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2027-01-01
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op

from backend.db import models  # noqa: F401
from backend.db.orm_base import Base

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind, checkfirst=True)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind, checkfirst=True)
