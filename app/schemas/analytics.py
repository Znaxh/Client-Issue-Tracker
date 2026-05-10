from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel

from app.models.enums import Priority


class KPIs(BaseModel):
    total_tickets: int
    open_tickets: int
    breach_rate: float
    mtta_minutes: float | None
    mttr_minutes: float | None


class WeeklyVolumeRow(BaseModel):
    week_start: date
    client_id: uuid.UUID
    client_name: str
    priority: Priority
    ticket_count: int
    wow_delta: int | None


class SLAComplianceRow(BaseModel):
    week_start: date
    response_compliance_rate: float
    resolution_compliance_rate: float


class MTTAMTTR(BaseModel):
    mtta_minutes_avg: float | None
    mtta_minutes_median: float | None
    mttr_minutes_avg: float | None
    mttr_minutes_median: float | None


class BreachBreakdownRow(BaseModel):
    client_name: str | None
    team_name: str | None
    priority: Priority | None
    total_tickets: int
    breached_tickets: int
    breach_rate: float


class RootCauseRow(BaseModel):
    client_name: str | None
    root_cause_code: str
    ticket_count: int
    rank_in_client: int | None


class AgingBuckets(BaseModel):
    bucket: str
    ticket_count: int


class HighRiskTicket(BaseModel):
    ticket_id: uuid.UUID
    ticket_number: str
    client_name: str
    priority: Priority
    status: str
    opened_at: datetime
    resolution_due_at: datetime | None
    minutes_to_breach: float | None
