"""Shared/common API schemas."""

from __future__ import annotations

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    today: str
    env: str
    db_dialect: str = "sqlite"


class MessageResponse(BaseModel):
    saved: bool = True
    message: str = "ok"
