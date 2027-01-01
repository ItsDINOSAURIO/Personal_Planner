"""Data governance, backup, and retention schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class BackupCreateRequest(BaseModel):
    notes: str = ""


class RetentionPolicyUpdate(BaseModel):
    raw_checkin_retention_days: int = Field(ge=7, le=3650)
    raw_price_retention_days: int = Field(ge=30, le=3650)
    auto_backup_keep_count: int = Field(ge=1, le=100)
