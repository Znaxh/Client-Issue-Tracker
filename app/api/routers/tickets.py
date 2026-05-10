from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import db_session
from app.repositories.ticket_repo import TicketRepository
from app.schemas.ticket import (
    TicketActorPayload,
    TicketCreate,
    TicketEventOut,
    TicketOut,
    TicketRootCauseAdd,
    TicketStatusChange,
    TicketUpdate,
)
from app.services.ticket_service import TicketService

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("", response_model=TicketOut)
def create_ticket(payload: TicketCreate, db: Session = Depends(db_session)):
    return TicketService(db).create_ticket(payload)


@router.get("", response_model=list[TicketOut])
def list_tickets(
    status: str | None = None,
    priority: str | None = None,
    client_id: uuid.UUID | None = None,
    assignee_id: uuid.UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(db_session),
):
    items, _ = TicketRepository(db).list(
        status=status,
        priority=priority,
        client_id=client_id,
        assignee_id=assignee_id,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )
    return items


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(ticket_id: uuid.UUID, db: Session = Depends(db_session)):
    return TicketService(db).get_ticket_or_404(ticket_id)


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(ticket_id: uuid.UUID, payload: TicketUpdate, db: Session = Depends(db_session)):
    return TicketService(db).update_ticket(ticket_id, payload)


@router.post("/{ticket_id}/status", response_model=TicketOut)
def transition_status(
    ticket_id: uuid.UUID, payload: TicketStatusChange, db: Session = Depends(db_session)
):
    return TicketService(db).transition_status(ticket_id, payload.status, payload.actor_user_id)


@router.post("/{ticket_id}/respond", response_model=TicketOut)
def respond_ticket(
    ticket_id: uuid.UUID, payload: TicketActorPayload, db: Session = Depends(db_session)
):
    return TicketService(db).respond(ticket_id, payload.actor_user_id, payload.at)


@router.post("/{ticket_id}/resolve", response_model=TicketOut)
def resolve_ticket(
    ticket_id: uuid.UUID, payload: TicketActorPayload, db: Session = Depends(db_session)
):
    return TicketService(db).resolve(ticket_id, payload.actor_user_id, payload.at)


@router.post("/{ticket_id}/close", response_model=TicketOut)
def close_ticket(
    ticket_id: uuid.UUID, payload: TicketActorPayload, db: Session = Depends(db_session)
):
    return TicketService(db).close(ticket_id, payload.actor_user_id, payload.at)


@router.post("/{ticket_id}/reopen", response_model=TicketOut)
def reopen_ticket(
    ticket_id: uuid.UUID, payload: TicketActorPayload, db: Session = Depends(db_session)
):
    return TicketService(db).reopen(ticket_id, payload.actor_user_id, payload.at)


@router.post("/{ticket_id}/root-causes", response_model=TicketOut)
def add_root_causes(
    ticket_id: uuid.UUID, payload: TicketRootCauseAdd, db: Session = Depends(db_session)
):
    return TicketService(db).add_root_causes(
        ticket_id, payload.root_cause_codes, payload.actor_user_id
    )


@router.get("/{ticket_id}/timeline", response_model=list[TicketEventOut])
def ticket_timeline(ticket_id: uuid.UUID, db: Session = Depends(db_session)):
    TicketService(db).get_ticket_or_404(ticket_id)
    return TicketRepository(db).list_events(ticket_id)
