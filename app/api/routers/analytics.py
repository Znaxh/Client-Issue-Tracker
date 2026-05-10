from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import db_session
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/kpis")
def kpis(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    client_id: uuid.UUID | None = None,
    priority: str | None = None,
    db: Session = Depends(db_session),
):
    return AnalyticsService(db).kpis(date_from, date_to, client_id, priority)


@router.get("/weekly-volume")
def weekly_volume(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    client_id: uuid.UUID | None = None,
    priority: str | None = None,
    db: Session = Depends(db_session),
):
    return AnalyticsService(db).weekly_volume(date_from, date_to, client_id, priority)


@router.get("/sla-compliance")
def sla_compliance(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    client_id: uuid.UUID | None = None,
    priority: str | None = None,
    db: Session = Depends(db_session),
):
    return AnalyticsService(db).sla_compliance(date_from, date_to, client_id, priority)


@router.get("/mtta-mttr")
def mtta_mttr(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    client_id: uuid.UUID | None = None,
    priority: str | None = None,
    db: Session = Depends(db_session),
):
    return AnalyticsService(db).mtta_mttr(date_from, date_to, client_id, priority)


@router.get("/breach-breakdown")
def breach_breakdown(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    client_id: uuid.UUID | None = None,
    priority: str | None = None,
    db: Session = Depends(db_session),
):
    return AnalyticsService(db).breach_breakdown(date_from, date_to, client_id, priority)


@router.get("/root-causes")
def root_causes(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    client_id: uuid.UUID | None = None,
    priority: str | None = None,
    db: Session = Depends(db_session),
):
    return AnalyticsService(db).root_causes(date_from, date_to, client_id, priority)


@router.get("/aging")
def aging(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    client_id: uuid.UUID | None = None,
    priority: str | None = None,
    db: Session = Depends(db_session),
):
    return AnalyticsService(db).aging(date_from, date_to, client_id, priority)


@router.get("/high-risk-open-tickets")
def high_risk_open_tickets(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    client_id: uuid.UUID | None = None,
    priority: str | None = None,
    db: Session = Depends(db_session),
):
    return AnalyticsService(db).high_risk_open_tickets(date_from, date_to, client_id, priority)
