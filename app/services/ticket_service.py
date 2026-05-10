from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import InvalidTransitionError, NotFoundError, ValidationError
from app.models.client import Client
from app.models.enums import TicketEventType, TicketStatus
from app.models.ticket import Ticket
from app.models.ticket_event import TicketEvent
from app.models.ticket_root_cause import TicketRootCause
from app.models.user import User
from app.repositories.ticket_repo import TicketRepository
from app.schemas.ticket import TicketCreate, TicketUpdate
from app.services.sla_service import compute_sla_fields

ALLOWED = {
    TicketStatus.OPEN: {TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED},
    TicketStatus.IN_PROGRESS: {TicketStatus.RESOLVED},
    TicketStatus.RESOLVED: {TicketStatus.CLOSED, TicketStatus.REOPENED},
    TicketStatus.CLOSED: {TicketStatus.REOPENED},
    TicketStatus.REOPENED: {TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED},
}


class TicketService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = TicketRepository(db)

    def _next_ticket_number(self, opened_at: datetime) -> str:
        year = opened_at.year
        count = self.db.scalar(select(func.count()).select_from(Ticket)) or 0
        return f"TIC-{year}-{count + 1:06d}"

    def _ensure_refs(self, client_id: uuid.UUID, assignee_id: uuid.UUID | None) -> None:
        if not self.db.scalar(select(Client.id).where(Client.id == client_id)):
            raise NotFoundError("client not found")
        if assignee_id and not self.db.scalar(select(User.id).where(User.id == assignee_id)):
            raise NotFoundError("assignee not found")

    def create_ticket(
        self, payload: TicketCreate, actor_user_id: uuid.UUID | None = None
    ) -> Ticket:
        opened_at = payload.opened_at or datetime.now(UTC)
        self._ensure_refs(payload.client_id, payload.assignee_id)
        sla = compute_sla_fields(
            opened_at=opened_at,
            priority=payload.priority,
            first_response_at=None,
            resolved_at=None,
        )
        ticket = Ticket(
            ticket_number=self._next_ticket_number(opened_at),
            client_id=payload.client_id,
            assignee_id=payload.assignee_id,
            title=payload.title,
            description=payload.description,
            category=payload.category,
            priority=payload.priority,
            status=TicketStatus.OPEN,
            opened_at=opened_at,
            response_due_at=sla["response_due_at"],
            resolution_due_at=sla["resolution_due_at"],
            response_breached=bool(sla["response_breached"]),
            resolution_breached=bool(sla["resolution_breached"]),
        )
        self.repo.add(ticket)
        self.repo.add_event(
            TicketEvent(
                ticket_id=ticket.id,
                event_type=TicketEventType.CREATED,
                old_value=None,
                new_value=TicketStatus.OPEN.value,
                actor_user_id=actor_user_id,
                event_at=opened_at,
            )
        )
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def get_ticket_or_404(self, ticket_id: uuid.UUID) -> Ticket:
        ticket = self.repo.get(ticket_id)
        if not ticket:
            raise NotFoundError("ticket not found")
        return ticket

    def update_ticket(self, ticket_id: uuid.UUID, payload: TicketUpdate) -> Ticket:
        ticket = self.get_ticket_or_404(ticket_id)
        data = payload.model_dump(exclude_unset=True)
        if "client_id" in data:
            data.pop("client_id")
        for key, value in data.items():
            setattr(ticket, key, value)
        if "priority" in data:
            sla = compute_sla_fields(
                opened_at=ticket.opened_at,
                priority=ticket.priority,
                first_response_at=ticket.first_response_at,
                resolved_at=ticket.resolved_at,
            )
            ticket.response_due_at = sla["response_due_at"]
            ticket.resolution_due_at = sla["resolution_due_at"]
            ticket.response_breached = bool(sla["response_breached"])
            ticket.resolution_breached = bool(sla["resolution_breached"])
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def transition_status(
        self, ticket_id: uuid.UUID, status: TicketStatus, actor_user_id: uuid.UUID | None
    ) -> Ticket:
        ticket = self.get_ticket_or_404(ticket_id)
        if status not in ALLOWED.get(ticket.status, set()):
            raise InvalidTransitionError(
                f"invalid transition {ticket.status.value} -> {status.value}"
            )
        old = ticket.status
        ticket.status = status
        if status == TicketStatus.CLOSED:
            ticket.closed_at = datetime.now(UTC)
        self.repo.add_event(
            TicketEvent(
                ticket_id=ticket.id,
                event_type=TicketEventType.STATUS_CHANGED,
                old_value=old.value,
                new_value=status.value,
                actor_user_id=actor_user_id,
            )
        )
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def respond(
        self, ticket_id: uuid.UUID, actor_user_id: uuid.UUID | None, at: datetime | None
    ) -> Ticket:
        ticket = self.get_ticket_or_404(ticket_id)
        if ticket.first_response_at:
            raise ValidationError("first response already set")
        ticket.first_response_at = at or datetime.now(UTC)
        sla = compute_sla_fields(
            opened_at=ticket.opened_at,
            priority=ticket.priority,
            first_response_at=ticket.first_response_at,
            resolved_at=ticket.resolved_at,
        )
        ticket.response_breached = bool(sla["response_breached"])
        self.repo.add_event(
            TicketEvent(
                ticket_id=ticket.id,
                event_type=TicketEventType.COMMENTED,
                old_value=None,
                new_value="responded",
                actor_user_id=actor_user_id,
                event_at=ticket.first_response_at,
            )
        )
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def resolve(
        self, ticket_id: uuid.UUID, actor_user_id: uuid.UUID | None, at: datetime | None
    ) -> Ticket:
        ticket = self.get_ticket_or_404(ticket_id)
        resolved_at = at or datetime.now(UTC)
        ticket.resolved_at = resolved_at
        if ticket.status not in {TicketStatus.RESOLVED, TicketStatus.CLOSED}:
            ticket.status = TicketStatus.RESOLVED
        sla = compute_sla_fields(
            opened_at=ticket.opened_at,
            priority=ticket.priority,
            first_response_at=ticket.first_response_at,
            resolved_at=ticket.resolved_at,
        )
        ticket.resolution_breached = bool(sla["resolution_breached"])
        self.repo.add_event(
            TicketEvent(
                ticket_id=ticket.id,
                event_type=TicketEventType.STATUS_CHANGED,
                old_value=None,
                new_value=TicketStatus.RESOLVED.value,
                actor_user_id=actor_user_id,
                event_at=resolved_at,
            )
        )
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def close(
        self, ticket_id: uuid.UUID, actor_user_id: uuid.UUID | None, at: datetime | None
    ) -> Ticket:
        ticket = self.get_ticket_or_404(ticket_id)
        if ticket.status != TicketStatus.RESOLVED:
            raise InvalidTransitionError("only resolved tickets can be closed")
        ticket.status = TicketStatus.CLOSED
        ticket.closed_at = at or datetime.now(UTC)
        self.repo.add_event(
            TicketEvent(
                ticket_id=ticket.id,
                event_type=TicketEventType.CLOSED,
                old_value=TicketStatus.RESOLVED.value,
                new_value=TicketStatus.CLOSED.value,
                actor_user_id=actor_user_id,
                event_at=ticket.closed_at,
            )
        )
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def reopen(
        self, ticket_id: uuid.UUID, actor_user_id: uuid.UUID | None, at: datetime | None
    ) -> Ticket:
        ticket = self.get_ticket_or_404(ticket_id)
        if ticket.status not in {TicketStatus.RESOLVED, TicketStatus.CLOSED}:
            raise InvalidTransitionError("only resolved/closed tickets can be reopened")
        ticket.status = TicketStatus.REOPENED
        ticket.resolved_at = None
        ticket.closed_at = None
        sla = compute_sla_fields(
            opened_at=ticket.opened_at,
            priority=ticket.priority,
            first_response_at=ticket.first_response_at,
            resolved_at=None,
        )
        ticket.resolution_breached = bool(sla["resolution_breached"])
        event_time = at or datetime.now(UTC)
        self.repo.add_event(
            TicketEvent(
                ticket_id=ticket.id,
                event_type=TicketEventType.REOPENED,
                old_value=None,
                new_value=TicketStatus.REOPENED.value,
                actor_user_id=actor_user_id,
                event_at=event_time,
            )
        )
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def add_root_causes(
        self, ticket_id: uuid.UUID, codes: list[str], actor_user_id: uuid.UUID | None
    ) -> Ticket:
        ticket = self.get_ticket_or_404(ticket_id)
        root_causes = self.repo.root_causes_by_codes(codes)
        found_codes = {rc.code for rc in root_causes}
        missing = set(codes) - found_codes
        if missing:
            raise ValidationError(f"unknown root cause codes: {sorted(missing)}")
        existing = {x.root_cause_id for x in ticket.root_cause_links}
        for rc in root_causes:
            if rc.id in existing:
                continue
            self.repo.add_root_cause_link(
                TicketRootCause(ticket_id=ticket.id, root_cause_id=rc.id, tagged_by=actor_user_id)
            )
            self.repo.add_event(
                TicketEvent(
                    ticket_id=ticket.id,
                    event_type=TicketEventType.ROOT_CAUSE_ADDED,
                    old_value=None,
                    new_value=rc.code,
                    actor_user_id=actor_user_id,
                )
            )
        self.db.commit()
        self.db.refresh(ticket)
        return ticket
