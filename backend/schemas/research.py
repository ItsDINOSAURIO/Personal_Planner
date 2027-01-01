"""Research audit response schemas."""

from __future__ import annotations

from pydantic import BaseModel


class ResearchRecordOut(BaseModel):
    id: int
    topic: str
    record_num: int
    title: str
    authors_year: str
    pmid: str | None = None
    doi: str | None = None
    url: str
    evidence_level: str
    audit_status: str
    audit_notes: str
    planner_rule_link: str
    summary: str
